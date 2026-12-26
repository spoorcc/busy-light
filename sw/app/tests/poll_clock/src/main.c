/* SPDX-License-Identifier: Apache-2.0 */
/* TC-387 (SYS-031, SW-028; plan 38 M6): when the firmware asks for the time, and which answer it
 * takes. The clock keeps its state, so the tests go on from "no time yet" in one test. */
#include <errno.h>
#include <string.h>

#include <zephyr/net/sntp.h>
#include <zephyr/sys/clock.h>
#include <zephyr/ztest.h>

#include "poll/poll_clock.h"
#include "poll/poll_lookup.h"

#define GOOD ((uint64_t)LUMNAL_BUILD_TIME + 1000U)
#define LAST ((uint64_t)LUMNAL_BUILD_TIME + (20ULL * 365U * 86400U))
#define SERVER "Time.example.com:1123"
#define HOUR 3600
#define LIMIT_MS 7000U

struct answer {
	int rc;
	uint64_t seconds;
};
static struct {
	struct answer answers[8]; /* of the questions; all zero: no answer */
	uint32_t questions;
	uint32_t opens;
	uint32_t closes;
	uint32_t lookups;
	uint32_t lookup_ms;
	uint32_t last_ms; /* the limit of the last question */
	int init_error;
	int set_error;
	enum poll_reason lookup;
	uint64_t clock;
} fake;

const struct flow_host_ctx poll_self = {0};

enum poll_reason poll_lookup(const char *host, uint16_t port, const struct flow_host_ctx *self,
			     struct net_sockaddr_in *to)
{
	zassert_str_equal(host, "time.example.com");
	zassert_equal(port, 1123U);
	zassert_equal(self, &poll_self);
	*to = (struct net_sockaddr_in){.sin_port = 55U};
	fake.lookups++;
	k_msleep((int32_t)fake.lookup_ms);
	return fake.lookup;
}

int __wrap_sntp_init(struct sntp_ctx *ctx, const struct net_sockaddr *addr, net_socklen_t len);
int __wrap_sntp_query(struct sntp_ctx *ctx, uint32_t timeout, struct sntp_time *ts);
void __wrap_sntp_close(struct sntp_ctx *ctx);
int __wrap_z_impl_sys_clock_settime(int id, const struct timespec *t);

int __wrap_sntp_init(struct sntp_ctx *ctx, const struct net_sockaddr *addr, net_socklen_t len)
{
	ARG_UNUSED(ctx);
	ARG_UNUSED(len);
	zassert_equal(((const struct net_sockaddr_in *)addr)->sin_port, 55U);
	if (fake.init_error != 0) {
		return fake.init_error;
	}
	fake.opens++;
	return 0;
}
int __wrap_sntp_query(struct sntp_ctx *ctx, uint32_t timeout, struct sntp_time *ts)
{
	const struct answer *a = &fake.answers[fake.questions];

	ARG_UNUSED(ctx);
	zassert_true(fake.questions < ARRAY_SIZE(fake.answers));
	fake.questions++;
	fake.last_ms = timeout;
	if ((a->rc == 0) && (a->seconds == 0U)) {
		k_msleep((int32_t)timeout);
		return -ETIMEDOUT;
	}
	ts->seconds = a->seconds;
	return a->rc;
}
void __wrap_sntp_close(struct sntp_ctx *ctx)
{
	ARG_UNUSED(ctx);
	fake.closes++;
}
int __wrap_z_impl_sys_clock_settime(int id, const struct timespec *t)
{
	zassert_equal(id, SYS_CLOCK_REALTIME);
	if (fake.set_error != 0) {
		return fake.set_error;
	}
	fake.clock = (uint64_t)t->tv_sec;
	return 0;
}

static void begin(void)
{
	(void)memset(&fake, 0, sizeof(fake));
	fake.lookup = POLL_OK;
}

static void expect(bool again, int rc, uint32_t questions)
{
	uint32_t from = k_uptime_get_32();

	zassert_equal(poll_clock_ready(SERVER, again, LIMIT_MS), rc);
	zassert_equal(fake.questions, questions, "%u questions", fake.questions);
	zassert_equal(fake.closes, fake.opens);
	zassert_true((k_uptime_get_32() - from) <= (LIMIT_MS + 50U));
}

static void no_time_yet(void)
{
	begin(); /* no answer: three questions of 2 s */
	expect(false, -POLL_TIME, 3U);
	zassert_equal(fake.last_ms, 2000U);

	begin(); /* only false answers */
	for (uint32_t i = 0U; i < 8U; i++) {
		fake.answers[i] = (struct answer){-ERANGE, GOOD};
	}
	expect(false, -POLL_TIME, 3U);

	begin(); /* one second before the build, and one second too late */
	fake.answers[0].seconds = (uint64_t)LUMNAL_BUILD_TIME - 1U;
	fake.answers[1].seconds = LAST + 1U;
	fake.answers[2].seconds = 1U;
	expect(false, -POLL_TIME, 3U);
	zassert_equal(fake.clock, 0U);

	begin(); /* the clock does not take a good time */
	fake.answers[0].seconds = GOOD;
	fake.answers[1].seconds = GOOD;
	fake.answers[2].seconds = GOOD;
	fake.set_error = -EINVAL;
	expect(false, -POLL_TIME, 3U);

	begin();
	fake.lookup = POLL_NAME;
	expect(false, -POLL_TIME, 0U);
	begin();
	fake.init_error = -ENOMEM;
	expect(false, -POLL_TIME, 0U);
	zassert_equal(poll_clock_ready("a b", false, LIMIT_MS), -POLL_TIME);

	begin(); /* a slow lookup: the questions stay in the limit */
	fake.lookup_ms = 4500U;
	expect(false, -POLL_TIME, 2U);
	zassert_within(fake.last_ms, 500U, 25U);
	begin();
	fake.lookup_ms = 9000U;
	zassert_equal(poll_clock_ready(SERVER, false, LIMIT_MS), -POLL_TIME);
	zassert_equal(fake.questions, 0U);
}

ZTEST(poll_clock, test_all)
{
	no_time_yet();

	begin(); /* one lost answer */
	fake.answers[1].seconds = GOOD;
	expect(false, 0, 2U);
	zassert_equal(fake.clock, GOOD);

	begin(); /* there is a time: no question */
	expect(false, 0, 0U);
	zassert_equal(fake.lookups, 0U);

	/* a certificate with a wrong date: a question at once, and then not for 10 min */
	fake.answers[0].seconds = LAST;
	expect(true, 0, 1U);
	zassert_equal(fake.clock, LAST);
	k_sleep(K_MINUTES(9));
	expect(true, 0, 1U);
	k_sleep(K_MINUTES(1));
	fake.answers[1].seconds = (uint64_t)LUMNAL_BUILD_TIME;
	expect(true, 0, 2U);
	zassert_equal(fake.clock, (uint64_t)LUMNAL_BUILD_TIME);

	begin(); /* 24 h later */
	k_sleep(K_SECONDS((24 * HOUR) - 1));
	expect(false, 0, 0U);
	k_sleep(K_SECONDS(1));
	expect(false, 0, 3U); /* no answer: the old time stays */
	zassert_equal(fake.clock, 0U);
	begin();
	expect(false, 0, 0U); /* the next question is 10 min later */
	k_sleep(K_MINUTES(10));
	fake.answers[0].seconds = GOOD;
	expect(false, 0, 1U);
	begin();
	expect(false, 0, 0U);

	/* the user corrects the time server: the time of the old one has no value (RV-052) */
	fake.answers[3].seconds = LAST;
	fake.answers[4].seconds = GOOD;
	poll_clock_forget();
	zassert_equal(poll_clock_ready(SERVER, false, LIMIT_MS), -POLL_TIME);
	zassert_equal(fake.questions, 3U);
	expect(false, 0, 4U);
	zassert_equal(fake.clock, LAST);
	expect(false, 0, 4U);
	poll_clock_forget();
	expect(true, 0, 5U);
	zassert_equal(fake.clock, GOOD);
}

ZTEST_SUITE(poll_clock, NULL, NULL, NULL, NULL, NULL);
