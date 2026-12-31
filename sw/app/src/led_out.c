/* SPDX-License-Identifier: Apache-2.0 */
/*
 * LED output limiter, see led_out.h for the arithmetic and the argument. Requirement SW-011
 * (plan 13). The only file that calls led_driver_send (scripts/check_led_choke_point.py).
 */
#include "led_out.h"

#include <errno.h>
#include <stddef.h>

#include "led_driver.h"

#define SCALE_STEPS 256U
#define SCALE_MAX 255U
#define CH_FULL 255U

/* sum(frame at scale s) = sum of floor(value x s / 256) x i_ch_ua; s = 256 is the frame itself. */
static uint32_t frame_sum(const struct led_out_config *cfg, const struct led_rgb *f, uint32_t s)
{
	uint32_t sum = 0U;

	for (uint16_t i = 0U; i < cfg->n_led; i++) {
		sum += (((uint32_t)f[i].r * s) / SCALE_STEPS) * cfg->i_ch_ua[0];
		sum += (((uint32_t)f[i].g * s) / SCALE_STEPS) * cfg->i_ch_ua[1];
		sum += (((uint32_t)f[i].b * s) / SCALE_STEPS) * cfg->i_ch_ua[2];
	}
	return sum;
}

/* est = ceil(sum / 255) in microamps. */
static uint32_t estimate_ua(uint32_t sum)
{
	return (sum / CH_FULL) + (((sum % CH_FULL) != 0U) ? 1U : 0U);
}

static bool fits(const struct led_out_config *cfg, const struct led_rgb *f, uint32_t s,
		 uint32_t avail_ua)
{
	return estimate_ua(frame_sum(cfg, f, s)) <= avail_ua;
}

/* The largest s in 0..255 for which the scaled frame fits. Scale 0 fits (est 0, avail above 0),
 * scale 256 does not (the caller tested it). The fit test is monotone in s, so a bisection
 * finds the largest. Eight steps. */
static uint32_t largest_fit_scale(const struct led_out_config *cfg, const struct led_rgb *f,
				  uint32_t avail_ua)
{
	uint32_t lo = 0U;
	uint32_t hi = SCALE_MAX;

	while (lo < hi) {
		uint32_t mid = (lo + hi + 1U) / 2U;

		if (fits(cfg, f, mid, avail_ua)) {
			lo = mid;
		} else {
			hi = mid - 1U;
		}
	}
	return lo;
}

static bool frame_lit(const struct led_out_config *cfg, const struct led_rgb *f)
{
	for (uint16_t i = 0U; i < cfg->n_led; i++) {
		if ((f[i].r != 0U) || (f[i].g != 0U) || (f[i].b != 0U)) {
			return true;
		}
	}
	return false;
}

static uint32_t available_ua(const struct led_out_config *cfg, uint32_t budget_ua)
{
	uint32_t dark = (uint32_t)cfg->n_led * cfg->i_dark_ua; /* bound checked at init */

	return (budget_ua > dark) ? (budget_ua - dark) : 0U;
}

int led_out_init(struct led_out_ctx *o, const struct led_out_config *cfg, led_budget_fn budget,
		 void *budget_user, struct led_rgb *held, struct led_rgb *reference,
		 struct led_rgb *out)
{
	uint64_t ch_sum;

	if ((o == NULL) || (cfg == NULL) || (budget == NULL) || (held == NULL) ||
	    (reference == NULL) || (out == NULL) || (cfg->n_led == 0U)) {
		return -EINVAL;
	}
	/* SW-011: every sum below must fit 32 bits. */
	ch_sum = (uint64_t)cfg->i_ch_ua[0] + cfg->i_ch_ua[1] + cfg->i_ch_ua[2];
	if (((uint64_t)CH_FULL * cfg->n_led * ch_sum) > (uint64_t)UINT32_MAX) {
		return -EINVAL;
	}
	if (((uint64_t)cfg->n_led * cfg->i_dark_ua) > (uint64_t)UINT32_MAX) {
		return -EINVAL;
	}
	o->cfg = *cfg;
	o->budget = budget;
	o->budget_user = budget_user;
	o->held = held;
	o->reference = reference;
	o->out = out;
	o->have_request = false;
	o->have_reference = false;
	for (uint16_t i = 0U; i < cfg->n_led; i++) {
		held[i] = (struct led_rgb){0U, 0U, 0U};
		reference[i] = (struct led_rgb){0U, 0U, 0U};
		out[i] = (struct led_rgb){0U, 0U, 0U};
	}
	o->last_budget_ua = budget(budget_user);
	/* ADR-0004 item 5: the first frame after a reset is all dark. */
	led_driver_send(out, cfg->n_led);
	return 0;
}

/* Limits `req` to the budget and sends it. The one place that calls the driver after init. */
static enum led_out_result send_limited(struct led_out_ctx *o, const struct led_rgb *req,
					uint32_t budget_ua)
{
	const struct led_out_config *cfg = &o->cfg;
	uint32_t avail = available_ua(cfg, budget_ua);
	uint32_t s = SCALE_STEPS;
	bool nonzero = false;

	o->last_budget_ua = budget_ua;
	if (!frame_lit(cfg, req)) {
		led_driver_send(req, cfg->n_led); /* a dark frame needs no budget */
		return LED_OUT_SENT;
	}
	if (avail == 0U) {
		for (uint16_t i = 0U; i < cfg->n_led; i++) {
			o->out[i] = (struct led_rgb){0U, 0U, 0U};
		}
		led_driver_send(o->out, cfg->n_led);
		return LED_OUT_NO_BUDGET;
	}
	if (!fits(cfg, req, SCALE_STEPS, avail)) {
		s = largest_fit_scale(cfg, req, avail);
	}
	if (o->have_reference && !fits(cfg, o->reference, SCALE_STEPS, avail)) {
		uint32_t s_ref = largest_fit_scale(cfg, o->reference, avail);

		s = (s_ref < s) ? s_ref : s; /* the smaller scale: the bound still holds */
	}
	if (s == SCALE_STEPS) {
		led_driver_send(req, cfg->n_led); /* fits unchanged */
		return LED_OUT_SENT;
	}
	for (uint16_t i = 0U; i < cfg->n_led; i++) {
		o->out[i].r = (uint8_t)(((uint32_t)req[i].r * s) / SCALE_STEPS);
		o->out[i].g = (uint8_t)(((uint32_t)req[i].g * s) / SCALE_STEPS);
		o->out[i].b = (uint8_t)(((uint32_t)req[i].b * s) / SCALE_STEPS);
		nonzero = nonzero || (o->out[i].r != 0U) || (o->out[i].g != 0U) ||
			  (o->out[i].b != 0U);
	}
	led_driver_send(o->out, cfg->n_led);
	return nonzero ? LED_OUT_LIMITED : LED_OUT_NO_BUDGET;
}

enum led_out_result led_out_submit(struct led_out_ctx *o, const struct led_rgb *frame)
{
	for (uint16_t i = 0U; i < o->cfg.n_led; i++) {
		o->held[i] = frame[i];
	}
	o->have_request = true;
	return send_limited(o, o->held, o->budget(o->budget_user));
}

void led_out_set_reference(struct led_out_ctx *o, const struct led_rgb *full_scale_frame_or_null)
{
	if (full_scale_frame_or_null == NULL) {
		o->have_reference = false;
		return;
	}
	for (uint16_t i = 0U; i < o->cfg.n_led; i++) {
		o->reference[i] = full_scale_frame_or_null[i];
	}
	o->have_reference = true;
}

void led_out_poll(struct led_out_ctx *o)
{
	uint32_t budget_ua = o->budget(o->budget_user);

	if (budget_ua == o->last_budget_ua) {
		return;
	}
	if (o->have_request) {
		(void)send_limited(o, o->held, budget_ua); /* a cap that is not re-sent does nothing */
	} else {
		o->last_budget_ua = budget_ua;
	}
}

bool led_out_settled(const struct led_out_ctx *o)
{
	return o->have_request && (o->budget(o->budget_user) == o->last_budget_ua);
}
