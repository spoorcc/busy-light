/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-381, TC-387 (SW-026, SW-028, RV-050 finding 1; plan 38 M6c): the time limit of a worker for a
 * client that never stops. The loop of the test does what Mbed TLS does with warning alerts: it
 * reads until a read fails.
 */
#include <errno.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/net/socket.h>
#include <zephyr/ztest.h>

#include "net/net_limit.h"

#define LONG_MS 9000U

ssize_t __real_z_impl_zsock_recvfrom(int sock, void *buf, size_t max_len, int flags,
				     struct net_sockaddr *src_addr, net_socklen_t *addrlen);
ssize_t __wrap_z_impl_zsock_recvfrom(int sock, void *buf, size_t max_len, int flags,
				     struct net_sockaddr *src_addr, net_socklen_t *addrlen);

/* A client that always has data. */
ssize_t __real_z_impl_zsock_recvfrom(int sock, void *buf, size_t max_len, int flags,
				     struct net_sockaddr *src_addr, net_socklen_t *addrlen)
{
	zassert_equal(sock, 5);
	zassert_not_null(buf);
	zassert_equal(flags, ZSOCK_MSG_DONTWAIT);
	zassert_is_null(src_addr);
	zassert_is_null(addrlen);
	k_msleep(1);
	return (ssize_t)max_len;
}

/* The time until a read fails, at most LONG_MS. */
static uint32_t read_until_error(void)
{
	uint32_t begin = k_uptime_get_32();
	uint8_t byte[3];
	ssize_t n;

	errno = 0;
	do {
		n = __wrap_z_impl_zsock_recvfrom(5, byte, sizeof(byte), ZSOCK_MSG_DONTWAIT, NULL,
						 NULL);
	} while ((n == (ssize_t)sizeof(byte)) && ((k_uptime_get_32() - begin) < LONG_MS));
	if (n < 0) {
		zassert_equal(errno, ETIMEDOUT);
	}
	return k_uptime_get_32() - begin;
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	net_limit_join(1U); /* not the other thread of the last test */
	net_limit_join(0U);
}

ZTEST(net_limit, test_no_limit_before_it_is_set) { zassert_true(read_until_error() >= LONG_MS); }

ZTEST(net_limit, test_from_the_next_read)
{
	net_limit_from_next_read(2000U);
	k_msleep(5000); /* the wait for a connection does not count */
	zassert_within(read_until_error(), 2000U, 25U);
	zassert_true(read_until_error() < 5U, "it stays over");
}

ZTEST(net_limit, test_from_now)
{
	net_limit_from_now(3000U);
	k_msleep(1000);
	zassert_within(read_until_error(), 2000U, 25U);
	net_limit_from_now(500U);
	zassert_within(read_until_error(), 500U, 25U, "a new limit takes the place of the old one");
	net_limit_from_now(0U);
	zassert_true(read_until_error() < 5U);
}

/* ---- the wait of a handshake ---- */

int __real_z_impl_zvfs_poll(struct zvfs_pollfd *fds, int nfds, int poll_timeout);
int __wrap_z_impl_zvfs_poll(struct zvfs_pollfd *fds, int nfds, int poll_timeout);

static int waited; /* the time that the real function got */
int __real_z_impl_zvfs_poll(struct zvfs_pollfd *fds, int nfds, int poll_timeout)
{
	zassert_is_null(fds);
	zassert_equal(nfds, 3);
	waited = poll_timeout;
	return 7;
}

static int wait_of(int timeout)
{
	zassert_equal(__wrap_z_impl_zvfs_poll(NULL, 3, timeout), 7);
	return waited;
}

/* A client that is silent in the handshake: Zephyr waits with its own, longer limit. */
ZTEST(net_limit, test_the_wait_of_a_handshake)
{
	uint8_t byte;

	zassert_equal(wait_of(4500), 4500, "no limit yet");
	net_limit_from_next_read(2000U);
	k_msleep(5000);
	zassert_equal(wait_of(4500), 2000, "before the first read");
	(void)__wrap_z_impl_zsock_recvfrom(5, &byte, 1U, ZSOCK_MSG_DONTWAIT, NULL, NULL);
	k_msleep(500);
	zassert_within(wait_of(4000), 1500, 50);
	zassert_within(wait_of(-1), 1500, 50, "without an end");
	zassert_equal(wait_of(100), 100, "a shorter wait stays");
	k_msleep(3000);
	zassert_equal(wait_of(1000), 0);
	zassert_true(read_until_error() < 5U, "and the read behind it fails");
	net_limit_off();
	zassert_equal(wait_of(-1), -1);
	zassert_true(read_until_error() >= LONG_MS);
	net_limit_from_now(100U);
	zassert_equal(wait_of(1000), 1000, "only for a handshake");
}

static void run_wait(void *a, void *b, void *c)
{
	ARG_UNUSED(a);
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	net_limit_off(); /* no place, no effect */
	(void)wait_of(9000);
}

static K_THREAD_STACK_DEFINE(stack, 4096);
static struct k_thread other;
static uint32_t other_ms;

static void run_other(void *joins, void *b, void *c)
{
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	if (joins != NULL) {
		net_limit_join(1U);
	}
	net_limit_from_now(1000U); /* no effect for a thread that is not a worker */
	other_ms = read_until_error();
}

ZTEST(net_limit, test_the_wait_of_another_thread)
{
	net_limit_from_next_read(200U);
	(void)k_thread_create(&other, stack, K_THREAD_STACK_SIZEOF(stack), run_wait, NULL, NULL,
			      NULL, K_PRIO_PREEMPT(1), 0U, K_NO_WAIT);
	zassert_ok(k_thread_join(&other, K_SECONDS(1)));
	zassert_equal(waited, 9000);
	zassert_equal(wait_of(9000), 200, "this thread keeps its limit");
}

static void with_other(void *joins)
{
	(void)k_thread_create(&other, stack, K_THREAD_STACK_SIZEOF(stack), run_other, joins, NULL,
			      NULL, K_PRIO_PREEMPT(1), 0U, K_NO_WAIT);
}

/* The page of the simulation uses sockets too. */
ZTEST(net_limit, test_another_thread_has_no_limit)
{
	net_limit_from_now(200U);
	with_other(NULL);
	zassert_within(read_until_error(), 200U, 25U);
	zassert_ok(k_thread_join(&other, K_MSEC(LONG_MS + 1000U)));
	zassert_true(other_ms >= LONG_MS);
}

ZTEST(net_limit, test_each_worker_has_its_own_limit)
{
	net_limit_from_now(200U);
	with_other(&other);
	zassert_within(read_until_error(), 200U, 25U);
	zassert_ok(k_thread_join(&other, K_MSEC(LONG_MS + 1000U)));
	zassert_within(other_ms, 1000U, 25U);
}

/* ---- the limit of connect ---- */

#define OUTER 6
#define INNER 5

int __real_z_impl_zsock_connect(int sock, const struct net_sockaddr *addr, net_socklen_t addrlen);
int __wrap_z_impl_zsock_connect(int sock, const struct net_sockaddr *addr, net_socklen_t addrlen);
int __wrap_z_impl_zsock_setsockopt(int sock, int level, int name, const void *value,
				   net_socklen_t len);

static struct {
	uint32_t takes_ms;  /* the server answers after this time */
	int error;	    /* not 0: the TCP part fails with it */
	int option_error;   /* not 0: setsockopt fails with it */
	int tls_rc;	    /* of the part after TCP */
	uint32_t option_ms; /* the limit that the socket got; 0: none */
	uint32_t inner_calls;
} tcp;

int __wrap_z_impl_zsock_setsockopt(int sock, int level, int name, const void *value,
				   net_socklen_t len)
{
	const struct zsock_timeval *t = value;

	zassert_equal(sock, INNER);
	zassert_equal(level, ZSOCK_SOL_SOCKET);
	zassert_equal(name, ZSOCK_SO_SNDTIMEO);
	zassert_equal(len, sizeof(*t));
	if (tcp.option_error != 0) {
		errno = tcp.option_error;
		return -1;
	}
	tcp.option_ms = (uint32_t)((t->tv_sec * 1000) + (t->tv_usec / 1000));
	return 0;
}

/* OUTER does what the TLS socket of Zephyr does. INNER reports success after the time of the
 * option, as the sockets of the PC do. */
int __real_z_impl_zsock_connect(int sock, const struct net_sockaddr *addr, net_socklen_t addrlen)
{
	if (sock == OUTER) {
		int rc = __wrap_z_impl_zsock_connect(INNER, addr, addrlen);

		return (rc == 0) ? tcp.tls_rc : rc;
	}
	zassert_equal(sock, INNER);
	tcp.inner_calls++;
	k_msleep((int32_t)((tcp.option_ms > 0U) ? MIN(tcp.takes_ms, tcp.option_ms) : tcp.takes_ms));
	if (tcp.error != 0) {
		errno = tcp.error;
		return -1;
	}
	return 0;
}

static int connect_outer(uint32_t takes_ms, int error)
{
	tcp.takes_ms = takes_ms;
	tcp.error = error;
	tcp.option_ms = 0U;
	errno = 0;
	return __wrap_z_impl_zsock_connect(OUTER, NULL, 0U);
}

ZTEST(net_limit, test_connect)
{
	uint32_t begin;

	(void)memset(&tcp, 0, sizeof(tcp));
	net_limit_join(NET_LIMIT_POLL);
	zassert_false(net_limit_connected());

	net_limit_connect(2500U);
	zassert_ok(connect_outer(100U, 0));
	zassert_equal(tcp.option_ms, 2500U);
	zassert_true(net_limit_connected());

	net_limit_connect(2500U);
	zassert_false(net_limit_connected(), "a new one starts");
	begin = k_uptime_get_32();
	zassert_equal(connect_outer(60000U, 0), -1, "the socket says success");
	zassert_equal(errno, ETIMEDOUT);
	zassert_within(k_uptime_get_32() - begin, 2500U, 25U);
	zassert_false(net_limit_connected());

	net_limit_connect(2500U);
	zassert_equal(connect_outer(10U, ECONNREFUSED), -1);
	zassert_equal(errno, ECONNREFUSED);
	zassert_false(net_limit_connected());

	net_limit_connect(2500U);
	tcp.tls_rc = -1;
	zassert_equal(connect_outer(10U, 0), -1);
	zassert_true(net_limit_connected(), "TCP is good, TLS is not");
	tcp.tls_rc = 0;

	net_limit_connect(2500U);
	tcp.option_error = ENOPROTOOPT;
	tcp.inner_calls = 0U;
	zassert_equal(connect_outer(10U, 0), -1);
	zassert_equal(tcp.inner_calls, 0U, "no connect without a limit");
	zassert_false(net_limit_connected());
	tcp.option_error = 0;

	/* the limit is for one connect */
	zassert_ok(connect_outer(5000U, 0));
	zassert_equal(tcp.option_ms, 0U);
}

/* A plain socket, as SNTP uses: one call, no limit. */
ZTEST(net_limit, test_connect_of_a_plain_socket)
{
	(void)memset(&tcp, 0, sizeof(tcp));
	net_limit_join(NET_LIMIT_POLL);
	net_limit_connect(100U);
	tcp.takes_ms = 5000U;
	zassert_ok(__wrap_z_impl_zsock_connect(INNER, NULL, 0U));
	zassert_equal(tcp.option_ms, 0U);
}

static void run_connect(void *a, void *b, void *c)
{
	ARG_UNUSED(a);
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	net_limit_connect(100U);
	zassert_ok(connect_outer(5000U, 0));
	zassert_equal(tcp.option_ms, 0U);
	zassert_false(net_limit_connected());
}

ZTEST(net_limit, test_connect_of_another_thread_has_no_limit)
{
	(void)memset(&tcp, 0, sizeof(tcp));
	(void)k_thread_create(&other, stack, K_THREAD_STACK_SIZEOF(stack), run_connect, NULL, NULL,
			      NULL, K_PRIO_PREEMPT(1), 0U, K_NO_WAIT);
	zassert_ok(k_thread_join(&other, K_SECONDS(10)));
	zassert_equal(tcp.inner_calls, 1U);
}

ZTEST_SUITE(net_limit, NULL, NULL, before, NULL, NULL);
