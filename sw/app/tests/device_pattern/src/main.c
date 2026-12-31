/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-018 (SYS-018; plan 39 section 4.8, N11): the frames of the device, against lists
 * written by hand. A person who sees no colours must see the difference also.
 */
#include <string.h>

#include <zephyr/ztest.h>

#include "device_pattern.h"
#include "flow/flow_fx.h"

static struct flow_frame f;

static uint32_t rgb(const struct led_rgb *c)
{
	return ((uint32_t)c->r << 16) | ((uint32_t)c->g << 8) | c->b;
}
static void frame(enum device_pattern p, uint32_t ms)
{
	(void)memset(&f, 0, sizeof(f));
	device_pattern_frame(p, &f, ms);
	for (uint32_t i = FLOW_RING_LEDS; i < FLOW_LEDS; i++) {
		zassert_equal(rgb(&f.led[i]), 0U, "the centre is dark");
	}
}
/* One bit for each LED that is on. */
static uint32_t on(void)
{
	uint32_t bits = 0U;

	for (uint32_t i = 0U; i < FLOW_RING_LEDS; i++) {
		bits |= (rgb(&f.led[i]) != 0U) ? (1UL << i) : 0U;
	}
	return bits;
}
static void expect(enum device_pattern p, uint32_t ms, uint32_t leds, uint32_t colour)
{
	frame(p, ms);
	zassert_equal(on(), leds, "pattern %d: %08x", (int)p, on());
	for (uint32_t i = 0U; i < FLOW_RING_LEDS; i++) {
		zassert_true(((leds >> i) & 1U) == 0U || (rgb(&f.led[i]) == colour), "LED %u", i);
	}
	zassert_false(f.has_ref);
}

ZTEST(device_pattern, test_the_steady_ones)
{
	for (uint32_t ms = 0U; ms <= 7000U; ms += 700U) {
		expect(DP_NONE, ms, 0U, 0U);
		expect(DP_START, ms, BIT(23), 0xFFFFFF);
		expect(DP_NOT_SET_UP, ms, BIT(23) | BIT(7), 0xFFFFFF);
		expect(DP_READY, ms, 0xFFFFFFFF, 0xFFFFFF);
		expect(DP_CONN_LOST, ms, BIT(23) | BIT(24) | BIT(7) | BIT(8), 0xFF8000);
		expect(DP_RESET, ms, 0x55555555, 0xFF0000);
		expect(DP_UPDATE, ms, 0x88888888, 0xFFFFFF);
	}
	expect(DP_COUNT, 0U, 0U, 0U);
}

ZTEST(device_pattern, test_connecting)
{
	expect(DP_CONNECTING, 0U, 0x7F800000, 0xFFFFFF);
	expect(DP_CONNECTING, 62U, 0x7F800000, 0xFFFFFF);
	expect(DP_CONNECTING, 63U, 0xFF000000, 0xFFFFFF);
	expect(DP_CONNECTING, 125U, 0xFE000001, 0xFFFFFF);
	expect(DP_CONNECTING, 1000U, 0x00007F80, 0xFFFFFF);
	expect(DP_CONNECTING, 1999U, 0x3FC00000, 0xFFFFFF);
	expect(DP_CONNECTING, 2000U, 0x7F800000, 0xFFFFFF);
}

/* Bright, at 40 % and bright again in 3.33 s. The reference does not change. */
ZTEST(device_pattern, test_setup)
{
	struct led_rgb full[FLOW_RING_LEDS];

	frame(DP_SETUP, 0U);
	zassert_equal(on(), 0xFFFFFFFF);
	zassert_true(f.has_ref);
	zassert_mem_equal(f.led, f.ref, sizeof(full));
	(void)memcpy(full, f.led, sizeof(full));
	zassert_equal(rgb(&full[0]), 0xFF0000);
	zassert_equal(rgb(&full[8]), 0x7FFF00);
	zassert_equal(rgb(&full[16]), 0x00FFFF);
	zassert_equal(rgb(&full[24]), 0x8000FF);
	for (uint32_t i = 0U; i < FLOW_RING_LEDS; i++) {
		zassert_not_equal(rgb(&full[i]), rgb(&full[(i + 1U) % FLOW_RING_LEDS]));
	}
	frame(DP_SETUP, 1666U);
	zassert_within(f.led[0].r, 102, 1);
	zassert_mem_equal(f.ref, full, sizeof(full));
	frame(DP_SETUP, 3333U);
	zassert_mem_equal(f.led, full, sizeof(full));
}

ZTEST(device_pattern, test_a_setup_that_failed)
{
	for (uint32_t ms = 0U; ms < 4000U; ms += 100U) {
		struct flow_frame good;

		frame(DP_SETUP, ms);
		good = f;
		frame(DP_SETUP_FAILED, ms);
		zassert_equal(on(), 0xFFFFF08F, "%08x", on());
		zassert_equal(rgb(&f.led[7]), 0xFF0000);
		for (uint32_t i = 0U; i < FLOW_RING_LEDS; i++) {
			if ((i < 4U) || (i > 11U)) {
				zassert_mem_equal(&f.led[i], &good.led[i], sizeof(good.led[i]));
			}
		}
	}
}

ZTEST_SUITE(device_pattern, NULL, NULL, NULL, NULL, NULL);
