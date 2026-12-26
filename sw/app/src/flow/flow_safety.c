/* SPDX-License-Identifier: Apache-2.0 */
/* The flash limit, see flow_safety.h. */
#include "flow_safety.h"

#include "flow_lin16.h"

#define SIDES (4U + FLOW_LEDS) /* signals of one kind: 4 regions, then the LEDs */
#define SWING_NONE 0U
#define SWING_UP 1U
#define SWING_DOWN 2U

void flow_safety_init(struct flow_safety *s) { flow_clear(s, sizeof(*s)); }

/* ---- signals ---- */

struct region {
	uint8_t first;
	uint8_t count;
};
static const struct region regions[] = {
    {0U, FLOW_RING_LEDS},
    {0U, FLOW_RING_LEDS / 2U},
    {FLOW_RING_LEDS / 2U, FLOW_RING_LEDS / 2U},
    {FLOW_RING_LEDS, FLOW_LEDS - FLOW_RING_LEDS},
};

/* Light by the weights of WCAG 2.2, and the red of a saturated red, else 0. */
struct lights {
	uint16_t light;
	uint16_t red;
};
static struct lights read_led(struct led_rgb c)
{
	uint32_t r = flow_lin16[c.r];
	uint32_t g = flow_lin16[c.g];
	uint32_t b = flow_lin16[c.b];

	bool saturated = ((4U * g) <= r) && ((4U * b) <= r);

	return (struct lights){(uint16_t)(((2126U * r) + (7152U * g) + (722U * b)) / 10000U),
			       saturated ? (uint16_t)r : 0U};
}

static void read_frame(const struct flow_frame *in, uint16_t *v)
{
	for (uint32_t i = 0U; i < FLOW_LEDS; i++) {
		struct lights one = read_led(in->led[i]);

		v[4U + i] = one.light;
		v[SIDES + 4U + i] = one.red;
	}
	for (uint32_t kind = 0U; kind < 2U; kind++) {
		for (uint32_t i = 0U; i < 4U; i++) {
			uint32_t sum = 0U;

			for (uint32_t k = 0U; k < regions[i].count; k++) {
				sum += v[(kind * SIDES) + 4U + regions[i].first + k];
			}
			v[(kind * SIDES) + i] = (uint16_t)(sum / regions[i].count);
		}
	}
}

/* ---- turning points ---- */

/* ITU-R BT.1702-3: a Michelson contrast of 1/17 is a ratio of 9 to 8. */
static bool visible_step(uint16_t a, uint16_t b)
{
	uint32_t low = (a < b) ? a : b;
	uint32_t high = (a < b) ? b : a;

	return ((high - low) >= FLOW_FLASH_FLOOR) && ((8U * high) >= (9U * low));
}

static bool turns(const struct flow_swing *d, uint16_t v)
{
	bool ahead =
	    ((d->dir == SWING_UP) && (v > d->ref)) || ((d->dir == SWING_DOWN) && (v < d->ref));

	return !ahead && visible_step(d->ref, v);
}

static void drop_oldest(struct flow_swing *d)
{
	d->n--;
	for (uint8_t i = 0U; i < d->n; i++) {
		d->at[i] = d->at[i + 1U];
	}
}

static void take(uint32_t now_ms, struct flow_swing *d, uint16_t v)
{
	if (turns(d, v)) {
		if (d->n == FLOW_FLASH_KEEP) {
			drop_oldest(d); /* device indications may pass the limit */
		}
		d->at[d->n] = (uint16_t)now_ms;
		d->n++;
		d->dir = (v > d->ref) ? SWING_UP : SWING_DOWN;
		d->ref = v;
	} else if (((d->dir == SWING_UP) && (v > d->ref)) ||
		   ((d->dir == SWING_DOWN) && (v < d->ref))) {
		d->ref = v;
	} else {
		/* too small to count */
	}
}

/* An age never passes 16 bits: after a gap of one window nothing is left. */
static void forget_old(struct flow_safety *s, uint32_t now_ms)
{
	bool gap = (now_ms - s->last_ms) >= FLOW_FLASH_WINDOW_MS;

	for (uint32_t i = 0U; i < FLOW_FLASH_SIGNALS; i++) {
		struct flow_swing *d = &s->swing[i];

		while ((d->n > 0U) &&
		       (gap || ((uint16_t)((uint16_t)now_ms - d->at[0]) >= FLOW_FLASH_WINDOW_MS))) {
			drop_oldest(d);
		}
	}
	s->last_ms = now_ms;
}

enum flow_safety_result flow_safety_filter(struct flow_safety *s, uint32_t now_ms, bool holdable,
					   const struct flow_frame *in)
{
	uint16_t v[FLOW_FLASH_SIGNALS];

	read_frame(in, v);
	forget_old(s, now_ms);
	for (uint32_t i = 0U; i < FLOW_FLASH_SIGNALS; i++) {
		if (!s->started) {
			s->swing[i].ref = v[i];
		} else if (holdable && (s->swing[i].n >= FLOW_FLASH_CHANGES) &&
			   turns(&s->swing[i], v[i])) {
			return FLOW_SAFETY_HELD; /* the LEDs do not change, so no signal does */
		} else {
			/* this signal permits the frame */
		}
	}
	s->started = true;
	for (uint32_t i = 0U; i < FLOW_FLASH_SIGNALS; i++) {
		take(now_ms, &s->swing[i], v[i]);
	}
	s->out = *in;
	return FLOW_SAFETY_PASS;
}
