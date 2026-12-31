/* SPDX-License-Identifier: Apache-2.0 */
/*
 * LED output: the single choke point and a total-current limiter (plan 13 S2; SW-011, ADR-0004
 * item 3 and item 5, ADR-0030). Pure C, no Zephyr include. Every frame passes through
 * led_out_submit. The estimate of the sent frame never exceeds the available budget.
 *
 * Arithmetic (integers only, units are microamps):
 *   sum(frame)  = sum over LEDs and channels of value x i_ch_ua[channel]     (255 x the current)
 *   est(frame)  = ceil(sum / 255)                                             (uA)
 *   avail       = budget - n_led x i_dark_ua, or 0 when that is not positive
 *   A frame with est <= avail is sent unchanged. Otherwise every channel becomes
 *   floor(value x s / 256) with ONE scale s in 0..255: the largest s whose sent frame still has
 *   est <= avail (the rule of the S1 analysis, docs/verification/reports/power-budget-no-gate.md
 *   section 3; plan 13 section 4 names the proportional start value floor(256 x avail / est) as
 *   the first guess; the largest fitting scale is never smaller).
 *
 * Why the bound holds: est of the sent frame is at most avail by the choice of s. The fit test is
 * monotone in s (a larger s never lowers a floored channel), so the search finds the largest
 * s. A frame that is sent again after limiting has est <= avail, so the second pass changes
 * nothing. s < 256 whenever a frame does not fit, so no channel rises.
 *
 * Overflow: init checks 255 x n_led x (sum of i_ch_ua) and n_led x i_dark_ua against 32 bits, so
 * every sum below fits uint32_t.
 */
#ifndef LUMNAL_LED_OUT_H
#define LUMNAL_LED_OUT_H

#include <stdbool.h>
#include <stdint.h>

#include "led_rgb.h"

enum led_out_result {
	LED_OUT_SENT,      /* the frame went out unchanged */
	LED_OUT_LIMITED,   /* every channel was scaled by one factor below 1 */
	LED_OUT_NO_BUDGET  /* a request with a lit channel went out all dark */
};

struct led_out_config {
	uint32_t i_ch_ua[3];  /* red, green, blue channel at 255, with the S1 margin */
	uint32_t i_dark_ua;   /* dark current of one LED, with the S1 margin */
	uint16_t n_led;
};

/* The cap in force in microamps. The glue wraps power_cap_budget_ua. */
typedef uint32_t (*led_budget_fn)(void *user);

struct led_out_ctx {
	struct led_out_config cfg;
	led_budget_fn budget;
	void *budget_user;
	struct led_rgb *held;       /* the last request, n_led entries, caller's buffer */
	struct led_rgb *reference;  /* the full-scale frame, n_led entries, caller's buffer */
	struct led_rgb *out;        /* the frame that goes to the driver, n_led entries */
	bool have_request;
	bool have_reference;
	uint32_t last_budget_ua;    /* the budget of the last send */
};

/*
 * The three buffers have n_led entries each and belong to the caller (no allocation). Sends the
 * all-dark frame first (ADR-0004 item 5): the driver must be ready.
 * Returns 0, or -EINVAL for a null pointer, n_led of zero, or a sum that could pass 32 bits.
 */
int led_out_init(struct led_out_ctx *o, const struct led_out_config *cfg, led_budget_fn budget,
		 void *budget_user, struct led_rgb *held, struct led_rgb *reference,
		 struct led_rgb *out);

/* Keeps the request, limits it to the budget in force and sends it. n_led entries. */
enum led_out_result led_out_submit(struct led_out_ctx *o, const struct led_rgb *frame);

/*
 * Optional: fixes the scale of an animation that knows its peak frame. While a reference is set,
 * the scale is the smaller of the scale of the frame and the scale of the reference, so it does
 * not change while the lit count changes. NULL returns to the per-frame limiter. Takes effect
 * at the next send.
 */
void led_out_set_reference(struct led_out_ctx *o, const struct led_rgb *full_scale_frame_or_null);

/* Every loop pass: sends the held request again, limited again, when the budget changed. */
void led_out_poll(struct led_out_ctx *o);

/* True: the driver got the last request, with the budget in force. */
bool led_out_settled(const struct led_out_ctx *o);

#endif /* LUMNAL_LED_OUT_H */
