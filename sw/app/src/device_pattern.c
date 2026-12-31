/* SPDX-License-Identifier: Apache-2.0 */
/* See device_pattern.h. */
#include "device_pattern.h"

#include "flow/flow_fx.h"

/* LEDs 23 and 24 are the ones at the top, 7 and 8 those at the bottom (sim_led_layout.py). */
#define TOP 23U
#define BOTTOM 7U
#define ARC 8U /* LEDs */
#define TURN_MS 2000U
#define BREATH_MS 3333U /* 0.3 Hz */
#define BREATH_MIN 40U	/* percent */
#define UPDATE_STEP 4U	/* 8 LEDs with equal gaps */
#define GAP_FIRST 4U	/* of 8 LEDs, with BOTTOM in it */

static const struct led_rgb white = {0xFFU, 0xFFU, 0xFFU};
static const struct led_rgb red = {0xFFU, 0U, 0U};
static const struct led_rgb amber = {0xFFU, 0x80U, 0U};

/* The colour circle in one turn: 6 parts of 256 steps. */
static struct led_rgb hue(uint32_t led)
{
	uint32_t at = (led * 6U * 256U) / FLOW_RING_LEDS;
	uint8_t up = (uint8_t)(at % 256U);
	uint8_t down = (uint8_t)(255U - up);
	const struct led_rgb parts[] = {{0xFFU, up, 0U},   {down, 0xFFU, 0U}, {0U, 0xFFU, up},
					{0U, down, 0xFFU}, {up, 0U, 0xFFU},   {0xFFU, 0U, down}};

	return parts[at / 256U];
}

/* The reference is the brightest frame, so the limiter does not make the change flat. */
static void rainbow(struct flow_frame *f, uint32_t elapsed_ms)
{
	const struct flow_pulse breath = {BREATH_MS, BREATH_MIN};

	for (uint32_t i = 0U; i < FLOW_RING_LEDS; i++) {
		f->ref[i] = hue(i);
		f->led[i] = flow_fx_pulse(f->ref[i], breath, elapsed_ms);
	}
	f->has_ref = true;
}

static void failed_gap(struct flow_frame *f)
{
	const struct led_rgb dark = {0U, 0U, 0U};

	for (uint32_t i = GAP_FIRST; i < (GAP_FIRST + ARC); i++) {
		f->ref[i] = dark;
		f->led[i] = dark;
	}
	f->ref[BOTTOM] = red;
	f->led[BOTTOM] = red;
}

void device_pattern_frame(enum device_pattern p, struct flow_frame *f, uint32_t elapsed_ms)
{
	uint32_t turn = ((elapsed_ms % TURN_MS) * FLOW_RING_LEDS) / TURN_MS;

	switch (p) {
	case DP_START:
		f->led[TOP] = white;
		break;
	case DP_NOT_SET_UP:
		f->led[TOP] = white;
		f->led[BOTTOM] = white;
		break;
	case DP_SETUP:
		rainbow(f, elapsed_ms);
		break;
	case DP_SETUP_FAILED:
		rainbow(f, elapsed_ms);
		failed_gap(f);
		break;
	case DP_CONNECTING:
		for (uint32_t i = 0U; i < ARC; i++) {
			f->led[(TOP + turn + i) % FLOW_RING_LEDS] = white;
		}
		break;
	case DP_READY:
		for (uint32_t i = 0U; i < FLOW_RING_LEDS; i++) {
			f->led[i] = white;
		}
		break;
	case DP_CONN_LOST:
		f->led[TOP] = amber;
		f->led[TOP + 1U] = amber;
		f->led[BOTTOM] = amber;
		f->led[BOTTOM + 1U] = amber;
		break;
	case DP_RESET:
		for (uint32_t i = 0U; i < FLOW_RING_LEDS; i += 2U) {
			f->led[i] = red;
		}
		break;
	case DP_UPDATE:
		for (uint32_t i = TOP % UPDATE_STEP; i < FLOW_RING_LEDS; i += UPDATE_STEP) {
			f->led[i] = white;
		}
		break;
	default: /* DP_NONE: dark */
		break;
	}
}
