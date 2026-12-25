/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-381 (SW-026, RV-050 finding 1): the time limit of a worker for a client that never stops. The
 * loop of the test does what Mbed TLS does with warning alerts: it reads until a read fails.
 */
#include <errno.h>

#include <zephyr/kernel.h>
#include <zephyr/net/socket.h>
#include <zephyr/ztest.h>

#include "net/push_limit.h"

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
	push_limit_join(0U);
}

ZTEST(push_limit, test_no_limit_before_it_is_set) { zassert_true(read_until_error() >= LONG_MS); }

ZTEST(push_limit, test_from_the_next_read)
{
	push_limit_from_next_read(2000U);
	k_msleep(5000); /* the wait for a connection does not count */
	zassert_within(read_until_error(), 2000U, 25U);
	zassert_true(read_until_error() < 5U, "it stays over");
}

ZTEST(push_limit, test_from_now)
{
	push_limit_from_now(3000U);
	k_msleep(1000);
	zassert_within(read_until_error(), 2000U, 25U);
	push_limit_from_now(500U);
	zassert_within(read_until_error(), 500U, 25U, "a new limit takes the place of the old one");
	push_limit_from_now(0U);
	zassert_true(read_until_error() < 5U);
}

static K_THREAD_STACK_DEFINE(stack, 4096);
static struct k_thread other;
static uint32_t other_ms;

static void run_other(void *joins, void *b, void *c)
{
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	if (joins != NULL) {
		push_limit_join(1U);
	}
	push_limit_from_now(1000U); /* no effect for a thread that is not a worker */
	other_ms = read_until_error();
}

static void with_other(void *joins)
{
	(void)k_thread_create(&other, stack, K_THREAD_STACK_SIZEOF(stack), run_other, joins, NULL,
			      NULL, K_PRIO_PREEMPT(1), 0U, K_NO_WAIT);
}

/* The page of the simulation uses sockets too. */
ZTEST(push_limit, test_another_thread_has_no_limit)
{
	push_limit_from_now(200U);
	with_other(NULL);
	zassert_within(read_until_error(), 200U, 25U);
	zassert_ok(k_thread_join(&other, K_MSEC(LONG_MS + 1000U)));
	zassert_true(other_ms >= LONG_MS);
}

ZTEST(push_limit, test_each_worker_has_its_own_limit)
{
	push_limit_from_now(200U);
	with_other(&other);
	zassert_within(read_until_error(), 200U, 25U);
	zassert_ok(k_thread_join(&other, K_MSEC(LONG_MS + 1000U)));
	zassert_within(other_ms, 1000U, 25U);
}

ZTEST_SUITE(push_limit, NULL, NULL, before, NULL, NULL);
