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

ZTEST_SUITE(event_log, NULL, NULL, NULL, NULL, NULL);
