/* SPDX-License-Identifier: Apache-2.0 */
/* TC-396 (SW-036): the list of events. */
#include <zephyr/kernel.h>
#include <zephyr/ztest.h>

#include "event_log.h"

ZTEST(event_log, test_the_list)
{
	struct event got[EVENT_LOG_MAX + 1U] = {0};
	uint32_t from;

	zassert_equal(event_log_read(got, ARRAY_SIZE(got)), 0U);
	k_msleep(2500);
	event_log_add(EV_JOINED);
	from = k_uptime_seconds();
	k_msleep(3000);
	event_log_add(EV_LOGIN);
	zassert_equal(event_log_read(got, ARRAY_SIZE(got)), 2U);
	zassert_equal(got[0].kind, EV_LOGIN);
	zassert_equal(got[1].kind, EV_JOINED);
	zassert_equal(got[1].at_s, from);
	zassert_equal(got[0].at_s, from + 3U);
	zassert_equal(event_log_read(got, 1U), 1U);
	zassert_equal(got[0].kind, EV_LOGIN, "the newest");
	/* the same one again keeps one place */
	for (uint32_t i = 0U; i < 70000U; i++) {
		event_log_add(EV_LOGIN_WRONG);
	}
	k_msleep(1000);
	event_log_add(EV_LOGIN_WRONG);
	zassert_equal(event_log_read(got, ARRAY_SIZE(got)), 3U);
	zassert_equal(got[0].count, UINT16_MAX);
	zassert_equal(got[0].at_s, from + 4U);
	zassert_equal(got[1].count, 1U);
	/* the oldest goes */
	for (uint32_t i = 0U; i < (EVENT_LOG_MAX * 2U); i++) {
		event_log_add(((i & 1U) == 0U) ? EV_TOKEN : EV_NETWORK);
	}
	zassert_equal(event_log_read(got, ARRAY_SIZE(got)), EVENT_LOG_MAX);
	for (uint32_t i = 0U; i < EVENT_LOG_MAX; i++) {
		zassert_equal(got[i].kind, ((i & 1U) == 0U) ? EV_NETWORK : EV_TOKEN);
	}
}

/* Nobody without the password can push the change of the token out of the list. */
ZTEST(event_log, test_the_strangers)
{
	struct event got[EVENT_LOG_MAX];
	size_t before;

	event_log_add(EV_TOKEN);
	before = event_log_read(got, ARRAY_SIZE(got));
	for (uint32_t i = 0U; i < 100U; i++) {
		event_log_add(EV_LOGIN_WRONG);
		event_log_add(EV_LOGIN_WAIT);
		event_log_add(EV_LOST);
		k_msleep(1000);
		event_log_add(EV_JOINED);
	}
	zassert_equal(event_log_read(got, ARRAY_SIZE(got)), MIN(before + 4U, EVENT_LOG_MAX));
	zassert_equal(got[0].kind, EV_JOINED);
	zassert_equal(got[1].kind, EV_LOST);
	zassert_equal(got[2].kind, EV_LOGIN_WAIT);
	zassert_equal(got[3].kind, EV_LOGIN_WRONG);
	zassert_equal(got[4].kind, EV_TOKEN);
	zassert_equal(got[3].count, 100U);
	zassert_true(got[0].at_s > got[1].at_s);
	event_log_add(EV_LOGIN);
	event_log_add(EV_LOGIN_WRONG);
	(void)event_log_read(got, ARRAY_SIZE(got));
	zassert_equal(got[0].count, 1U, "a new one behind the login of the user");
}

ZTEST_SUITE(event_log, NULL, NULL, NULL, NULL, NULL);
