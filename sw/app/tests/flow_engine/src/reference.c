/* SPDX-License-Identifier: Apache-2.0 */
#include "reference.h"

#include <string.h>

#include <zephyr/sys/util.h>

static const char *const builtin[] = {"unknown",  "building", "success",
				      "unstable", "failure",  "aborted"};

unsigned long ref_used[FLOW_N_END];

static struct ref_value *wired(struct ref_flow *r, uint16_t node, uint8_t port)
{
	for (uint16_t w = 0; w < r->doc->n_wires; w++) {
		const struct flow_wire *wire = &r->doc->wires[w];

		if (wire->to_node == node && wire->to_port == port) {
			uint8_t skip = flow_desc(r->doc->nodes[wire->from_node].type)->n_in;

			return &r->out[wire->from_node][wire->from_port - skip];
		}
	}
	return NULL;
}

static bool passed(uint32_t due, uint32_t now) { return (int32_t)(now - due) >= 0; }
static uint32_t max_ms(uint32_t a, uint32_t b) { return passed(a, b) ? b : a; }

static void set(struct ref_flow *r, uint16_t node, uint8_t port, struct ref_value v)
{
	v.type = r->out[node][port].type;
	v.valid = true;
	v.fresh = true;
	r->out[node][port] = v;
	ref_used[r->doc->nodes[node].type]++;
}

void ref_number(struct ref_flow *r, uint16_t node, uint8_t port, int64_t num, uint32_t ms)
{
	set(r, node, port, (struct ref_value){.num = num, .ms = ms});
}

/* A text into a state port: a name that the flow does not know is "unknown". */
void ref_text(struct ref_flow *r, uint16_t node, uint8_t port, const char *text, uint32_t ms)
{
	struct ref_value v = {.ms = ms};
	bool known = r->out[node][port].type == FLOW_T_TEXT;

	for (size_t i = 0; i < 6 && !known; i++) {
		known = strcmp(builtin[i], text) == 0;
	}
	for (size_t i = 0; i < r->doc->n_states && !known; i++) {
		known = strcmp(r->doc->state_name[i], text) == 0;
	}
	strcpy(v.text, known ? text : "unknown");
	set(r, node, port, v);
}

static const char *name_of(const struct ref_flow *r, uint8_t state)
{
	return state < 6 ? builtin[state] : r->doc->state_name[state - 6];
}

/* Compares a value with a tagged constant. */
static bool is_const(const struct ref_value *v, const uint8_t *p)
{
	switch (p[0]) {
	case FLOW_TAG_NUMBER:
		return v->num == flow_get_le32(&p[1]);
	case FLOW_TAG_BOOL:
		return v->num == p[1];
	default:
		return strlen(v->text) == p[1] && memcmp(v->text, &p[2], p[1]) == 0;
	}
}

static int64_t clip(int64_t v, int64_t lo, int64_t hi) { return v < lo ? lo : (v > hi ? hi : v); }

static void effect(struct ref_flow *r, uint16_t node, const struct ref_value *const *in)
{
	uint16_t to = 0;

	for (uint16_t i = 0; i < r->n_effects; i++) {
		if (r->effect[i].node != node) {
			r->effect[to++] = r->effect[i];
		}
	}
	r->effect[to] = (struct ref_effect){.node = node};
	for (int i = 0; i < 2; i++) {
		if (in[i] != NULL) {
			r->effect[to].in[i] = *in[i];
		}
	}
	r->n_effects = to + 1;
	ref_used[r->doc->nodes[node].type]++;
}

static void step(struct ref_flow *r, uint16_t node, const struct ref_value *const *in, uint32_t now)
{
	const struct flow_node *n = &r->doc->nodes[node];
	const struct flow_node_desc *desc = flow_desc(n->type);
	struct ref_value v = {0};
	struct flow_rec rec = {0};
	int64_t p[4] = {0};

	for (uint8_t i = 0; i < desc->n_params && i < 4; i++) {
		if (desc->params[i].kind <= FLOW_K_ENUM) {
			p[i] = flow_param_int(r->doc, n, i);
		}
	}
	for (uint8_t i = 0; i < FLOW_IN_MAX; i++) {
		if (in[i] != NULL) {
			v.ms = i == 0 ? in[i]->ms : max_ms(v.ms, in[i]->ms);
		}
	}
	switch (n->type) {
	case FLOW_N_CMP: {
		int64_t left = in[0]->num;
		int64_t right = 0;
		bool same;

		if (flow_rec_find(r->doc, n, 1, &rec)) {
			same = is_const(in[0], rec.value);
			right = rec.value[0] == FLOW_TAG_NUMBER ? flow_get_le32(&rec.value[1])
								: rec.value[1];
		} else {
			same = in[0]->num == in[1]->num && strcmp(in[0]->text, in[1]->text) == 0;
			right = in[1]->num;
		}
		v.num = (p[0] == 0 && same) || (p[0] == 1 && !same) ||
			(p[0] == 2 && left < right) || (p[0] == 3 && left <= right) ||
			(p[0] == 4 && left > right) || (p[0] == 5 && left >= right);
		break;
	}
	case FLOW_N_IN_RANGE:
		v.num = p[0] <= in[0]->num && in[0]->num <= p[1];
		break;
	case FLOW_N_AND:
		v.num = in[0]->num && in[1]->num;
		break;
	case FLOW_N_OR:
		v.num = in[0]->num || in[1]->num;
		break;
	case FLOW_N_NOT:
		v.num = !in[0]->num;
		break;
	case FLOW_N_EDGE: {
		bool is = in[0]->num != 0;
		bool was = r->own[node].last;

		r->own[node].last = is;
		if (is == was || p[0] == (is ? 1 : 0)) {
			return;
		}
		v.num = 1;
		break;
	}
	case FLOW_N_MAP_STATE: {
		uint16_t at = 1;

		(void)flow_rec_find(r->doc, n, 0, &rec);
		strcpy(v.text, "unknown");
		for (uint8_t i = 0; i < rec.value[0]; i++) {
			uint16_t len = flow_const_len(&rec.value[at], rec.len - at);

			if (is_const(in[0], &rec.value[at])) {
				strcpy(v.text, name_of(r, rec.value[at + len]));
			}
			at += len + 1;
		}
		break;
	}
	case FLOW_N_MAP_COLOUR:
		(void)flow_rec_find(r->doc, n, 0, &rec);
		v.none = true;
		for (uint8_t i = 0; i < rec.value[0]; i++) {
			const uint8_t *row = &rec.value[1 + 5 * i];

			if (strcmp(name_of(r, row[0]), in[0]->text) == 0 && row[1] == 1) {
				v.none = false;
				v.num = row[2] * 65536 + row[3] * 256 + row[4];
			}
		}
		break;
	case FLOW_N_SCALE: {
		int64_t x = clip(in[0]->num, MIN(p[0], p[1]), MAX(p[0], p[1]));

		v.num = p[2] + (x - p[0]) * (p[3] - p[2]) / (p[1] - p[0]);
		break;
	}
	case FLOW_N_MATH: {
		int64_t a = in[0]->num;
		int64_t b = in[1]->num;
		const int64_t all[] = {a + b, a - b, a * b, MIN(a, b), MAX(a, b)};

		v.num = clip(all[p[0]], INT32_MIN, INT32_MAX);
		break;
	}
	case FLOW_N_HYST:
		v.num = in[0]->num >= p[0] || (in[0]->num > p[1] && r->out[node][0].num);
		break;
	case FLOW_N_LATCH:
		v.num = !in[1]->fresh;
		v.ms = !in[0]->fresh   ? in[1]->ms
		       : !in[1]->fresh ? in[0]->ms
				       : max_ms(in[0]->ms, in[1]->ms);
		break;
	case FLOW_N_DEBOUNCE: {
		const struct ref_value *h = &r->own[node].held;

		if (in[0]->type != FLOW_T_EVENT && h->valid && h->num == in[0]->num &&
		    h->none == in[0]->none && strcmp(h->text, in[0]->text) == 0) {
			return;
		}
	}
		__fallthrough;
	case FLOW_N_DELAY:
		r->own[node].held = *in[0];
		r->own[node].due = now + (uint32_t)p[0];
		r->own[node].waits = true;
		return;
	case FLOW_N_STALE:
		r->own[node].due = now + (uint32_t)p[0];
		r->own[node].waits = true;
		v.ms = now;
		break;
	case FLOW_N_LATEST:
		v = !in[0]->valid ||
			    (in[1]->valid && in[0]->ms != in[1]->ms && passed(in[0]->ms, in[1]->ms))
			? *in[1]
			: *in[0];
		break;
	case FLOW_N_SELECT: {
		uint32_t ms = in[0]->ms;

		v = in[0]->num ? *in[1] : *in[2];
		v.ms = max_ms(ms, v.ms);
		break;
	}
	default:
		effect(r, node, in);
		return;
	}
	set(r, node, 0, v);
}

static void time_out(struct ref_flow *r, uint16_t node, uint32_t now)
{
	const struct flow_node *n = &r->doc->nodes[node];
	struct ref_value v = r->own[node].held;
	const struct ref_value *last = &r->out[node][0];

	r->own[node].waits = false;
	v.ms = now;
	if (n->type == FLOW_N_SRC_TIMER) {
		do {
			r->own[node].due += (uint32_t)flow_param_int(r->doc, n, 0);
		} while (passed(r->own[node].due, now));
		r->own[node].waits = !flow_param_int(r->doc, n, 1);
	}
	if (n->type == FLOW_N_SRC_TIMER || n->type == FLOW_N_STALE) {
		v.num = 1;
	} else if (n->type == FLOW_N_DEBOUNCE && last->type != FLOW_T_EVENT && last->valid &&
		   last->num == v.num && last->none == v.none && strcmp(last->text, v.text) == 0) {
		return;
	} else {
		/* delay, or a new value of debounce */
	}
	set(r, node, 0, v);
}

void ref_begin(struct ref_flow *r)
{
	for (uint16_t n = 0; n < r->doc->n_nodes; n++) {
		for (uint8_t i = 0; i < FLOW_OUT_MAX; i++) {
			r->out[n][i].fresh = false;
		}
	}
}

void ref_pass(struct ref_flow *r, enum ref_pass kind, uint32_t now)
{
	for (uint16_t n = 0; n < r->doc->n_nodes; n++) {
		uint8_t type = r->doc->nodes[n].type;
		const struct ref_value *in[FLOW_IN_MAX] = {NULL};
		bool fresh = false;
		bool event = false;
		int valid = 0;
		int wires = 0;

		if (kind == REF_TIME && r->own[n].waits && passed(r->own[n].due, now)) {
			time_out(r, n, now);
		}
		for (uint8_t i = 0; i < flow_desc(type)->n_in; i++) {
			in[i] = wired(r, n, i);
			if (in[i] != NULL) {
				wires++;
				valid += in[i]->valid;
				fresh |= in[i]->fresh;
				event |= in[i]->type == FLOW_T_EVENT;
			}
		}
		if (type > FLOW_N_SRC_MANUAL && (fresh || (kind == REF_START && !event)) &&
		    (event || valid == wires || (type == FLOW_N_LATEST && valid > 0))) {
			step(r, n, in, now);
		}
	}
}

void ref_load(struct ref_flow *r, const struct flow_doc *doc, uint32_t now)
{
	memset(r, 0, sizeof(*r));
	r->doc = doc;
	for (uint16_t n = 0; n < doc->n_nodes; n++) {
		const struct flow_node_desc *desc = flow_desc(doc->nodes[n].type);
		uint8_t type = doc->nodes[n].type;

		for (uint8_t i = 0; i < desc->n_out; i++) {
			uint8_t rule = desc->ports[desc->n_in + i].rule;

			r->out[n][i].type = rule == FLOW_P_SAME
						? wired(r, n, type == FLOW_N_SELECT ? 1 : 0)->type
						: (enum flow_type)rule;
			if (rule == FLOW_P_STATE && type <= FLOW_N_SRC_MANUAL) {
				ref_text(r, n, i, "unknown", now);
			}
		}
		if (type == FLOW_N_LATCH || type == FLOW_N_STALE) {
			ref_number(r, n, 0, 0, now);
		}
		if (type == FLOW_N_SRC_TIMER || type == FLOW_N_STALE) {
			r->own[n].waits = true;
			r->own[n].due = now + (uint32_t)flow_param_int(doc, &doc->nodes[n], 0);
		}
	}
	ref_pass(r, REF_START, now);
}
