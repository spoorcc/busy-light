/* SPDX-License-Identifier: Apache-2.0 */
/* The choice of the frame, see frame_mux.h. */
#include "frame_mux.h"

#include <errno.h>
#include <stddef.h>

#define IDLE_LEVEL 13U /* 5 % of 255 */

int frame_mux_init(struct frame_mux *m, const struct frame_mux_config *cfg)
{
	if ((cfg->out == NULL) || (cfg->device == NULL) || (cfg->flow == NULL) ||
	    (cfg->health == NULL)) {
		return -EINVAL;
	}
	flow_clear(m, sizeof(*m));
	m->cfg = *cfg;
	m->rank = FRAME_MUX_IDLE;
	flow_safety_init(&m->safety);
	return 0;
}

/* ---- frames of the device (annex section 11) ---- */

static void fill_ring(struct flow_frame *f, struct led_rgb colour)
{
	for (uint32_t i = 0U; i < FLOW_RING_LEDS; i++) {
		f->led[i] = colour;
	}
}

/* The reference is the peak, so the limiter does not make the pulse flat. */
static void pulse_frame(enum frame_mux_rank rank, struct flow_frame *f, uint32_t elapsed_ms)
{
	static const struct {
		struct led_rgb colour;
		uint32_t period_ms;
	} t[] = {
	    {{0xFFU, 0U, 0xFFU}, 2000U}, /* fault */
	    {{0xFFU, 0x60U, 0U}, 1500U}, /* source error */
	    {{0U, 0xFFU, 0xFFU}, 3000U}, /* stale */
	};
	uint32_t i = (uint32_t)rank - (uint32_t)FRAME_MUX_FAULT;

	fill_ring(f,
		  flow_fx_pulse(t[i].colour, (struct flow_pulse){t[i].period_ms, 20U}, elapsed_ms));
	for (uint32_t k = 0U; k < FLOW_RING_LEDS; k++) {
		f->ref[k] = t[i].colour;
	}
	f->has_ref = true;
}

static void idle_frame(struct flow_frame *f)
{
	for (uint32_t i = FLOW_RING_LEDS; i < FLOW_LEDS; i++) {
		f->led[i] = (struct led_rgb){IDLE_LEVEL, IDLE_LEVEL, IDLE_LEVEL};
	}
}

/* ---- the choice ---- */

/* The flow thread does not answer: its last colour must not stay (fail closed). */
static bool flow_is_dead(struct frame_mux *m, uint32_t now_ms)
{
	struct frame_mux_health health = {0U, false};
	uint32_t limit;

	m->cfg.health(m->cfg.user, &health);
	if (!m->started || (health.heartbeat != m->heartbeat)) {
		m->heartbeat = health.heartbeat;
		m->heartbeat_ms = now_ms;
	}
	limit = health.loading ? FRAME_MUX_LOADING_MS : FRAME_MUX_STALL_MS;
	if (m->cfg.flow(m->cfg.user, &m->flow)) {
		m->misses = 0U;
	} else if (m->misses < FRAME_MUX_MISSES) {
		m->misses++;
	} else {
		/* counted enough */
	}
	return (m->misses >= FRAME_MUX_MISSES) || ((now_ms - m->heartbeat_ms) >= limit);
}

static enum frame_mux_rank choose(const struct frame_mux *m, const struct frame_mux_device *device,
				  bool dead)
{
	if (device->update) {
		return FRAME_MUX_UPDATE;
	}
	if (device->off) {
		return FRAME_MUX_OFF;
	}
	if (device->pattern != DP_NONE) {
		return FRAME_MUX_PATTERN;
	}
	if (dead || m->flow.fault) {
		return FRAME_MUX_FAULT;
	}
	if (m->flow.src_error) {
		return FRAME_MUX_ERROR;
	}
	if (m->flow.src_stale) {
		return FRAME_MUX_STALE;
	}
	return m->flow.lit ? FRAME_MUX_FLOW : FRAME_MUX_IDLE;
}

static void compose(const struct frame_mux *m, uint32_t now_ms, struct flow_frame *f)
{
	flow_clear(f, sizeof(*f));
	switch (m->rank) {
	case FRAME_MUX_UPDATE:
		device_pattern_frame(DP_UPDATE, f, 0U);
		break;
	case FRAME_MUX_OFF:
		break;
	case FRAME_MUX_PATTERN:
		device_pattern_frame(m->pattern, f, now_ms - m->rank_ms);
		break;
	case FRAME_MUX_FLOW:
		*f = m->flow.frame;
		break;
	case FRAME_MUX_IDLE:
		idle_frame(f);
		break;
	default: /* fault, error, stale */
		pulse_frame(m->rank, f, now_ms - m->rank_ms);
		break;
	}
}

/* A colour that is on stays on. */
static uint8_t part(uint8_t v, uint8_t percent)
{
	return (uint8_t)((((uint32_t)v * percent) + 99U) / 100U);
}

static struct led_rgb part_of(struct led_rgb c, uint8_t percent)
{
	return (struct led_rgb){part(c.r, percent), part(c.g, percent), part(c.b, percent)};
}

static void set_max(struct flow_frame *f, uint8_t percent)
{
	for (uint32_t i = 0U; (i < FLOW_LEDS) && (percent < 100U); i++) {
		f->led[i] = part_of(f->led[i], percent);
		f->ref[i] = part_of(f->ref[i], percent);
	}
}

/* ---- to the LEDs ---- */

static bool same_leds(const struct led_rgb *a, const struct led_rgb *b)
{
	for (uint32_t i = 0U; i < FLOW_LEDS; i++) {
		if ((a[i].r != b[i].r) || (a[i].g != b[i].g) || (a[i].b != b[i].b)) {
			return false;
		}
	}
	return true;
}

static void send(struct frame_mux *m, uint32_t now_ms)
{
	const struct flow_frame *f = &m->safety.out;
	bool new_ref = !m->started || (f->has_ref != m->sent.has_ref) ||
		       (f->has_ref && !same_leds(f->ref, m->sent.ref));

	if (new_ref) {
		led_out_set_reference(m->cfg.out, f->has_ref ? f->ref : NULL);
	}
	if (new_ref || !same_leds(f->led, m->sent.led) ||
	    ((now_ms - m->sent_ms) >= FRAME_MUX_REFRESH_MS)) {
		(void)led_out_submit(m->cfg.out, f->led);
		m->sent = *f;
		m->sent_ms = now_ms;
	}
}

void frame_mux_step(struct frame_mux *m, uint32_t now_ms)
{
	struct frame_mux_device device = {false, false, DP_NONE, 100U};
	struct flow_frame candidate;
	enum frame_mux_rank rank;

	if (m->started && ((now_ms - m->tick_ms) < FLOW_TICK_MS)) {
		return;
	}
	m->tick_ms = now_ms;
	m->cfg.device(m->cfg.user, &device);
	rank = choose(m, &device, flow_is_dead(m, now_ms));
	if ((rank != m->rank) || ((rank == FRAME_MUX_PATTERN) && (device.pattern != m->pattern))) {
		m->rank = rank;
		m->pattern = device.pattern;
		m->rank_ms = now_ms;
	}
	compose(m, now_ms, &candidate);
	set_max(&candidate, device.max_percent);
	if (flow_safety_filter(&m->safety, now_ms, rank >= FRAME_MUX_FLOW, &candidate) ==
	    FLOW_SAFETY_HELD) {
		m->held++;
	}
	send(m, now_ms);
	m->started = true;
}

bool frame_mux_shows_update(const struct frame_mux *m)
{
	return m->rank == FRAME_MUX_UPDATE; /* the flash stage never holds it */
}

bool frame_mux_flow_alive(const struct frame_mux *m, uint32_t now_ms)
{
	return m->started && ((now_ms - m->heartbeat_ms) < FRAME_MUX_LOADING_MS);
}
