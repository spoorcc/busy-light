/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-395 (SW-035; plan 39 section 4.11, N13): a network thread that hangs restarts the device, at
 * most one time in an hour, and the light does not wait for it.
 */
#include <zephyr/ztest.h>

#include "fake_restart.h"
#include "supervision.h"

static uint32_t now;
static bool server = true;
static bool wifi = true;

/* The main loop. The number of the restarts. */
static uint32_t run(uint32_t seconds)
{
	uint32_t n = 0U;

	for (uint32_t t = 0U; t < (seconds * 50U); t++) {
		now += 20U;
		if (server && ((t % 500U) == 0U)) {
			supervision_alive(SV_SERVER);
		}
		if (wifi && ((t % 50U) == 0U)) {
			supervision_alive(SV_WIFI);
		}
		n += supervision_step(now) ? 1U : 0U;
	}
	return n;
}

ZTEST(supervision, test_1_no_thread)
{
	server = false;
	wifi = false;
	zassert_equal(run(200U), 0U, "a device without a network");
	zassert_false(supervision_healthy(now, 10000U));
	server = true;
	(void)run(1U);
	zassert_false(supervision_healthy(now, 10000U), "only one of the two");
}

ZTEST(supervision, test_2_a_thread_that_hangs)
{
	server = true;
	wifi = true;
	zassert_equal(run(7200U), 0U);
	zassert_true(supervision_healthy(now, 10020U));
	wifi = false;
	(void)run(8U);
	zassert_true(supervision_healthy(now, 10020U));
	(void)run(3U);
	zassert_false(supervision_healthy(now, 10020U));
	zassert_equal(run(47U), 0U);
	zassert_equal(run(4U), 1U);
	zassert_within(fake_restart.pause_s, SUPERVISION_PAUSE_S, 4U);
	/* the next one after an hour, and not each minute */
	zassert_equal(run(3500U), 0U);
	zassert_equal(run(200U), 1U);
	/* it came back in time: nothing */
	wifi = true;
	(void)run(4000U);
	server = false;
	zassert_equal(run(45U), 0U);
	server = true;
	zassert_equal(run(10U), 0U);
	server = false;
	zassert_equal(run(70U), 1U, "the other thread also");
	server = true;
}

/* The pause goes on after a restart; it ends after its time and not before. */
ZTEST(supervision, test_3_the_pause)
{
	(void)run(10U);
	fake_restart.pause_s = 100U;
	(void)run(50U);
	zassert_within(fake_restart.pause_s, 50U, 1U);
	(void)run(60U);
	zassert_equal(fake_restart.pause_s, 0U);
	zassert_equal(fake_restart.restarts, 0U, "the caller does it");
}

/* The clock of the main loop begins again after 49.7 days. */
ZTEST(supervision, test_4_the_clock_wraps)
{
	(void)run(10U);
	now = UINT32_MAX - 30000U;
	supervision_alive(SV_SERVER);
	supervision_alive(SV_WIFI);
	(void)supervision_step(now);
	fake_restart.pause_s = 0U;
	zassert_equal(run(300U), 0U);
}

ZTEST_SUITE(supervision, NULL, NULL, NULL, NULL, NULL);
