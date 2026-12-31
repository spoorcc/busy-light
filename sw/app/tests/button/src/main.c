/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-017, TC-391 (SYS-017; plan 39 section 4.7, N8): the functions of the button from the
 * level of the pin and the time.
 */
#include <zephyr/ztest.h>

#include "button/button.h"

static struct button b;
static uint32_t now;
static uint32_t seen[BA_LABEL + 1]; /* the actions */

static void hold(bool down, uint32_t ms)
{
	for (uint32_t i = 0U; i < ms; i++) {
		seen[button_step(&b, down, now)]++;
		now++;
	}
}

static uint32_t actions(void)
{
	return seen[BA_LIGHT] + seen[BA_SETUP] + seen[BA_FACTORY] + seen[BA_LABEL];
}

static void clear(void) { (void)memset(seen, 0, sizeof(seen)); }

static void before(void *unused)
{
	ARG_UNUSED(unused);
	b = (struct button){0};
	now = 0U;
	hold(false, BUTTON_START_MS);
	clear();
}

/* Presses at each side of each limit. The function starts at the release and not before. */
ZTEST(button, test_the_times)
{
	static const struct {
		uint32_t ms;
		enum button_action want;
	} all[] = {{31U, BA_LIGHT},   {999U, BA_LIGHT},	 {1000U, BA_NONE},     {4999U, BA_NONE},
		   {5000U, BA_SETUP}, {9999U, BA_SETUP}, {10000U, BA_FACTORY}, {20000U, BA_FACTORY},
		   {20001U, BA_NONE}, {20031U, BA_NONE}, {600000U, BA_NONE}};

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		clear();
		hold(true, all[i].ms);
		zassert_equal(actions(), 0U, "before the release of %u ms", all[i].ms);
		hold(false, 1000U);
		zassert_equal(actions(), (all[i].want != BA_NONE) ? 1U : 0U, "%u ms", all[i].ms);
		zassert_true(seen[all[i].want] >= 1U, "%u ms", all[i].ms);
	}
}

/* An update or something else took the button away: what is down now never counts. */
ZTEST(button, test_an_ignored_press)
{
	hold(true, 6000U);
	b = (struct button){.started = b.started, .ignored = true};
	hold(true, 12000U);
	zassert_equal(button_pattern(&b, now), DP_NONE);
	hold(false, 1000U);
	zassert_equal(actions(), 0U);
	hold(true, 200U);
	hold(false, 100U);
	zassert_equal(seen[BA_LIGHT], 1U, "the next one counts");
	/* from the start of the device */
	b = (struct button){.ignored = true};
	now = BUTTON_START_MS - 100U;
	clear();
	hold(true, 200U);
	zassert_true(b.started);
	b = (struct button){.ignored = true};
	now = 5U;
	hold(false, 10U);
	hold(true, 100U);
	hold(false, 100U);
	zassert_equal(actions(), 0U, "a press that begins before 10 s");
}

ZTEST(button, test_the_bounce)
{
	hold(true, 29U); /* no press at all */
	hold(false, 100U);
	zassert_equal(actions(), 0U);
	for (uint32_t i = 0U; i < 10U; i++) { /* one press that bounces at both ends */
		hold(true, 3U);
		hold(false, 3U);
	}
	hold(true, 200U);
	for (uint32_t i = 0U; i < 10U; i++) {
		hold(false, 3U);
		hold(true, 3U);
	}
	hold(false, 500U);
	zassert_equal(actions(), 1U);
	zassert_equal(seen[BA_LIGHT], 1U);
	/* a short break is no release */
	clear();
	hold(true, 3000U);
	hold(false, 20U);
	hold(true, 3000U);
	hold(false, 100U);
	zassert_equal(seen[BA_SETUP], 1U);
	zassert_equal(actions(), 1U);
}

ZTEST(button, test_the_pattern)
{
	uint32_t from = now;

	for (uint32_t ms = 0U; ms <= 20100U; ms++) {
		enum device_pattern want = (ms < 5000U)	    ? DP_NONE
					   : (ms < 10000U)  ? DP_SETUP
					   : (ms <= 20000U) ? DP_RESET
							    : DP_NONE;

		hold(true, 1U);
		zassert_equal(button_pattern(&b, from + ms), want, "%u ms", ms);
	}
	hold(false, 100U);
	zassert_equal(button_pattern(&b, now), DP_NONE);
}

/* The button can be down at a power-on by accident; the label comes one time. */
ZTEST(button, test_the_first_10_s)
{
	static const uint32_t from[] = {0U, 1U, 5000U, 9969U, 9999U};

	for (size_t i = 0U; i < ARRAY_SIZE(from); i++) {
		b = (struct button){0};
		now = 0U;
		clear();
		hold(false, from[i]);
		hold(true, 2990U);
		zassert_equal(actions(), 0U);
		hold(true, 9000U);
		zassert_equal(seen[BA_LABEL], 1U, "from %u ms", from[i]);
		zassert_equal(button_pattern(&b, now), DP_NONE);
		hold(false, 100U);
		zassert_equal(actions(), 1U, "no other function");
		/* the next press is a normal one */
		hold(true, 6000U);
		hold(false, 100U);
		zassert_equal(seen[BA_SETUP], 1U);
	}
	b = (struct button){0};
	now = 0U;
	clear();
	hold(true, 500U);
	hold(false, 100U);
	zassert_equal(actions(), 0U, "a short press does nothing also");
}

/* 49.7 days after the start the number begins again. */
ZTEST(button, test_the_clock_wraps)
{
	hold(false, 100U);
	now = UINT32_MAX - 2000U;
	b.edge_ms = now;
	hold(true, 6000U);
	hold(false, 100U);
	zassert_equal(seen[BA_SETUP], 1U);
	hold(true, 200U); /* now is small, but the start is long ago */
	hold(false, 100U);
	zassert_equal(seen[BA_LIGHT], 1U);
	zassert_equal(actions(), 2U);
	/* a button that is stuck for longer than one wrap */
	hold(true, 30000U);
	now = b.down_ms + 6000U;
	hold(true, 1U);
	zassert_equal(button_pattern(&b, now), DP_NONE);
	hold(false, 100U);
	zassert_equal(actions(), 2U);
}

ZTEST_SUITE(button, NULL, NULL, before, NULL, NULL);
