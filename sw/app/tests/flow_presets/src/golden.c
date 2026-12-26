/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Golden frames of the presets (plan 30 T9, TC-359, SYS-061): the frame before the flash stage and
 * the limiter. The tables are written by hand from annex sections 9 and 11a. No difference is
 * allowed; a wrong table changes together with the requirement.
 */
#include "flow/flow_presets.h"
#include "flow_light.h"

#define GREY 0x333333U
#define RED 0xFF0000U
#define GREEN 0x00FF00U
#define BLUE 0x0000FFU
#define YELLOW 0xFFD000U
#define PURPLE 0xA000FFU
#define ORANGE 0xFF6000U

static void load(const char *name)
{
	for (size_t i = 0; i < flow_presets_count; i++) {
		if (strcmp(flow_presets[i].name, name) == 0) {
			light_load_text(flow_presets[i].text, flow_presets[i].len, 0);
			return;
		}
	}
	zassert_unreachable("no preset %s", name);
}
static void expect(uint8_t first, uint8_t end, uint32_t rgb)
{
	for (uint8_t i = first; i < end; i++) {
		zassert_equal(led_hex(&frame.led[i]), rgb, "LED %u: %06x, not %06x", i,
			      led_hex(&frame.led[i]), rgb);
	}
}
/* The whole ring has one colour and the centre is dark. */
static void ring(uint32_t rgb)
{
	expect(0, 32, rgb);
	expect(32, 36, 0);
}

ZTEST(flow_golden, test_the_first_frame_is_unknown)
{
	for (size_t i = 0; i < flow_presets_count; i++) {
		load(flow_presets[i].name);
		zassert_true(lit);
		ring(GREY);
	}
}

static void one_appearance(const char *preset, uint8_t source)
{
	static const struct {
		const char *state;
		uint32_t rgb;
	} steady[] = {
	    {"success", GREEN}, {"unstable", YELLOW}, {"aborted", PURPLE}, {"unknown", GREY}};
	uint32_t t = 20;

	load(preset);
	for (size_t i = 0; i < ARRAY_SIZE(steady); i++, t += 2000) {
		light_state(source, steady[i].state, t);
		for (uint32_t k = 0; k < 2000; k += 500) {
			light_at(t + k);
			ring(steady[i].rgb);
		}
	}
	/* failure: 500 ms on, 500 ms off */
	light_state(source, "failure", t);
	for (uint32_t k = 0; k < 4000; k += 20) {
		light_at(t + k);
		ring(k % 1000 < 500 ? RED : 0);
	}
	t += 4000;
	/* building: a head with a tail of 4 LEDs; 62.5 ms for one LED */
	light_state(source, "building", t);
	for (uint32_t head = 0; head < 40; head++) {
		light_at(t + (head * 125 + 1) / 2);
		for (uint32_t k = 0; k < 32; k++) {
			static const uint32_t tail[] = {255, 191, 127, 63};
			uint32_t behind = (head + 32 - k) % 32;

			expect(k, k + 1, behind < 4 ? tail[behind] : 0);
		}
		expect(32, 36, 0);
	}
}

ZTEST(flow_golden, test_default_status) { one_appearance("default-status", FLOW_N_SRC_PUSH); }

ZTEST(flow_golden, test_jenkins_build) { one_appearance("jenkins-build", FLOW_N_SRC_JENKINS); }

ZTEST(flow_golden, test_level_gauge)
{
	static const struct {
		int32_t level;
		uint8_t full;
		uint32_t next;
	} t[] = {{50, 16, 0},
		 {33, 10, 0x008E00}, /* 10.56 LEDs */
		 {100, 32, 0},
		 {1, 0, 0x005100}, /* 0.32 LED */
		 {0, 0, 0}};

	load("level-gauge");
	light_state(FLOW_N_SRC_PUSH, "success", 20);
	for (size_t i = 0; i < ARRAY_SIZE(t); i++) {
		light_number(FLOW_N_SRC_PUSH, 1, t[i].level, 1000U * (i + 1));
		light_at(1000U * (i + 1));
		zassert_true(lit);
		expect(0, t[i].full, GREEN);
		expect(t[i].full, MIN(t[i].full + 1, 32), t[i].next);
		expect(t[i].full + 1, 36, 0);
	}
}

ZTEST(flow_golden, test_blink_on_failure)
{
	load("blink-on-failure");
	light_state(FLOW_N_SRC_PUSH, "success", 1000);
	light_at(1000);
	ring(GREEN);
	light_state(FLOW_N_SRC_PUSH, "failure", 2000);
	for (uint32_t k = 0; k < 20000; k += 20) {
		light_at(2000 + k);
		ring(k >= 10000 || k % 1000 < 500 ? RED : 0);
	}
	light_state(FLOW_N_SRC_PUSH, "aborted", 30000);
	light_at(30000);
	ring(PURPLE);
}

ZTEST(flow_golden, test_meeting_and_build)
{
	load("meeting-and-build");
	light_state(FLOW_N_SRC_PUSH, "meeting", 1000);
	light_at(1000);
	ring(RED);
	light_state(FLOW_N_SRC_JENKINS, "failure", 2000);
	light_at(2000);
	ring(ORANGE);
	light_at(2500); /* 60 % */
	ring(0x993900);
	light_at(3000); /* 20 % */
	ring(0x331300);
	light_at(4000);
	ring(ORANGE);
	light_state(FLOW_N_SRC_JENKINS, "success", 5000);
	light_state(FLOW_N_SRC_PUSH, "free", 5000);
	light_at(5000);
	ring(GREEN);
}

ZTEST_SUITE(flow_golden, NULL, NULL, NULL, NULL, NULL);
