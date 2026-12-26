/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-381 (SW-026; plan 36 section 4.4): the sockets and threads of the push receiver with sockets
 * of the test, which can fail and can be slow. The real ones run in sw/app/sim_tests/test_push.py.
 */
#include <errno.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/net/socket.h>
#include <zephyr/ztest.h>

#include "flow_thread.h"
#include "net/identity.h"
#include "net/net_limit.h"
#include "net/push_server.h"

#define TOKEN "0123456789abcdef0123456789abcdef"
#define HEAD "POST " PUSH_PATH " HTTP/1.1\r\nAuthorization: Bearer " TOKEN "\r\n"
#define GOOD HEAD "Content-Length: 19\r\n\r\n{\"state\":\"success\"}"
#define WRONG "GET / HTTP/1.1\r\n\r\n"
#define LISTENER 7
#define FIRST_FD 20
#define CONNECTIONS 32U

/* The behaviour of a client, and what the receiver did with it. */
struct client {
	int accept_error; /* not 0: accept fails with it */
	const char *text;
	size_t piece;	 /* bytes for each recv, 0: all */
	uint32_t gap_ms; /* before each recv gives data */
	bool ends;	 /* closes its side after the text */
	bool chatters;	 /* sends for ever after the text */
	size_t takes;	 /* bytes for each send, 0: all */
	int send_error;	 /* not 0: send fails with it */
	bool no_limit;	 /* setsockopt fails */
	size_t at;	 /* bytes that it sent */
	char got[256];	 /* the answer */
	size_t got_len;
	uint32_t recv_ms; /* the time limits now */
	uint32_t accepted_ms;
	uint32_t closed_ms;
	uint32_t closes;
};
static struct client clients[CONNECTIONS];
static uint32_t added;
static uint32_t accepted;
static uint32_t pushes;

K_SEM_DEFINE(waiting, 0, K_SEM_MAX_LIMIT);

static struct {
	int fail_at; /* the n-th call of open_listener fails, 0: none */
	int calls;
	uint32_t closes;
	int suite; /* the TLS cipher suite of the listener */
} opening;

/* ---- the limit of net_limit.c, which has its own suite ---- */

static bool joined[CONFIG_LUMNAL_PUSH_WORKERS];
static bool handshake_limit;
static uint32_t limit_ms;

void net_limit_join(size_t index)
{
	zassert_true(index < ARRAY_SIZE(joined));
	zassert_false(joined[index]);
	joined[index] = true;
}
void net_limit_from_next_read(uint32_t ms)
{
	zassert_equal(ms, CONFIG_NET_SOCKETS_TLS_CONNECT_TIMEOUT);
	handshake_limit = true;
}
void net_limit_from_now(uint32_t ms) { limit_ms = ms; }

/* ---- the sockets ---- */

static int step(int good)
{
	opening.calls++;
	if (opening.calls == opening.fail_at) {
		errno = EADDRINUSE;
		return -1;
	}
	return good;
}

int __wrap_z_impl_zsock_socket(int family, int type, int proto)
{
	zassert_equal(family, NET_AF_INET);
	zassert_equal(type, NET_SOCK_STREAM);
	zassert_equal(proto, NET_IPPROTO_TLS_1_2);
	return step(LISTENER);
}
int __wrap_z_impl_zsock_bind(int fd, const struct net_sockaddr *addr, net_socklen_t len)
{
	const struct net_sockaddr_in *in = (const struct net_sockaddr_in *)addr;

	ARG_UNUSED(len);
	zassert_equal(fd, LISTENER);
	zassert_equal(net_ntohs(in->sin_port), CONFIG_LUMNAL_PUSH_PORT);
	zassert_equal(in->sin_addr.s4_addr[0], 127);
	return step(0);
}
int __wrap_z_impl_zsock_listen(int fd, int backlog)
{
	ARG_UNUSED(backlog);
	zassert_equal(fd, LISTENER);
	return step(0);
}
int __wrap_z_impl_zsock_fcntl_impl(int fd, int cmd, int flags)
{
	zassert_equal(fd, LISTENER);
	zassert_equal(cmd, ZVFS_F_SETFL);
	zassert_equal(flags, ZVFS_O_NONBLOCK);
	return step(0);
}
int __wrap_z_impl_zsock_setsockopt(int fd, int level, int name, const void *value,
				   net_socklen_t len)
{
	const struct zsock_timeval *t = value;
	struct client *c;

	if (fd == LISTENER) {
		if ((level == ZSOCK_SOL_TLS) && (name == ZSOCK_TLS_CIPHERSUITE_LIST)) {
			zassert_equal(len, sizeof(int));
			opening.suite = *(const int *)value;
		}
		return step(0);
	}
	c = &clients[fd - FIRST_FD];
	if (c->no_limit) {
		errno = EINVAL;
		return -1;
	}
	if (name == ZSOCK_SO_RCVTIMEO) {
		c->recv_ms = (uint32_t)((t->tv_sec * 1000) + (t->tv_usec / 1000));
		zassert_true(c->recv_ms > 0U, "0 means: wait for ever");
		zassert_true(c->recv_ms <= CONFIG_LUMNAL_PUSH_REQUEST_MS);
		zassert_equal(c->recv_ms, limit_ms, "the limit for a client that never stops");
	}
	return 0;
}
int __wrap_z_impl_zvfs_poll(struct zvfs_pollfd *fds, int n, int timeout)
{
	zassert_equal(fds->fd, LISTENER);
	zassert_equal(n, 1);
	zassert_equal(timeout, -1);
	(void)k_sem_take(&waiting, K_FOREVER);
	return 1;
}
int __wrap_z_impl_zsock_accept(int fd, struct net_sockaddr *addr, net_socklen_t *len)
{
	struct client *c = &clients[accepted];

	ARG_UNUSED(addr);
	ARG_UNUSED(len);
	zassert_equal(fd, LISTENER);
	zassert_true(handshake_limit, "a limit before each handshake");
	handshake_limit = false;
	accepted++;
	c->accepted_ms = k_uptime_get_32();
	if (c->accept_error != 0) {
		errno = c->accept_error;
		return -1;
	}
	return FIRST_FD + (int)(c - clients);
}
ssize_t __wrap_z_impl_zsock_recvfrom(int fd, void *to, size_t max, int flags,
				     struct net_sockaddr *addr, net_socklen_t *len)
{
	struct client *c = &clients[fd - FIRST_FD];
	size_t n = MIN(strlen(c->text) - c->at, max);

	ARG_UNUSED(flags);
	ARG_UNUSED(addr);
	ARG_UNUSED(len);
	if ((n == 0U) && c->ends) {
		return 0;
	}
	if ((n == 0U) && !c->chatters) {
		k_msleep((int32_t)c->recv_ms);
		errno = EAGAIN;
		return -1;
	}
	if (c->gap_ms > c->recv_ms) {
		k_msleep((int32_t)c->recv_ms);
		errno = EAGAIN;
		return -1;
	}
	k_msleep((int32_t)c->gap_ms);
	if (n == 0U) {
		(void)memset(to, 'x', max);
		return (ssize_t)max;
	}
	n = (c->piece > 0U) ? MIN(n, c->piece) : n;
	(void)memcpy(to, &c->text[c->at], n);
	c->at += n;
	return (ssize_t)n;
}
ssize_t __wrap_z_impl_zsock_sendto(int fd, const void *from, size_t n, int flags,
				   const struct net_sockaddr *addr, net_socklen_t len)
{
	struct client *c = &clients[fd - FIRST_FD];

	ARG_UNUSED(flags);
	ARG_UNUSED(addr);
	ARG_UNUSED(len);
	if (c->send_error != 0) {
		errno = c->send_error;
		return -1;
	}
	n = (c->takes > 0U) ? MIN(n, c->takes) : n;
	zassert_true(c->got_len + n < sizeof(c->got));
	(void)memcpy(&c->got[c->got_len], from, n);
	c->got_len += n;
	return (ssize_t)n;
}
int __wrap_z_impl_zsock_close(int fd)
{
	if (fd == LISTENER) {
		opening.closes++;
		return 0;
	}
	clients[fd - FIRST_FD].closes++;
	clients[fd - FIRST_FD].closed_ms = k_uptime_get_32();
	return 0;
}

/* ---- the other modules ---- */

int flow_thread_push(const struct push_event *event)
{
	zassert_str_equal(event->state, "success");
	pushes++;
	return 0;
}
const struct identity_public *identity_get(void)
{
	static const struct identity_public id = {.token = TOKEN, .pin = "pin"};

	return &id;
}

/* ---- */

/* The receiver starts one time, after each way in which that can fail. */
static void *setup(void)
{
	size_t size = 0U;
	int calls;

	zassert_not_null(push_server_stack(&size));
	zassert_true(size >= CONFIG_LUMNAL_PUSH_STACK);
	/* socket, three options, bind, listen and fcntl */
	for (calls = 1; calls <= 7; calls++) {
		opening.fail_at = calls;
		opening.calls = 0;
		opening.closes = 0U;
		zassert_equal(push_server_start(), -EADDRINUSE, "call %d", calls);
		zassert_equal(opening.closes, (calls == 1) ? 0U : 1U, "call %d", calls);
	}
	opening.fail_at = 0;
	opening.calls = 0;
	opening.closes = 0U;
	zassert_ok(push_server_start());
	zassert_equal(opening.calls, 7);
	zassert_equal(opening.suite, 0xC02B, "only ECDHE-ECDSA-AES128-GCM-SHA256 (RFC 5289)");
	zassert_equal(opening.closes, 0U);
	return NULL;
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	k_msleep(6000); /* no connection of the test before is open */
	(void)memset(clients, 0, sizeof(clients));
	added = 0U;
	accepted = 0U;
	pushes = 0U;
}

static struct client *connect_with(struct client c)
{
	struct client *to = &clients[added];

	zassert_true(added < CONNECTIONS);
	*to = c;
	added++;
	k_sem_give(&waiting);
	return to;
}

static uint32_t open_time(const struct client *c)
{
	zassert_equal(c->closes, 1U);
	return c->closed_ms - c->accepted_ms;
}

static void expect_code(const struct client *c, const char *code)
{
	zassert_mem_equal(c->got, "HTTP/1.1 ", 9U);
	zassert_mem_equal(&c->got[9], code, 3U, "%s", c->got);
	zassert_mem_equal(&c->got[c->got_len - 4U], "\r\n\r\n", 4U, "the complete answer");
}

ZTEST(push_server, test_a_correct_message)
{
	struct client *c = connect_with((struct client){.text = GOOD});
	struct client *slow = connect_with((struct client){.text = GOOD, .piece = 1U, .takes = 1U});

	k_msleep(500);
	expect_code(c, "200");
	expect_code(slow, "200");
	zassert_equal(pushes, 2U);
	zassert_true(open_time(c) < 50U, "no wait after a good answer");
}

ZTEST(push_server, test_a_client_that_stops_or_is_slow)
{
	/* silent, one byte in 400 ms, and gone */
	struct client *silent = connect_with((struct client){.text = ""});
	struct client *slow =
	    connect_with((struct client){.text = GOOD, .piece = 1U, .gap_ms = 400U});
	struct client *gone;

	k_msleep(4000);
	zassert_within(open_time(silent), CONFIG_LUMNAL_PUSH_REQUEST_MS, 50U);
	zassert_within(open_time(slow), CONFIG_LUMNAL_PUSH_REQUEST_MS, 50U);
	zassert_true(slow->at > 5U);
	gone = connect_with((struct client){.text = HEAD, .ends = true});
	k_msleep(100);
	zassert_true(open_time(gone) < 50U);
	zassert_equal(silent->got_len + slow->got_len + gone->got_len, 0U);
	zassert_equal(pushes, 0U);
}

/* The client can read the answer before the end, but it cannot keep the connection. */
ZTEST(push_server, test_the_end_after_a_refusal)
{
	struct client *silent = connect_with((struct client){.text = WRONG});
	struct client *talks;
	struct client *gone;

	k_msleep(500);
	talks = connect_with((struct client){.text = WRONG, .chatters = true, .gap_ms = 30U});
	gone = connect_with((struct client){.text = WRONG, .ends = true});
	k_msleep(500);
	expect_code(silent, "404");
	expect_code(talks, "404");
	expect_code(gone, "404");
	zassert_within(open_time(silent), 200U, 30U);
	zassert_within(open_time(talks), 230U, 60U);
	zassert_true(open_time(gone) < 50U);
}

ZTEST(push_server, test_an_answer_that_does_not_arrive)
{
	struct client *error = connect_with(
	    (struct client){.text = WRONG, .send_error = ECONNRESET, .chatters = true});

	k_msleep(100);
	zassert_true(open_time(error) < 50U, "no wait for a client that is gone");
}

/* Without a time limit, a call on the socket could wait for ever: so there is no call. */
ZTEST(push_server, test_no_time_limit_no_read)
{
	struct client *c = connect_with((struct client){.text = GOOD, .no_limit = true});

	k_msleep(100);
	zassert_equal(c->at, 0U);
	zassert_true(open_time(c) < 50U);
	zassert_equal(pushes, 0U);
}

/* SW-026: a slow client holds one worker, and the other one takes the next client. */
ZTEST(push_server, test_one_slow_client_does_not_stop_another)
{
	struct client *slow = connect_with((struct client){.text = ""});
	struct client *good[5];

	for (size_t i = 0U; i < ARRAY_SIZE(good); i++) {
		good[i] = connect_with((struct client){.text = GOOD});
	}
	k_msleep(500);
	zassert_equal(slow->closes, 0U);
	for (size_t i = 0U; i < ARRAY_SIZE(good); i++) {
		expect_code(good[i], "200");
	}
}

/* No memory or no place for a socket: a wait, or the thread runs all the time. Else no wait. */
ZTEST(push_server, test_errors_of_accept)
{
	static const int faults[] = {EBADF, ENOMEM, ENOBUFS, ENFILE, EMFILE};
	static const int normal[] = {EAGAIN, ECONNABORTED, ECONNRESET, ETIMEDOUT};
	uint32_t begin;
	struct client *c = NULL;

	for (size_t i = 0U; i < ARRAY_SIZE(faults); i++) {
		/* both workers get the error */
		(void)connect_with((struct client){.accept_error = faults[i]});
		(void)connect_with((struct client){.accept_error = faults[i]});
		k_msleep(20);
		begin = k_uptime_get_32();
		c = connect_with((struct client){.text = GOOD});
		k_msleep(500);
		expect_code(c, "200");
		zassert_within(c->accepted_ms - begin, 80U, 30U, "error %d", faults[i]);
	}
	for (size_t i = 0U; i < ARRAY_SIZE(normal); i++) {
		(void)connect_with((struct client){.accept_error = normal[i]});
		(void)connect_with((struct client){.accept_error = normal[i]});
		begin = k_uptime_get_32();
		c = connect_with((struct client){.text = GOOD});
		k_msleep(500);
		expect_code(c, "200");
		zassert_true(c->accepted_ms - begin < 30U, "error %d", normal[i]);
	}
}

/* For the log lines: at most one in 10 s, also behind each other and after a long time. */
ZTEST(push_server, test_many_refusals)
{
	for (uint32_t i = 0U; i < 3U; i++) {
		(void)connect_with((struct client){.text = WRONG, .ends = true});
		(void)connect_with((struct client){.text = WRONG, .ends = true});
		k_msleep(11000);
	}
	zassert_equal(accepted, 6U);
}

ZTEST_SUITE(push_server, NULL, setup, before, NULL, NULL);
