/* SPDX-License-Identifier: Apache-2.0 */
/* Effects and compositor, see flow_fx.h. The numbers follow annex section 9 literally. */
#include "flow_fx.h"

#define PERMILLE 1000
#define PERCENT 100U

/* The parameters after zone, priority and expiry (annex section 8); fx.level has no zone. */
#define PAR_3 3U
#define PAR_4 4U
#define PAR_5 5U
#define PAR_LEVEL_COLOUR 2U
#define PAR_LEVEL_BACKGROUND 3U

struct zone {
	uint8_t first;
	uint8_t count;
};
static const struct zone zones[] = {
    {0U, FLOW_RING_LEDS},
    {0U, FLOW_RING_LEDS / 2U},
    {FLOW_RING_LEDS / 2U, FLOW_RING_LEDS / 2U},
    {FLOW_RING_LEDS, FLOW_LEDS - FLOW_RING_LEDS},
};

static struct led_rgb rgb_of(uint32_t v)
{
	return (struct led_rgb){(uint8_t)((v >> 16U) & 0xFFU), (uint8_t)((v >> 8U) & 0xFFU),
				(uint8_t)(v & 0xFFU)};
}

static uint8_t larger(uint8_t a, uint8_t b) { return (a > b) ? a : b; }

static struct led_rgb rgb_max(struct led_rgb a, struct led_rgb b)
{
	return (struct led_rgb){larger(a.r, b.r), larger(a.g, b.g), larger(a.b, b.b)};
}

/* part / whole of a colour, toward zero; part is not above whole */
struct ratio {
	uint32_t part;
	uint32_t whole;
};
static struct led_rgb rgb_scale(struct led_rgb c, struct ratio by)
{
	return (struct led_rgb){(uint8_t)(((uint64_t)c.r * by.part) / by.whole),
				(uint8_t)(((uint64_t)c.g * by.part) / by.whole),
				(uint8_t)(((uint64_t)c.b * by.part) / by.whole)};
}

/* Toward zero; 0 when the divisor is 0, which no parameter in range gives. */
static int64_t divide(int64_t a, uint32_t by) { return (by == 0U) ? 0 : (a / (int64_t)by); }

/* from + (to - from) * part / whole for each channel, the product toward zero */
struct span {
	struct led_rgb from;
	struct led_rgb to;
};
static uint8_t mix8(uint8_t from, uint8_t to, struct ratio by)
{
	return (uint8_t)(from + divide(((int64_t)to - from) * by.part, by.whole));
}
static struct led_rgb rgb_mix(struct span s, struct ratio by)
{
	return (struct led_rgb){mix8(s.from.r, s.to.r, by), mix8(s.from.g, s.to.g, by),
				mix8(s.from.b, s.to.b, by)};
}

struct led_rgb flow_fx_pulse(struct led_rgb colour, struct flow_pulse pulse, uint32_t elapsed_ms)
{
	uint32_t ph = elapsed_ms % pulse.period_ms;
	uint32_t half = pulse.period_ms / 2U;
	uint64_t depth = PERCENT - pulse.min_percent;
	uint32_t bright;

	if (ph < half) {
		bright = PERCENT - (uint32_t)((depth * ph) / half);
	} else {
		bright = pulse.min_percent +
			 (uint32_t)((depth * (ph - half)) / (pulse.period_ms - half));
	}
	return rgb_scale(colour, (struct ratio){bright, PERCENT});
}

/* ---- start and stop ---- */

void flow_fx_init(struct flow_fx *fx) { flow_clear(fx, sizeof(*fx)); }

void flow_fx_stop_all(struct flow_fx *fx) { flow_clear(fx->slot, sizeof(fx->slot)); }

static struct flow_fx_slot *slot_of(struct flow_fx *fx, uint16_t node)
{
	struct flow_fx_slot *empty = NULL;

	for (uint8_t i = 0U; i < (uint8_t)CONFIG_LUMNAL_FLOW_FX_MAX; i++) {
		if (!fx->slot[i].used) {
			empty = (empty == NULL) ? &fx->slot[i] : empty;
		} else if (fx->slot[i].node == node) {
			return &fx->slot[i];
		} else {
			/* the slot of another node */
		}
	}
	return empty;
}

static struct led_rgb colour_at(const uint8_t *record)
{
	return (struct led_rgb){record[1], record[2], record[3]};
}

static void read_stops(const struct flow_activation *act, const struct flow_rt_node *node,
		       struct flow_fx_slot *s)
{
	uint16_t len;
	const uint8_t *p = flow_par_bytes(act->img, node, PAR_3, &len);

	/* 2 to 4 colours: the validator checked it. Two dark ones when the record is absent */
	s->n_stops = (p != NULL) ? p[0] : 2U;
	for (uint8_t i = 0U; (p != NULL) && (i < s->n_stops); i++) {
		s->stops[i] = colour_at(&p[1U + ((uint32_t)i * FLOW_COLOUR_LEN)]);
	}
}

static void read_level(const struct flow_activation *act, const struct flow_rt_node *node,
		       struct flow_fx_slot *s)
{
	uint16_t len;
	const uint8_t *colour = flow_par_bytes(act->img, node, PAR_LEVEL_COLOUR, &len);
	const uint8_t *back = flow_par_bytes(act->img, node, PAR_LEVEL_BACKGROUND, &len);

	if (colour != NULL) {
		s->colour = colour_at(colour);
	}
	s->has_background = (back != NULL) && (back[0] == FLOW_COLOUR_RGB);
	if (s->has_background) {
		s->stops[0] = colour_at(back);
	}
}

/* The parameters of the node: they do not change while the flow runs. */
static void read_params(const struct flow_activation *act, const struct flow_rt_node *node,
			struct flow_fx_slot *s)
{
	if (node->type == (uint8_t)FLOW_N_FX_LEVEL) {
		s->priority = (uint8_t)flow_par_int(act->img, node, 0U);
		s->expiry_ms = (uint32_t)flow_par_int(act->img, node, 1U);
		read_level(act, node, s);
		return;
	}
	s->zone = (uint8_t)flow_par_int(act->img, node, 0U);
	s->priority = (uint8_t)flow_par_int(act->img, node, 1U);
	s->expiry_ms = (uint32_t)flow_par_int(act->img, node, 2U);
	switch ((enum flow_node_type)node->type) {
	case FLOW_N_FX_BLINK:
		s->c = flow_par_int(act->img, node, PAR_5);
		s->a = flow_par_int(act->img, node, PAR_3);
		s->b = flow_par_int(act->img, node, PAR_4);
		break;
	case FLOW_N_FX_FADE:
	case FLOW_N_FX_PULSE:
	case FLOW_N_FX_ROTATE:
		s->a = flow_par_int(act->img, node, PAR_3);
		s->b = flow_par_int(act->img, node, PAR_4);
		break;
	case FLOW_N_FX_GRADIENT:
		read_stops(act, node, s);
		s->a = flow_par_int(act->img, node, PAR_4);
		break;
	default: /* fx.solid */
		break;
	}
}

/* the number of an input, 0 to max */
static int32_t clamped(const struct flow_cell *in, int32_t max)
{
	int32_t low = (in->v < 0) ? 0 : in->v;

	return (low > max) ? max : low;
}

/* The inputs of an activation: value, first LED, "none". */
struct request {
	int32_t value;
	int32_t start;
	bool none;
};
static struct request request_of(const struct flow_activation *act, uint8_t kind)
{
	struct request r = {act->in[0].v, 0, (act->in[0].flags & FLOW_CELL_NONE) != 0U};

	if (kind == (uint8_t)FLOW_N_FX_LEVEL) {
		r.value = clamped(&act->in[0], PERMILLE);
		r.start = ((act->in[1].flags & FLOW_CELL_VALID) != 0U)
			      ? clamped(&act->in[1], (int32_t)FLOW_RING_LEDS - 1)
			      : 0;
	} else if (kind == (uint8_t)FLOW_N_FX_GRADIENT) {
		/* an unwired enable is true */
		r.value = 1;
		r.none = ((act->in[0].flags & FLOW_CELL_VALID) != 0U) && (act->in[0].v == 0);
	} else {
		/* a colour */
	}
	return r;
}

/* Lifetime rule 4: fx.off ends the effects of the same zone and priority. */
static void run_off(struct flow_fx *fx, const struct flow_activation *act,
		    const struct flow_rt_node *node)
{
	uint8_t zone = (uint8_t)flow_par_int(act->img, node, 0U);
	uint8_t priority = (uint8_t)flow_par_int(act->img, node, 1U);

	for (uint8_t i = 0U; i < (uint8_t)CONFIG_LUMNAL_FLOW_FX_MAX; i++) {
		if ((fx->slot[i].zone == zone) && (fx->slot[i].priority == priority)) {
			fx->slot[i].live = false;
		}
	}
}

void flow_fx_run(struct flow_fx *fx, const struct flow_activation *act, uint32_t now_ms)
{
	const struct flow_rt_node *node = &act->img->node[act->node];
	struct flow_fx_slot *s;
	struct request r;
	bool level = node->type == (uint8_t)FLOW_N_FX_LEVEL;

	if (node->type == (uint8_t)FLOW_N_FX_OFF) {
		run_off(fx, act, node);
		return;
	}
	s = slot_of(fx, act->node);
	r = request_of(act, node->type);
	if ((s == NULL) || (s->used && (s->none == r.none) && (s->value == r.value) &&
			    (!level || (s->a == r.start)))) {
		return; /* rule 2: an equal value does not restart */
	}
	if (!s->used) {
		s->used = true;
		s->node = act->node;
		s->kind = node->type;
		read_params(act, node, s);
	}
	if (now_ms != fx->seq_ms) {
		fx->seq++;
		fx->seq_ms = now_ms;
	}
	s->seq = fx->seq;
	s->start_ms = now_ms;
	s->live = !r.none;
	s->none = r.none;
	s->value = r.value;
	if (level) {
		s->a = r.start;
	} else {
		s->colour = rgb_of((uint32_t)r.value);
	}
	if (node->type == (uint8_t)FLOW_N_FX_FADE) {
		flow_copy(s->from, zones[s->zone].count * sizeof(s->from[0]),
			  &fx->last[zones[s->zone].first]);
	}
}

/* ---- arithmetic of one LED ---- */

/* k is the index in the zone, n the size of the zone, e the time since the start */
struct place {
	uint32_t k;
	uint32_t n;
	uint32_t e;
};

static struct led_rgb fade_at(const struct flow_fx_slot *s, struct place at)
{
	uint32_t duration = (uint32_t)s->a;
	uint32_t done = (at.e < duration) ? at.e : duration;
	uint32_t f = (uint32_t)divide((int64_t)done * PERMILLE, duration);

	if (s->b != 0) { /* ease */
		f = (uint32_t)(((uint64_t)f * f * (3000U - (2U * f))) / 1000000U);
	}
	return rgb_mix((struct span){s->from[at.k], s->colour}, (struct ratio){f, PERMILLE});
}

/* Stop i of a fixed gradient is at i / (n - 1), of a turning one at i / n and back to stop 0. */
static struct led_rgb gradient_at(const struct flow_fx_slot *s, struct place at)
{
	uint32_t turn = (uint32_t)s->a;
	uint32_t n = s->n_stops;
	uint32_t parts = (turn == 0U) ? (n - 1U) : n;
	uint32_t p;
	uint32_t i;
	uint32_t low;
	uint32_t high;

	if (turn == 0U) {
		p = (at.k * PERMILLE) / (at.n - 1U);
	} else {
		uint32_t shift = (uint32_t)(((uint64_t)(at.e % turn) * (uint64_t)PERMILLE) / turn);

		p = (((at.k * PERMILLE) / at.n) + shift) % PERMILLE;
	}
	i = parts - 1U;
	while (p < ((i * PERMILLE) / parts)) {
		i--;
	}
	low = (i * PERMILLE) / parts;
	high = ((i + 1U) * PERMILLE) / parts;
	return rgb_mix((struct span){s->stops[i], s->stops[((i + 1U) < n) ? (i + 1U) : 0U]},
		       (struct ratio){p - low, high - low});
}

static bool rotate_at(const struct flow_fx_slot *s, struct place at, struct led_rgb *out)
{
	uint32_t tail = (uint32_t)s->b;
	uint32_t head = (uint32_t)((((uint64_t)at.e * at.n) / (uint32_t)s->a) % at.n);
	uint32_t behind = ((head + at.n) - at.k) % at.n;

	if (behind >= tail) {
		return false;
	}
	*out = rgb_scale(s->colour, (struct ratio){tail - behind, tail});
	return true;
}

static bool level_at(const struct flow_fx_slot *s, struct place at, struct led_rgb *out)
{
	uint32_t total = (uint32_t)s->value * FLOW_RING_LEDS;
	uint32_t lit = total / PERMILLE;
	uint32_t rest = total % PERMILLE;
	uint32_t pos = ((at.k + FLOW_RING_LEDS) - (uint32_t)s->a) % FLOW_RING_LEDS;

	if (pos < lit) {
		*out = s->colour;
	} else if ((pos == lit) && (rest > 0U)) {
		*out = rgb_scale(s->colour, (struct ratio){rest, PERMILLE});
	} else {
		*out = s->stops[0];
		return s->has_background;
	}
	return true;
}

/* Returns false when the effect is transparent at this LED. */
static bool shows(const struct flow_fx_slot *s, struct place at, struct led_rgb *out)
{
	switch ((enum flow_node_type)s->kind) {
	case FLOW_N_FX_FADE:
		*out = fade_at(s, at);
		return true;
	case FLOW_N_FX_BLINK:
		*out = s->colour;
		return (at.e % ((uint32_t)s->a + (uint32_t)s->b)) < (uint32_t)s->a;
	case FLOW_N_FX_PULSE:
		*out = flow_fx_pulse(s->colour, (struct flow_pulse){(uint32_t)s->a, (uint32_t)s->b},
				     at.e);
		return true;
	case FLOW_N_FX_GRADIENT:
		*out = gradient_at(s, at);
		return true;
	case FLOW_N_FX_ROTATE:
		return rotate_at(s, at, out);
	case FLOW_N_FX_LEVEL:
		return level_at(s, at, out);
	default: /* fx.solid */
		*out = s->colour;
		return true;
	}
}

/* The brightest this LED gets, whatever the phase: the current limiter keeps one scale. */
static struct led_rgb peak(const struct flow_fx_slot *s, uint32_t k)
{
	struct led_rgb max = s->colour;

	if (s->kind == (uint8_t)FLOW_N_FX_FADE) {
		max = rgb_max(max, s->from[k]);
	} else if (s->kind == (uint8_t)FLOW_N_FX_GRADIENT) {
		max = s->stops[0];
		for (uint8_t i = 1U; i < s->n_stops; i++) {
			max = rgb_max(max, s->stops[i]);
		}
	} else if ((s->kind == (uint8_t)FLOW_N_FX_LEVEL) && s->has_background) {
		max = rgb_max(max, s->stops[0]);
	} else {
		/* the colour */
	}
	return max;
}

/* ---- composition ---- */

static bool ended(const struct flow_fx_slot *s, uint32_t e)
{
	uint64_t cycle = (uint64_t)(uint32_t)s->a + (uint32_t)s->b;

	return ((s->expiry_ms > 0U) && (e >= s->expiry_ms)) ||
	       ((s->kind == (uint8_t)FLOW_N_FX_BLINK) && (s->c > 0) &&
		(e >= (cycle * (uint32_t)s->c)));
}

/* Rule 5: priority, then the later start, then the later node. */
static bool above(const struct flow_fx_slot *s, const struct flow_fx_slot *other)
{
	if (other == NULL) {
		return true;
	}
	if (s->priority != other->priority) {
		return s->priority > other->priority;
	}
	return (s->seq != other->seq) ? (s->seq > other->seq) : (s->node > other->node);
}

bool flow_fx_render(struct flow_fx *fx, uint32_t now_ms, struct flow_frame *out)
{
	const struct flow_fx_slot *top[FLOW_LEDS] = {NULL};
	bool lit = false;

	flow_clear(out, sizeof(*out));
	for (uint8_t i = 0U; i < (uint8_t)CONFIG_LUMNAL_FLOW_FX_MAX; i++) {
		struct flow_fx_slot *s = &fx->slot[i];
		struct place at = {0U, zones[s->zone].count, now_ms - s->start_ms};

		s->live = s->live && !ended(s, at.e);
		/* the dark phase of a blink is part of what the flow shows, and not idle */
		lit = lit || (s->live && (s->kind == (uint8_t)FLOW_N_FX_BLINK));
		for (; s->live && (at.k < at.n); at.k++) {
			uint32_t led = zones[s->zone].first + at.k;
			struct led_rgb shown;

			out->has_ref = true;
			out->ref[led] = rgb_max(out->ref[led], peak(s, at.k));
			if (shows(s, at, &shown) && above(s, top[led])) {
				top[led] = s;
				out->led[led] = shown;
				lit = true;
			}
		}
	}
	flow_copy(fx->last, sizeof(fx->last), out->led);
	return lit;
}
