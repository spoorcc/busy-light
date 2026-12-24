/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Random valid graphs and random input against the reference interpreter (plan 30 T4, TC-351,
 * TC-361). FLOW_GRAPHS and FLOW_GRAPH_SEED (environment) change the number and the seed.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "flow_test.h"
#include "harness.h"
#include "reference.h"

#define FLOWS 3
#define STEPS 40

static char json[FLOWS][12000];
static struct flow_doc doc[FLOWS];
static struct ref_flow ref[FLOWS];
static uint32_t seed;

static uint32_t pick(uint32_t n) { return test_rand(&seed) % n; }

/* ---- generator ---- */

struct port {
	char name[24];
	enum flow_type type;
};
static struct port have[400];
static unsigned int n_have;

static void offer(unsigned int node, const char *port, enum flow_type type)
{
	(void)snprintf(have[n_have].name, sizeof(have[0].name), "n%u.%s", node, port);
	have[n_have].type = type;
	n_have++;
}

/* A random output whose type is in mask, or NULL. */
static const struct port *take(uint32_t mask)
{
	unsigned int n = 0;

	for (unsigned int i = 0; i < n_have; i++) {
		n += (mask >> have[i].type) & 1U;
	}
	if (n == 0) {
		return NULL;
	}
	n = pick(n);
	for (unsigned int i = 0; i < n_have; i++) {
		if (((mask >> have[i].type) & 1U) != 0U && n-- == 0) {
			return &have[i];
		}
	}
	return NULL;
}

#define T(x) (1U << FLOW_T_##x)
#define NUMBERS (T(NUMBER) | T(BOOL))
#define VALUES (NUMBERS | T(COLOUR) | T(STATE))

static const char *const texts[] = {"success", "failure", "mine", "other", "a b", ""};
static const char *const states[] = {"unknown", "building", "success", "unstable",
				     "failure", "aborted",  "mine"};
static const char *const colours[] = {"red", "#102030", "off", "none"};

static size_t constant(char *to, size_t cap, enum flow_type type)
{
	if (type == FLOW_T_NUMBER) {
		return (size_t)snprintf(to, cap, "%d", (int)pick(9) - 4);
	}
	if (type == FLOW_T_BOOL) {
		return (size_t)snprintf(to, cap, "%s", pick(2) ? "true" : "false");
	}
	return (size_t)snprintf(to, cap, "\"%s\"",
				type == FLOW_T_STATE ? states[pick(7)] : texts[pick(6)]);
}

static size_t rows_state(char *to, size_t cap, enum flow_type type)
{
	size_t at = 0;
	unsigned int n = type == FLOW_T_BOOL ? 2 : 4;

	for (unsigned int i = 0; i < n; i++) {
		at += (size_t)snprintf(&to[at], cap - at, "%s[", i ? "," : "");
		if (type == FLOW_T_NUMBER) {
			at += (size_t)snprintf(&to[at], cap - at, "%d", (int)i - 1);
		} else if (type == FLOW_T_BOOL) {
			at += (size_t)snprintf(&to[at], cap - at, i ? "true" : "false");
		} else {
			at += (size_t)snprintf(&to[at], cap - at, "\"%s\"", states[i + 2]);
		}
		at += (size_t)snprintf(&to[at], cap - at, ",\"%s\"]", states[pick(7)]);
	}
	return at;
}

struct budget {
	unsigned int fx;
	unsigned int poll;
	unsigned int manual;
};

static size_t generate(char *to, size_t cap, unsigned int nodes, struct budget b)
{
	static char wires[8000];
	size_t at = (size_t)snprintf(to, cap,
				     "{\"schema\":\"lumnal.flow/1\",\"name\":\"r\",\"states\":["
				     "\"mine\"],\"nodes\":[");
	size_t w = 0;
	unsigned int n_wires = 0;

	n_have = 0;
	wires[0] = '\0';
	for (unsigned int id = 0; id < nodes;) {
		uint8_t type = (uint8_t)(id == 0 ? FLOW_N_SRC_PUSH : 1U + pick(FLOW_N_END - 1U));
		const struct port *in[3] = {NULL, NULL, NULL};
		const char *in_name[3] = {"in", "b", "b"};
		unsigned int n_in = 1;
		char p[1200] = "";
		size_t q = 0;
		enum flow_type out = FLOW_T_BOOL;
		bool has_out = true;

#define PAR(...) (q += (size_t)snprintf(&p[q], sizeof(p) - q, __VA_ARGS__))
		switch (type) {
		case FLOW_N_SRC_PUSH:
		case FLOW_N_SRC_MANUAL:
		case FLOW_N_SRC_TIMER:
			n_in = 0;
			if (type == FLOW_N_SRC_MANUAL && b.manual-- == 0) {
				b.manual = 0;
				continue;
			}
			if (type == FLOW_N_SRC_TIMER) {
				PAR("\"interval_ms\":%u,\"once\":%s", 1000 + pick(3000),
				    pick(3) ? "false" : "true");
			}
			break;
		case FLOW_N_SRC_POLL:
		case FLOW_N_SRC_JENKINS:
			n_in = 0;
			if (b.poll-- == 0) {
				b.poll = 0;
				continue;
			}
			PAR("\"url\":\"http://a\",\"interval_ms\":%u", 10000 + pick(200000));
			break;
		case FLOW_N_CMP:
			in[0] = take(NUMBERS | T(STATE) | T(TEXT));
			in_name[0] = "a";
			if (in[0] == NULL) {
				continue;
			}
			if ((T(NUMBER) | T(BOOL)) >> in[0]->type & 1U) {
				PAR("\"op\":\"%s\"", (const char *const[]){"eq", "ne", "lt", "le",
									   "gt", "ge"}[pick(6)]);
				in[1] = pick(2) ? take(NUMBERS) : NULL;
			} else {
				PAR("\"op\":\"%s\"", pick(2) ? "eq" : "ne");
				in[1] = pick(2) ? take(T(STATE) | T(TEXT)) : NULL;
			}
			n_in = in[1] != NULL ? 2 : 1;
			if (n_in == 1) {
				PAR(",\"value\":");
				q += constant(&p[q], sizeof(p) - q, in[0]->type);
			}
			break;
		case FLOW_N_IN_RANGE:
			in[0] = take(NUMBERS);
			PAR("\"min\":%d,\"max\":%d", -(int)pick(4), (int)pick(4));
			break;
		case FLOW_N_AND:
		case FLOW_N_OR:
			in[0] = take(NUMBERS);
			in[1] = take(NUMBERS);
			in_name[0] = "a";
			n_in = 2;
			break;
		case FLOW_N_NOT:
			in[0] = take(NUMBERS);
			break;
		case FLOW_N_EDGE:
			in[0] = take(NUMBERS);
			out = FLOW_T_EVENT;
			PAR("\"on\":\"%s\"",
			    (const char *const[]){"rise", "fall", "both"}[pick(3)]);
			break;
		case FLOW_N_MAP_STATE:
			in[0] = take(NUMBERS | T(STATE) | T(TEXT));
			out = FLOW_T_STATE;
			PAR("\"rows\":[");
			q += rows_state(&p[q], sizeof(p) - q, in[0] ? in[0]->type : FLOW_T_NUMBER);
			PAR("]");
			break;
		case FLOW_N_MAP_COLOUR:
			in[0] = take(T(STATE));
			out = FLOW_T_COLOUR;
			PAR("\"rows\":[");
			for (unsigned int i = 0; i < 5; i++) {
				PAR("%s[\"%s\",\"%s\"]", i ? "," : "", states[i + 2],
				    colours[pick(4)]);
			}
			PAR("]");
			break;
		case FLOW_N_SCALE:
			in[0] = take(NUMBERS);
			out = FLOW_T_NUMBER;
			PAR("\"in_min\":%d,\"in_max\":%d,\"out_min\":%d,\"out_max\":%d",
			    (int)pick(9) - 9, (int)pick(9), (int)pick(4000) - 2000,
			    (int)pick(4000) - 2000);
			if (pick(4) == 0) {
				q = 0;
				PAR("\"in_min\":5,\"in_max\":-3");
			}
			break;
		case FLOW_N_MATH:
			in[0] = take(NUMBERS);
			in[1] = take(NUMBERS);
			in_name[0] = "a";
			n_in = 2;
			out = FLOW_T_NUMBER;
			PAR("\"op\":\"%s\"",
			    (const char *const[]){"add", "sub", "mul", "min", "max"}[pick(5)]);
			break;
		case FLOW_N_HYST:
			in[0] = take(NUMBERS);
			PAR("\"high\":%d,\"low\":%d", (int)pick(4), -(int)pick(4));
			break;
		case FLOW_N_LATCH:
			in[0] = take(T(EVENT));
			in[1] = take(T(EVENT));
			in_name[0] = "set";
			in_name[1] = "reset";
			n_in = 2;
			break;
		case FLOW_N_DELAY:
		case FLOW_N_DEBOUNCE:
		case FLOW_N_STALE:
			in[0] = take(VALUES | T(EVENT));
			if (in[0] == NULL) {
				continue;
			}
			out = type == FLOW_N_STALE ? FLOW_T_BOOL : in[0]->type;
			PAR("\"%s\":%u",
			    type == FLOW_N_DELAY      ? "delay_ms"
			    : type == FLOW_N_DEBOUNCE ? "stable_ms"
						      : "after_ms",
			    1 + pick(pick(2) ? 60 : 4000));
			break;
		case FLOW_N_LATEST:
		case FLOW_N_SELECT: {
			unsigned int at0 = type == FLOW_N_SELECT ? 1 : 0;

			in[at0] =
			    take(type == FLOW_N_SELECT ? T(NUMBER) | T(COLOUR) | T(STATE) : VALUES);
			if (in[at0] == NULL) {
				continue;
			}
			out = in[at0]->type;
			in[at0 + 1] = take(1U << out);
			in_name[at0] = "a";
			n_in = 2;
			if (type == FLOW_N_SELECT) {
				in[0] = take(NUMBERS);
				in_name[0] = "cond";
				n_in = 3;
			}
			break;
		}
		default: /* fx.* */
			has_out = false;
			if (b.fx == 0) {
				continue;
			}
			PAR("\"priority\":%u", pick(8));
			if (type != FLOW_N_FX_LEVEL) {
				PAR(",\"zone\":\"ring\"");
			}
			in[0] = take(type == FLOW_N_FX_OFF	  ? T(EVENT)
				     : type == FLOW_N_FX_GRADIENT ? NUMBERS
				     : type == FLOW_N_FX_LEVEL	  ? NUMBERS
								  : T(COLOUR));
			in_name[0] = type == FLOW_N_FX_OFF	  ? "trigger"
				     : type == FLOW_N_FX_GRADIENT ? "enable"
				     : type == FLOW_N_FX_LEVEL	  ? "level"
								  : "colour";
			if (type == FLOW_N_FX_FADE) {
				PAR(",\"duration_ms\":100");
			} else if (type == FLOW_N_FX_BLINK) {
				PAR(",\"on_ms\":200,\"off_ms\":200");
			} else if (type == FLOW_N_FX_PULSE) {
				PAR(",\"period_ms\":1000");
			} else if (type == FLOW_N_FX_ROTATE) {
				PAR(",\"turn_ms\":1000");
			} else if (type == FLOW_N_FX_GRADIENT) {
				PAR(",\"stops\":[\"red\",\"blue\"]");
				if (pick(2)) {
					in[0] = NULL;
					n_in = 0;
				}
			} else if (type == FLOW_N_FX_LEVEL) {
				PAR(",\"colour\":\"red\"");
				in[1] = pick(2) ? take(NUMBERS) : NULL;
				in_name[1] = "start";
				n_in = in[1] != NULL ? 2 : 1;
			}
			break;
		}
		bool missing = false;

		for (unsigned int i = 0; i < n_in; i++) {
			missing = missing || (in[i] == NULL);
		}
		if (missing || n_wires + n_in > 60) {
			continue;
		}
		b.fx -= has_out ? 0 : 1;
		at += (size_t)snprintf(&to[at], cap - at,
				       "%s{\"id\":\"n%u\",\"type\":\"%s\",\"params\":{%s}}",
				       id ? "," : "", id, flow_desc(type)->name, p);
		for (unsigned int i = 0; i < n_in; i++) {
			w += (size_t)snprintf(&wires[w], sizeof(wires) - w, "%s[\"%s\",\"n%u.%s\"]",
					      n_wires++ ? "," : "", in[i]->name, id, in_name[i]);
		}
		if (type <= FLOW_N_SRC_MANUAL) {
			const struct flow_node_desc *d = flow_desc(type);

			for (uint8_t i = 0; i < d->n_out; i++) {
				offer(id, d->ports[i].name, (enum flow_type)d->ports[i].rule);
			}
		} else if (has_out) {
			offer(id, "out", out);
		}
		id++;
	}
	return at + (size_t)snprintf(&to[at], cap - at, "],\"wires\":[%s]}", wires);
}

/* ---- comparison ---- */

static void expect_same(const struct flow_cell *cell, const struct ref_value *want, uint8_t flow,
			const char *what, unsigned int graph, unsigned int step)
{
	const char *text = NULL;

	zassert_equal((cell->flags & FLOW_CELL_VALID) != 0U, want->valid,
		      "%s: valid, graph %u step %u", what, graph, step);
	if (!want->valid) {
		return;
	}
	zassert_equal(cell->type, want->type, "%s: type, graph %u", what, graph);
	zassert_equal(cell->produced_ms, want->ms, "%s: time %u, not %u, graph %u step %u", what,
		      cell->produced_ms, want->ms, graph, step);
	zassert_equal((cell->flags & FLOW_CELL_NONE) != 0U, want->none,
		      "%s: none, graph %u step %u", what, graph, step);
	if (want->type == FLOW_T_TEXT) {
		text = h.e.img.text[cell->text];
	} else if (want->type == FLOW_T_STATE) {
		text = flow_image_state_text(&h.e.img, flow, cell->v);
	} else if (!want->none && want->type != FLOW_T_EVENT) {
		zassert_equal(cell->v, want->num, "%s: %d, not %d, graph %u step %u", what, cell->v,
			      (int)want->num, graph, step);
	}
	if (text != NULL) {
		zassert_true(strcmp(text, want->text) == 0, "%s: %s, not %s, graph %u step %u",
			     what, text, want->text, graph, step);
	}
}

/* Every output, and the effect commands of this run in their order. */
static void compare(unsigned int flows, unsigned int graph, unsigned int step, uint32_t now)
{
	unsigned int seen = 0;
	unsigned int want = 0;
	uint16_t first[FLOWS] = {0};
	uint16_t base = 0;

	for (unsigned int f = 0; f < flows; f++) {
		first[f] = base;
		for (uint16_t n = 0; n < doc[f].n_nodes; n++) {
			const struct flow_rt_node *node = &h.e.img.node[base + n];

			for (uint8_t i = 0; i < flow_desc(node->type)->n_out; i++) {
				expect_same(&h.e.img.cell[node->out_cell + i], &ref[f].out[n][i],
					    (uint8_t)f, flow_desc(node->type)->name, graph, step);
			}
		}
		base += doc[f].n_nodes;
		want += ref[f].n_effects;
	}
	zassert_equal(h.n_seen, want, "graph %u step %u: %u effects, not %u", graph, step, h.n_seen,
		      want);
	/* the order counts inside a flow; two flows never touch the same effect node */
	for (unsigned int f = 0; f < flows; f++) {
		for (unsigned int i = 0; i < ref[f].n_effects; i++) {
			const struct ref_effect *fx = &ref[f].effect[i];

			while (seen < h.n_seen &&
			       (h.seen[seen].node < first[f] ||
				h.seen[seen].node >= first[f] + doc[f].n_nodes)) {
				seen++;
			}
			zassert_true(seen < h.n_seen);
			zassert_equal(h.seen[seen].node, first[f] + fx->node, "graph %u step %u",
				      graph, step);
			zassert_equal(h.seen[seen].now_ms, now);
			expect_same(&h.seen[seen].in[0], &fx->in[0], (uint8_t)f, "effect", graph,
				    step);
			expect_same(&h.seen[seen].in[1], &fx->in[1], (uint8_t)f, "effect", graph,
				    step);
			seen++;
		}
		seen = 0;
		ref[f].n_effects = 0;
	}
	h.n_seen = 0;
}

/* ---- input ---- */

struct sent {
	uint8_t source;
	uint8_t kind;
	uint16_t node; /* in the image */
	uint8_t event; /* port, or 0xFF */
	uint8_t fails;
	uint32_t ms;
};
struct pending {
	bool first, second, bad, named;
	int32_t num[2];
	char text[33];
	uint32_t ms[2];
	uint8_t fails;
};

/* Applies one input to every flow that has the source. */
static void feed(unsigned int flows, const struct sent *s, const struct pending *p, uint32_t now)
{
	uint16_t base = 0;

	for (unsigned int f = 0; f < flows; f++) {
		struct ref_flow *r = &ref[f];
		bool touched = false;

		for (uint16_t n = 0; n < doc[f].n_nodes; n++) {
			if (!((s->kind == FLOW_N_SRC_PUSH && doc[f].nodes[n].type == s->kind) ||
			      base + n == s->node)) {
				continue;
			}
			if (!touched) {
				ref_begin(r);
				touched = true;
			}
			if (p == NULL &&
			    (s->kind == FLOW_N_SRC_PUSH || s->kind == FLOW_N_SRC_MANUAL)) {
				ref_number(r, n, s->event, 1, s->ms);
			} else if (p == NULL) {
				ref_number(r, n, s->event, 1, now);
				if (s->kind == FLOW_N_SRC_POLL) {
					ref_number(r, n, 2, 0, now);
				}
				if (s->fails >= 3) {
					ref_text(r, n, s->kind == FLOW_N_SRC_POLL ? 4 : 0,
						 "unknown", now);
				}
			} else if (s->kind == FLOW_N_SRC_POLL) {
				uint32_t ms = p->second ? p->ms[1] : p->ms[0];

				if (p->first) {
					ref_number(r, n, 0, p->num[0], p->ms[0]);
				}
				if (p->second) {
					ref_text(r, n, 1, p->text, ms);
				}
				ref_number(r, n, 2, !p->bad, ms);
				ref_text(r, n, 4, p->second && p->fails < 3 ? p->text : "unknown",
					 ms);
			} else {
				if (p->first) {
					ref_text(r, n, 0,
						 p->fails >= 3 ? "unknown"
						 : p->named    ? p->text
							       : states[p->num[0]],
						 p->ms[0]);
				}
				if (p->second) {
					ref_number(r, n, 1, p->num[1], p->ms[1]);
				}
			}
		}
		base += doc[f].n_nodes;
		if (touched) {
			ref_pass(r, REF_INPUT, now);
		}
	}
}

static void ref_timers(unsigned int flows, uint32_t now)
{
	for (unsigned int f = 0; f < flows; f++) {
		ref_begin(&ref[f]);
		ref_pass(&ref[f], REF_TIME, now);
	}
}

static unsigned long setting(const char *name, unsigned long otherwise)
{
	const char *text = getenv(name);

	return text != NULL ? strtoul(text, NULL, 0) : otherwise;
}

static void one_graph(unsigned int graph)
{
	/* a third of the runs passes the end of the clock */
	uint32_t now = pick(3) == 0 ? 0xFFFFFFFFU - pick(20000) : test_rand(&seed);
	unsigned int flows = 1 + pick(FLOWS);
	struct flow_source_info src[FLOW_SOURCES_MAX];
	struct pending pend[FLOW_SOURCES_MAX] = {0};
	struct flow_error err;
	unsigned int n_src = 0;

	harness_init();
	flow_engine_load_begin(&h.e, now);
	for (unsigned int f = 0; f < flows; f++) {
		struct budget b = {16 / flows, 4 / flows, 4 / flows};

		zassert_true(generate(json[f], sizeof(json[f]), 3 + pick(60 / flows - 2), b) <
			     sizeof(json[f]) - 1);
		zassert_equal(flow_parse_ok(json[f], &doc[f], &err), 0, "graph %u: %s\n%s", graph,
			      flow_err_name(err.code), json[f]);
		zassert_equal(flow_engine_load_add(&h.e, &doc[f], &err), 0, "graph %u: %s", graph,
			      flow_err_name(err.code));
		ref_load(&ref[f], &doc[f], now);
	}
	zassert_equal(flow_engine_load_commit(&h.e), 0);
	compare(flows, graph, 0, now);
	for (uint8_t i = 0; i < FLOW_SOURCES_MAX; i++) {
		if (flow_engine_source_info(&h.e, i, &src[n_src]) == 0) {
			n_src++;
		}
	}
	for (unsigned int step = 1; step <= STEPS; step++) {
		struct sent events[8];
		unsigned int n_events = 0;
		bool has[FLOW_SOURCES_MAX] = {false};
		static const uint32_t hop[] = {20, 20, 20, 100, 700, 4000, 400000};

		now += pick(5) == 0 ? pick(hop[pick(7)]) : hop[pick(4)];
		for (unsigned int k = pick(4); k > 0; k--) {
			unsigned int i = pick(n_src);
			struct pending *p = &pend[i];
			bool is_poll = flow_is_poll(src[i].kind);
			struct flow_value v[2];
			struct flow_post post[2] = {{0, &v[0]}, {1, &v[1]}};
			uint32_t ms = now - pick(30);
			unsigned int what = pick(5);
			const struct sent ev = {(uint8_t)i, src[i].kind, src[i].node, 0, 0, ms};

			if (is_poll && what == 0) {
				flow_engine_post_error(&h.e, src[i].id);
				p->fails += p->fails < 3;
				p->bad = true;
				events[n_events] = ev;
				events[n_events++].event = src[i].kind == FLOW_N_SRC_POLL ? 3 : 1;
				continue;
			}
			if (src[i].kind == FLOW_N_SRC_MANUAL ||
			    (src[i].kind == FLOW_N_SRC_PUSH && what == 0)) {
				v[0] = event_value(ms);
				post[0].port = src[i].kind == FLOW_N_SRC_PUSH ? 2 : 0;
				if (flow_engine_post(&h.e, src[i].id, post, 1) == 0) {
					events[n_events] = ev;
					events[n_events++].event = post[0].port;
				}
				continue;
			}
			if (src[i].kind == FLOW_N_SRC_POLL) {
				v[0] = num_value((int32_t)pick(9) - 4, ms);
				v[1] =
				    text_value(pick(2) ? states[pick(7)] : texts[pick(6)], ms + 1);
			} else {
				v[0] = pick(2) ? state_value((int32_t)pick(6), ms)
					       : text_value(texts[pick(6)], ms);
				v[1] = num_value((int32_t)pick(1100), ms + 1);
			}
			bool first = src[i].kind == FLOW_N_SRC_JENKINS || pick(3) != 0;
			bool second = src[i].kind != FLOW_N_SRC_JENKINS && (!first || pick(2));

			zassert_equal(flow_engine_post(&h.e, src[i].id, first ? post : &post[1],
						       (size_t)first + second),
				      0);
			if (first) {
				p->num[0] = v[0].num;
				p->ms[0] = ms;
				p->named = v[0].type == FLOW_T_TEXT;
				if (p->named) {
					strcpy(p->text, v[0].text);
				}
			}
			if (second) {
				p->num[1] = v[1].num;
				p->ms[1] = ms + 1;
				if (v[1].type == FLOW_T_TEXT) {
					strcpy(p->text, v[1].text);
				}
			}
			p->first |= first;
			p->second |= second;
			p->fails = 0;
			p->bad = false;
			has[i] = true;
		}
		flow_engine_run(&h.e, now);
		for (unsigned int k = 0; k < n_events; k++) {
			/* the count of errors is read when the event is handled */
			events[k].fails = pend[events[k].source].fails;
			feed(flows, &events[k], NULL, now);
		}
		for (unsigned int i = 0; i < n_src; i++) {
			if (has[i]) {
				const struct sent s = {(uint8_t)i, src[i].kind, src[i].node,
						       0,	   0,		0};

				feed(flows, &s, &pend[i], now);
				pend[i].first = false;
				pend[i].second = false;
			}
		}
		ref_timers(flows, now);
		compare(flows, graph, step, now);
	}
}

ZTEST(flow_engine, test_random_graphs_against_the_reference)
{
	unsigned long graphs = setting("FLOW_GRAPHS", 3000);

	seed = (uint32_t)setting("FLOW_GRAPH_SEED", 0x1EAF1008);
	for (unsigned long g = 0; g < graphs; g++) {
		one_graph((unsigned int)g);
	}
	TC_PRINT("%lu graphs\n", graphs);
	/* a run that compares nothing would pass too */
	for (uint8_t t = 1; t < FLOW_N_END; t++) {
		TC_PRINT("  %s %lu\n", flow_desc(t)->name, ref_used[t]);
		zassert_true(graphs < 1000 || ref_used[t] > 1000, "%s is hardly used",
			     flow_desc(t)->name);
	}
}
