/* SPDX-License-Identifier: Apache-2.0 */
/* TC-387 (SYS-006, SYS-010, SW-028, RISK-071; plan 38 M5): when the next poll starts. Each test
 * runs at time 0 and at a time where the clock of 32 bits goes round. */
#include <zephyr/ztest.h>

#include "poll/poll_plan.h"

#define STARTS 2U

static const uint32_t starts[STARTS] = {0U, UINT32_MAX - 5000U};
static struct poll_plan p;

/* wait_ms after `from` the poll starts, and not 1 ms earlier. */
static void next_at(uint32_t from, uint32_t wait_ms)
{
	zassert_equal(poll_plan_wait(&p, from), wait_ms);
	zassert_equal(poll_plan_wait(&p, from + wait_ms - 1U), 1U);
	zassert_equal(poll_plan_wait(&p, from + wait_ms), 0U);
	zassert_equal(poll_plan_wait(&p, from + wait_ms + 1U), 0U, "late");
}

ZTEST(poll_plan, test_interval)
{
	static const uint32_t intervals[] = {10000U, 30000U, 3600000U};

	for (size_t s = 0U; s < STARTS; s++) {
		p = (struct poll_plan){0};
		zassert_equal(poll_plan_wait(&p, starts[s]), 0U, "the first poll starts at once");
		for (size_t i = 0U; i < ARRAY_SIZE(intervals); i++) {
			poll_plan_done(&p, starts[s], intervals[i], POLL_OK, true);
			next_at(starts[s], intervals[i]);
		}
	}
}

ZTEST(poll_plan, test_failures)
{
	for (size_t s = 0U; s < STARTS; s++) {
		p = (struct poll_plan){0};
		for (int r = POLL_TIME; r <= POLL_TIMEOUT; r++) {
			if ((r == POLL_LOGIN) || (r == POLL_PERMISSION)) {
				continue;
			}
			poll_plan_done(&p, starts[s], 10000U, (enum poll_reason)r, (r % 2) == 0);
			next_at(starts[s], 10000U);
			poll_plan_done(&p, starts[s], 300001U, (enum poll_reason)r, true);
			next_at(starts[s], POLL_WAIT_FAILED_MS);
			/* the third failure: two waits and at most 20 s for each poll */
			zassert_true(((2U * p.wait_ms) + 20000U) <= 660000U);
		}
	}
}

ZTEST(poll_plan, test_refused_logins)
{
	for (size_t s = 0U; s < STARTS; s++) {
		uint32_t t = starts[s];

		p = (struct poll_plan){0};
		poll_plan_done(&p, t, 10000U, POLL_LOGIN, true);
		next_at(t, POLL_WAIT_LOGIN_MS);
		t += POLL_WAIT_LOGIN_MS;
		poll_plan_done(&p, t, 3600000U, POLL_PERMISSION, true);
		next_at(t, POLL_WAIT_LOGIN_MS);
		/* another failure between them does not start the count again */
		t += POLL_WAIT_LOGIN_MS;
		poll_plan_done(&p, t, 10000U, POLL_CONNECT, false);
		next_at(t, 10000U);
		t += 10000U;
		poll_plan_done(&p, t, 10000U, POLL_LOGIN, true);
		zassert_equal(poll_plan_wait(&p, t), POLL_STOPPED);
		zassert_equal(poll_plan_wait(&p, t + 3600000U), POLL_STOPPED);
		poll_plan_flow(&p);
		zassert_equal(poll_plan_wait(&p, t + 3600000U), POLL_STOPPED, "another flow");
		poll_plan_done(&p, t, 10000U, POLL_LOGIN, true);
		zassert_equal(p.refused, POLL_LOGINS_MAX);
		poll_plan_connection(&p);
		next_at(t, POLL_GAP_MS);
		zassert_equal(p.refused, 0U);
	}
}

/* The server can count a login that it does not answer (RV-052 finding 3 of the second lens). */
ZTEST(poll_plan, test_a_login_without_an_answer_after_a_refused_one)
{
	p = (struct poll_plan){0};
	poll_plan_done(&p, 0U, 10000U, POLL_LOGIN, true);
	poll_plan_done(&p, 0U, 10000U, POLL_TIMEOUT, true);
	next_at(0U, POLL_WAIT_LOGIN_MS);
	zassert_equal(p.refused, 1U);
	poll_plan_done(&p, 0U, 3600000U, POLL_HTTP, true);
	next_at(0U, POLL_WAIT_FAILED_MS);
	poll_plan_done(&p, 0U, 10000U, POLL_CONNECT, false);
	next_at(0U, 10000U);
	poll_plan_done(&p, 0U, 10000U, POLL_OK, true);
	poll_plan_done(&p, 0U, 10000U, POLL_TIMEOUT, true);
	next_at(0U, 10000U);
}

ZTEST(poll_plan, test_a_good_poll_starts_the_count_again)
{
	p = (struct poll_plan){0};
	for (uint32_t i = 0U; i < 5U; i++) {
		poll_plan_done(&p, 0U, 10000U, POLL_LOGIN, true);
		poll_plan_done(&p, 0U, 10000U, POLL_LOGIN, true);
		poll_plan_done(&p, 0U, 10000U, POLL_OK, true);
		next_at(0U, 10000U);
	}
}

ZTEST(poll_plan, test_changes)
{
	for (size_t s = 0U; s < STARTS; s++) {
		p = (struct poll_plan){0};
		poll_plan_flow(&p);
		zassert_equal(poll_plan_wait(&p, starts[s]), 0U, "no poll yet");
		poll_plan_connection(&p);
		zassert_equal(poll_plan_wait(&p, starts[s]), 0U, "no poll yet");
		poll_plan_done(&p, starts[s], 3600000U, POLL_OK, true);
		poll_plan_flow(&p);
		next_at(starts[s], POLL_GAP_MS);
		poll_plan_done(&p, starts[s], 3600000U, POLL_OK, true);
		poll_plan_connection(&p);
		next_at(starts[s], POLL_GAP_MS);
		/* a refused login: another flow does not change the wait */
		poll_plan_done(&p, starts[s], 10000U, POLL_LOGIN, true);
		poll_plan_flow(&p);
		next_at(starts[s], POLL_WAIT_LOGIN_MS);
	}
}

ZTEST(poll_plan, test_abandoned)
{
	p = (struct poll_plan){0};
	poll_plan_done(&p, 0U, 10000U, POLL_LOGIN, true);
	poll_plan_done(&p, 100U, 10000U, POLL_ABANDONED, true);
	zassert_equal(p.refused, 1U, "it does not count");
	next_at(100U, POLL_GAP_MS);
}

ZTEST_SUITE(poll_plan, NULL, NULL, NULL, NULL, NULL);
