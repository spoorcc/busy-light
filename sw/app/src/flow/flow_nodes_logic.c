/* SPDX-License-Identifier: Apache-2.0 */
/* Evaluation of one node, see flow_nodes_logic.h. Annex sections 3, 6 and 8. */
#include "flow_nodes_logic.h"

#include <string.h>

enum { OP_EQ, OP_NE, OP_LT, OP_LE, OP_GT };
enum { OP_ADD, OP_SUB, OP_MUL, OP_MIN };
enum { ON_RISE, ON_FALL };

/* ---- parameters, states and cells ---- */

int32_t flow_par_int(const struct flow_image *img, const struct flow_rt_node *node, uint8_t param)
{
	uint8_t b[4];
	uint32_t w = img->arena[node->par + param];

	for (uint8_t i = 0U; i < 4U; i++) {
		b[i] = (uint8_t)((w >> (8U * i)) & 0xFFU);
	}
	return flow_get_le32(b);
}

const uint8_t *flow_par_bytes(const struct flow_image *img, const struct flow_rt_node *node,
			      uint8_t param, uint16_t *len)
{
	uint32_t at = img->arena[node->par + param];
	const uint8_t *p = &((const uint8_t *)img->arena)[at];

	if (at == 0U) {
		return NULL;
	}
	*len = flow_get_le16(p);
	return &p[2];
}

const char *flow_image_state_text(const struct flow_image *img, uint8_t flow, int32_t id)
{
	return (id < (int32_t)FLOW_STATE_USER)
		   ? flow_state_builtin((uint8_t)id)
		   : img->state_name[flow][id - (int32_t)FLOW_STATE_USER];
}

int32_t flow_image_state_id(const struct flow_image *img, uint8_t flow, const char *name)
{
	int32_t n = (int32_t)FLOW_STATE_USER + (int32_t)img->n_states[flow];

	for (int32_t id = 0; id < n; id++) {
		if (strcmp(flow_image_state_text(img, flow, id), name) == 0) {
			return id;
		}
	}
	return (int32_t)FLOW_STATE_UNKNOWN;
}

void flow_cell_emit(struct flow_cell *cell, struct flow_emit out)
{
	cell->v = out.v;
	cell->flags = (uint8_t)(FLOW_CELL_VALID | FLOW_CELL_FRESH | out.none);
	cell->produced_ms = out.produced_ms;
}

static bool later(uint32_t a, uint32_t b) { return (a != b) && ((uint32_t)(a - b) < 0x80000000U); }

const struct flow_cell *flow_node_in(const struct flow_image *img, const struct flow_rt_node *node,
				     uint8_t port)
{
	static const struct flow_cell unwired;
	uint16_t at = node->in_cell[port];

	return (at == FLOW_NO_CELL) ? &unwired : &img->cell[at];
}

/* ---- nodes without a state ---- */

static int32_t saturate(int64_t v)
{
	if (v > INT32_MAX) {
		return INT32_MAX;
	}
	return (v < INT32_MIN) ? INT32_MIN : (int32_t)v;
}

static int32_t do_math(const struct flow_cell *a, int32_t op, const struct flow_cell *b)
{
	switch (op) {
	case OP_ADD:
		return saturate((int64_t)a->v + b->v);
	case OP_SUB:
		return saturate((int64_t)a->v - b->v);
	case OP_MUL:
		return saturate((int64_t)a->v * b->v);
	case OP_MIN:
		return (a->v < b->v) ? a->v : b->v;
	default:
		return (a->v > b->v) ? a->v : b->v;
	}
}

static int32_t do_scale(const struct flow_image *img, const struct flow_rt_node *node, int32_t x)
{
	int32_t in_min = flow_par_int(img, node, 0U);
	int32_t in_max = flow_par_int(img, node, 1U);
	int32_t out_min = flow_par_int(img, node, 2U);
	int32_t out_max = flow_par_int(img, node, 3U);
	int32_t lo = (in_min < in_max) ? in_min : in_max;
	int32_t hi = (in_min < in_max) ? in_max : in_min;
	int64_t clamped = (x < lo) ? lo : ((x > hi) ? hi : x);

	return (int32_t)(out_min + (((clamped - in_min) * ((int64_t)out_max - out_min)) /
				    ((int64_t)in_max - in_min)));
}

static bool is_text(uint8_t type)
{
	return (type == (uint8_t)FLOW_T_TEXT) || (type == (uint8_t)FLOW_T_STATE);
}

/* The characters of a text, or the name of a state (annex section 3). */
static const char *text_of(const struct flow_image *img, uint8_t flow, const struct flow_cell *cell)
{
	return (cell->type == (uint8_t)FLOW_T_STATE) ? flow_image_state_text(img, flow, cell->v)
						     : img->text[cell->text];
}

/* A tagged constant equals an input of its type (the validator checked the types). */
static bool const_is(const struct flow_image *img, uint8_t flow, const struct flow_cell *cell,
		     const uint8_t *p)
{
	if (is_text(cell->type)) {
		return flow_name_is(text_of(img, flow, cell), (const char *)&p[2], p[1]);
	}
	return cell->v == ((p[0] == FLOW_TAG_BOOL) ? (int32_t)p[1] : flow_get_le32(&p[1]));
}

static bool do_cmp(const struct flow_image *img, const struct flow_rt_node *node)
{
	int32_t op = flow_par_int(img, node, 0U);
	uint16_t len = 0U;
	const uint8_t *value = flow_par_bytes(img, node, 1U, &len);
	const struct flow_cell *a = flow_node_in(img, node, 0U);
	const struct flow_cell *b = flow_node_in(img, node, 1U);
	bool equal;
	int32_t right = 0;

	if (value != NULL) {
		equal = const_is(img, node->flow, a, value);
		right =
		    (value[0] == FLOW_TAG_NUMBER) ? flow_get_le32(&value[1]) : (int32_t)value[1];
	} else if (is_text(a->type)) {
		equal = strcmp(text_of(img, node->flow, a), text_of(img, node->flow, b)) == 0;
	} else {
		equal = a->v == b->v;
		right = b->v;
	}
	switch (op) {
	case OP_EQ:
		return equal;
	case OP_NE:
		return !equal;
	case OP_LT:
		return a->v < right;
	case OP_LE:
		return a->v <= right;
	case OP_GT:
		return a->v > right;
	default:
		return a->v >= right;
	}
}

static int32_t do_map_state(const struct flow_image *img, const struct flow_rt_node *node)
{
	uint16_t len = 0U;
	const uint8_t *rows = flow_par_bytes(img, node, 0U, &len);
	const struct flow_cell *in = flow_node_in(img, node, 0U);
	uint16_t at = 1U;

	for (uint8_t i = 0U; i < rows[0]; i++) {
		uint16_t key = flow_const_len(&rows[at], (uint16_t)(len - at));

		if (const_is(img, node->flow, in, &rows[at])) {
			return rows[at + key];
		}
		at = (uint16_t)(at + key + 1U);
	}
	return (int32_t)FLOW_STATE_UNKNOWN;
}

/* The colour of a state in *v; returns the flag FLOW_CELL_NONE when there is no colour. */
static uint8_t do_map_colour(const struct flow_image *img, const struct flow_rt_node *node,
			     int32_t *v)
{
	uint16_t len = 0U;
	const uint8_t *rows = flow_par_bytes(img, node, 0U, &len);
	int32_t state = flow_node_in(img, node, 0U)->v;

	*v = 0;
	for (uint8_t i = 0U; i < rows[0]; i++) {
		const uint8_t *row = &rows[1U + (i * (1U + FLOW_COLOUR_LEN))];

		if (((int32_t)row[0] == state) && (row[1] == FLOW_COLOUR_RGB)) {
			*v = (int32_t)(((uint32_t)row[2] << 16) | ((uint32_t)row[3] << 8) | row[4]);
			return 0U;
		}
	}
	return FLOW_CELL_NONE;
}

/* ---- nodes with a state ---- */

static enum flow_eval emit(struct flow_image *img, int32_t v, const struct flow_rt_node *node,
			   uint32_t produced_ms)
{
	flow_cell_emit(&img->cell[node->out_cell], (struct flow_emit){v, produced_ms, 0U});
	return FLOW_EV_EMITTED;
}

static enum flow_eval in_edge(struct flow_image *img, struct flow_rt_node *node,
			      const struct flow_cell *in)
{
	int32_t on = flow_par_int(img, node, 0U);
	bool now = in->v != 0;
	bool before = node->held_v != 0;

	node->held_v = now ? 1 : 0;
	if ((now == before) || (now && (on == (int32_t)ON_FALL)) ||
	    (!now && (on == (int32_t)ON_RISE))) {
		return FLOW_EV_HELD;
	}
	return emit(img, 1, node, in->produced_ms);
}

static enum flow_eval in_hyst(struct flow_image *img, const struct flow_rt_node *node,
			      const struct flow_cell *in)
{
	int32_t out = img->cell[node->out_cell].v; /* 0 before the first input */

	if (in->v >= flow_par_int(img, node, 0U)) {
		out = 1;
	} else if (in->v <= flow_par_int(img, node, 1U)) {
		out = 0;
	} else {
		/* between the limits: no change */
	}
	return emit(img, out, node, in->produced_ms);
}

static enum flow_eval in_latch(struct flow_image *img, const struct flow_rt_node *node)
{
	const struct flow_cell *set = flow_node_in(img, node, 0U);
	const struct flow_cell *reset = flow_node_in(img, node, 1U);
	bool set_now = (set->flags & FLOW_CELL_FRESH) != 0U;
	bool reset_now = (reset->flags & FLOW_CELL_FRESH) != 0U;
	uint32_t produced_ms = set_now ? set->produced_ms : reset->produced_ms;

	if (reset_now && later(reset->produced_ms, produced_ms)) {
		produced_ms = reset->produced_ms;
	}
	return emit(img, reset_now ? 0 : 1, node, produced_ms);
}

static enum flow_eval in_delay(const struct flow_image *img, struct flow_rt_node *node,
			       const struct flow_cell *in, uint32_t now_ms)
{
	node->held_v = in->v;
	node->held_flags = in->flags & FLOW_CELL_NONE;
	node->due_ms = now_ms + (uint32_t)flow_par_int(img, node, 0U);
	node->armed = true;
	return FLOW_EV_HELD;
}

static enum flow_eval in_debounce(const struct flow_image *img, struct flow_rt_node *node,
				  const struct flow_cell *in, uint32_t now_ms)
{
	uint8_t flags = (uint8_t)(FLOW_CELL_VALID | (in->flags & FLOW_CELL_NONE));

	/* held_flags is 0 until the first value, so the first value is a change */
	if ((in->type != (uint8_t)FLOW_T_EVENT) && (node->held_flags == flags) &&
	    (node->held_v == in->v)) {
		return FLOW_EV_HELD;
	}
	node->held_v = in->v;
	node->held_flags = flags;
	node->due_ms = now_ms + (uint32_t)flow_par_int(img, node, 0U);
	node->armed = true;
	return FLOW_EV_HELD;
}

static enum flow_eval in_stale(struct flow_image *img, struct flow_rt_node *node, uint32_t now_ms)
{
	node->due_ms = now_ms + (uint32_t)flow_par_int(img, node, 0U);
	node->armed = true;
	return emit(img, 0, node, now_ms);
}

static enum flow_eval pass_on(struct flow_image *img, const struct flow_rt_node *node,
			      const struct flow_cell *from, uint32_t produced_ms)
{
	flow_cell_emit(&img->cell[node->out_cell],
		       (struct flow_emit){from->v, produced_ms, from->flags & FLOW_CELL_NONE});
	return FLOW_EV_EMITTED;
}

static enum flow_eval in_latest(struct flow_image *img, const struct flow_rt_node *node)
{
	const struct flow_cell *a = flow_node_in(img, node, 0U);
	const struct flow_cell *b = flow_node_in(img, node, 1U);
	bool a_valid = (a->flags & FLOW_CELL_VALID) != 0U;
	bool b_valid = (b->flags & FLOW_CELL_VALID) != 0U;
	const struct flow_cell *from =
	    (!a_valid || (b_valid && later(b->produced_ms, a->produced_ms))) ? b : a;

	return pass_on(img, node, from, from->produced_ms);
}

/* ---- dispatch ---- */

static enum flow_eval compute(struct flow_image *img, struct flow_rt_node *node, uint32_t now_ms)
{
	const struct flow_cell *a = flow_node_in(img, node, 0U);
	const struct flow_cell *b = flow_node_in(img, node, 1U);
	uint32_t produced_ms = a->produced_ms;
	int32_t v = 0;

	if (((b->flags & FLOW_CELL_VALID) != 0U) && later(b->produced_ms, produced_ms)) {
		produced_ms = b->produced_ms;
	}
	switch ((enum flow_node_type)node->type) {
	case FLOW_N_CMP:
		v = do_cmp(img, node) ? 1 : 0;
		break;
	case FLOW_N_IN_RANGE:
		v = ((a->v >= flow_par_int(img, node, 0U)) && (a->v <= flow_par_int(img, node, 1U)))
			? 1
			: 0;
		break;
	case FLOW_N_AND:
		v = ((a->v != 0) && (b->v != 0)) ? 1 : 0;
		break;
	case FLOW_N_OR:
		v = ((a->v != 0) || (b->v != 0)) ? 1 : 0;
		break;
	case FLOW_N_NOT:
		v = (a->v == 0) ? 1 : 0;
		break;
	case FLOW_N_EDGE:
		return in_edge(img, node, a);
	case FLOW_N_MAP_STATE:
		v = do_map_state(img, node);
		break;
	case FLOW_N_MAP_COLOUR: {
		uint8_t none = do_map_colour(img, node, &v);

		flow_cell_emit(&img->cell[node->out_cell],
			       (struct flow_emit){v, produced_ms, none});
		return FLOW_EV_EMITTED;
	}
	case FLOW_N_SCALE:
		v = do_scale(img, node, a->v);
		break;
	case FLOW_N_MATH:
		v = do_math(a, flow_par_int(img, node, 0U), b);
		break;
	case FLOW_N_HYST:
		return in_hyst(img, node, a);
	case FLOW_N_LATCH:
		return in_latch(img, node);
	case FLOW_N_DELAY:
		return in_delay(img, node, a, now_ms);
	case FLOW_N_DEBOUNCE:
		return in_debounce(img, node, a, now_ms);
	case FLOW_N_STALE:
		return in_stale(img, node, now_ms);
	case FLOW_N_LATEST:
		return in_latest(img, node);
	case FLOW_N_SELECT: {
		const struct flow_cell *from = (a->v != 0) ? b : flow_node_in(img, node, 2U);

		/* the condition and the chosen input took part */
		return pass_on(img, node, from,
			       later(from->produced_ms, a->produced_ms) ? from->produced_ms
									: a->produced_ms);
	}
	default:
		return FLOW_EV_EFFECT;
	}
	return emit(img, v, node, produced_ms);
}

enum flow_eval flow_node_input(struct flow_image *img, uint32_t now_ms, struct flow_rt_node *node,
			       bool initial)
{
	bool fresh = false;
	bool any_valid = false;
	bool all_valid = true;
	bool event = false;

	if (node->type <= (uint8_t)FLOW_N_SRC_MANUAL) {
		return FLOW_EV_NONE;
	}
	for (uint8_t i = 0U; i < node->n_in; i++) {
		const struct flow_cell *in = flow_node_in(img, node, i);

		if (node->in_cell[i] != FLOW_NO_CELL) {
			bool valid = (in->flags & FLOW_CELL_VALID) != 0U;

			fresh = fresh || ((in->flags & FLOW_CELL_FRESH) != 0U);
			event = event || (in->type == (uint8_t)FLOW_T_EVENT);
			any_valid = any_valid || valid;
			all_valid = all_valid && valid;
		}
	}
	if (event) {
		return fresh ? compute(img, node, now_ms) : FLOW_EV_NONE;
	}
	if (!fresh && !initial) {
		return FLOW_EV_NONE;
	}
	if ((node->type == (uint8_t)FLOW_N_LATEST) ? !any_valid : !all_valid) {
		return FLOW_EV_NONE;
	}
	return compute(img, node, now_ms);
}

/* ---- time ---- */

void flow_node_start(struct flow_image *img, uint32_t now_ms, struct flow_rt_node *node)
{
	struct flow_cell *out = &img->cell[node->out_cell];

	switch ((enum flow_node_type)node->type) {
	case FLOW_N_SRC_PUSH:
	case FLOW_N_SRC_JENKINS:
		flow_cell_emit(out, (struct flow_emit){(int32_t)FLOW_STATE_UNKNOWN, now_ms, 0U});
		break;
	case FLOW_N_SRC_POLL:
		flow_cell_emit(&out[4],
			       (struct flow_emit){(int32_t)FLOW_STATE_UNKNOWN, now_ms, 0U});
		break;
	case FLOW_N_LATCH:
		flow_cell_emit(out, (struct flow_emit){0, now_ms, 0U});
		break;
	case FLOW_N_STALE:
		flow_cell_emit(out, (struct flow_emit){0, now_ms, 0U});
		node->due_ms = now_ms + (uint32_t)flow_par_int(img, node, 0U);
		node->armed = true;
		break;
	case FLOW_N_SRC_TIMER:
		node->due_ms = now_ms + (uint32_t)flow_par_int(img, node, 0U);
		node->armed = true;
		break;
	default:
		/* no value and no time before the first input */
		break;
	}
}

bool flow_node_due(const struct flow_rt_node *node, uint32_t now_ms)
{
	return node->armed && ((uint32_t)(now_ms - node->due_ms) < 0x80000000U);
}

enum flow_eval flow_node_fire(struct flow_image *img, uint32_t now_ms, struct flow_rt_node *node)
{
	struct flow_cell *out = &img->cell[node->out_cell];

	node->armed = false;
	if (node->type == (uint8_t)FLOW_N_SRC_TIMER) {
		uint32_t interval = (uint32_t)flow_par_int(img, node, 0U);

		/* a late timer fires once; the next time is the first one after now */
		node->due_ms += (((now_ms - node->due_ms) / interval) + 1U) * interval;
		node->armed = flow_par_int(img, node, 1U) == 0;
		return emit(img, 1, node, now_ms);
	}
	if (node->type == (uint8_t)FLOW_N_STALE) {
		return emit(img, 1, node, now_ms);
	}
	if ((node->type == (uint8_t)FLOW_N_DEBOUNCE) && (out->type != (uint8_t)FLOW_T_EVENT) &&
	    ((out->flags & (FLOW_CELL_VALID | FLOW_CELL_NONE)) == node->held_flags) &&
	    (out->v == node->held_v)) {
		return FLOW_EV_HELD; /* back at the last value that it emitted */
	}
	flow_cell_emit(out,
		       (struct flow_emit){node->held_v, now_ms, node->held_flags & FLOW_CELL_NONE});
	return FLOW_EV_EMITTED;
}
