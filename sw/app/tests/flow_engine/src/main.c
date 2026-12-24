/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The flow engine (plan 30 T3, T4, T15, T18, T20, T21, T34, T35, T38, T40, T42): TC-351 and TC-360
 * (engine part), TC-361 (host part), TC-366 and TC-367. Effects go to a recording port.
 */
#include <errno.h>
#include <stdio.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "flow/flow_parse.h"
#include "harness.h"

struct harness h;
static struct flow_doc doc;
static struct flow_error err;
static char text[16384];

/* ---- harness ---- */

static void fake_run(void *user, const struct flow_activation *act, uint32_t now_ms)
{
	ARG_UNUSED(user);
	zassert_equal(h.depth, 0, "an effect runs under the lock");
	zassert_true(h.n_seen < SEEN_MAX);
	h.seen[h.n_seen++] = (struct seen){
	    act->node, act->img->node[act->node].type, now_ms, {act->in[0], act->in[1]}};
}
static void fake_stop_all(void *user)
{
	ARG_UNUSED(user);
	h.n_stop++;
}
static uint32_t fake_cost(void *user)
{
	ARG_UNUSED(user);
	zassert_equal(h.depth, 0, "a pass runs under the lock");
	h.clock_us += h.step_us[MIN(h.reads, ARRAY_SIZE(h.step_us) - 1U)];
	h.reads++;
	return h.clock_us;
}
static void fake_lock(void *user)
{
	ARG_UNUSED(user);
	zassert_equal(h.depth, 0);
	h.depth++;
	h.locks++;
}
static void fake_unlock(void *user)
{
	ARG_UNUSED(user);
	h.depth--;
}
static const struct flow_fx_port port_ok = {fake_run, fake_stop_all};
static const struct flow_engine_config cfg_ok = {fake_cost, fake_lock, fake_unlock, &port_ok, NULL};

void harness_init(void)
{
	memset(&h, 0, sizeof(h));
	h.clock_us = 0xFFFFFF00U; /* the counter passes its end in every test */
	zassert_equal(flow_engine_init(&h.e, &cfg_ok), 0);
}

int flow_parse_ok(const char *json, struct flow_doc *to, struct flow_error *why)
{
	int rc = flow_parse(json, strlen(json), to, why);

	return (rc == 0) ? flow_validate(to, why) : rc;
}

void harness_load(uint32_t now_ms, const char *const *flows, size_t n)
{
	flow_engine_load_begin(&h.e, now_ms);
	for (size_t i = 0; i < n; i++) {
		zassert_equal(flow_parse_ok(flows[i], &doc, &err), 0, "%s: %s",
			      flow_err_name(err.code), flows[i]);
		zassert_equal(flow_engine_load_add(&h.e, &doc, &err), 0);
	}
	zassert_equal(flow_engine_load_commit(&h.e), 0);
}

uint16_t source_of(uint8_t kind, unsigned int nth)
{
	struct flow_source_info info;

	for (uint8_t i = 0; i < FLOW_SOURCES_MAX; i++) {
		if (flow_engine_source_info(&h.e, i, &info) == 0 && info.kind == kind &&
		    nth-- == 0) {
			return info.id;
		}
	}
	zassert_unreachable("no such source");
	return 0;
}

struct flow_value num_value(int32_t v, uint32_t ms)
{
	return (struct flow_value){.type = FLOW_T_NUMBER, .produced_ms = ms, .num = v};
}
struct flow_value state_value(int32_t state, uint32_t ms)
{
	return (struct flow_value){.type = FLOW_T_STATE, .produced_ms = ms, .num = state};
}
struct flow_value text_value(const char *t, uint32_t ms)
{
	struct flow_value v = {.type = FLOW_T_TEXT, .produced_ms = ms};

	(void)snprintf(v.text, sizeof(v.text), "%s", t);
	return v;
}
struct flow_value event_value(uint32_t ms)
{
	return (struct flow_value){.type = FLOW_T_EVENT, .produced_ms = ms};
}

static int post(uint16_t id, uint8_t port, struct flow_value v)
{
	const struct flow_post one = {port, &v};

	return flow_engine_post(&h.e, id, &one, 1);
}

/* One flow from its nodes and wires; the id "x" is the node under test. */
#define FLOW(nodes, wires)                                                                         \
	"{\"schema\":\"lumnal.flow/1\",\"name\":\"t\",\"nodes\":[" nodes "],\"wires\":[" wires "]" \
	"}"
#define NODE(id, type, params) "{\"id\":\"" id "\",\"type\":\"" type "\",\"params\":{" params "}}"
#define WIRE(from, to) "[\"" from "\",\"" to "\"]"
#define POLL(id) NODE(id, "src.poll", "\"url\":\"http://a\",\"interval_ms\":10000")
#define PUSH NODE("p", "src.push", "")
#define PUSH_N NODE("n%d", "src.push", "")
#define SOLID(id) NODE(id, "fx.solid", "\"zone\":\"ring\",\"priority\":1")
#define MAP                                                                                        \
	NODE("m", "map_colour",                                                                    \
	     "\"rows\":[[\"unknown\",\"white\"],[\"success\",\"green\"],[\"failure\",\"red\"]]")
#define SHOW                                                                                       \
	FLOW(PUSH "," MAP "," SOLID("s"), WIRE("p.state", "m.in") "," WIRE("m.out", "s.colour"))

static void load1(uint32_t now, const char *flow) { harness_load(now, &flow, 1); }

/* The first node of a type; its first output. */
static uint16_t node_of(uint8_t type)
{
	for (uint16_t n = 0; n < h.e.img.n_nodes; n++) {
		if (h.e.img.node[n].type == type) {
			return n;
		}
	}
	zassert_unreachable("no such node");
	return 0;
}
static const struct flow_cell *out_of(uint8_t type)
{
	return &h.e.img.cell[h.e.img.node[node_of(type)].out_cell];
}
static struct flow_status status(void)
{
	struct flow_status st;

	flow_engine_status(&h.e, &st);
	return st;
}

/* ---- load and start (T20, T34, T35; SW-019) ---- */

ZTEST(flow_engine, test_config)
{
	struct flow_engine_config cfg = cfg_ok;
	const struct flow_fx_port no_run = {NULL, fake_stop_all};
	const struct flow_fx_port no_stop = {fake_run, NULL};

	harness_init();
	cfg.cost_us = NULL;
	zassert_equal(flow_engine_init(&h.e, &cfg), -EINVAL);
	cfg = cfg_ok;
	cfg.lock = NULL;
	zassert_equal(flow_engine_init(&h.e, &cfg), -EINVAL);
	cfg = cfg_ok;
	cfg.unlock = NULL;
	zassert_equal(flow_engine_init(&h.e, &cfg), -EINVAL);
	cfg.lock = NULL;
	zassert_equal(flow_engine_init(&h.e, &cfg), 0);
	load1(0, SHOW);
	flow_engine_run(&h.e, 20);
	zassert_equal(h.locks, 0);
	cfg.fx = NULL;
	zassert_equal(flow_engine_init(&h.e, &cfg), -EINVAL);
	cfg.fx = &no_run;
	zassert_equal(flow_engine_init(&h.e, &cfg), -EINVAL);
	cfg.fx = &no_stop;
	zassert_equal(flow_engine_init(&h.e, &cfg), -EINVAL);
}

ZTEST(flow_engine, test_unknown_is_shown_at_load)
{
	harness_init();
	load1(1000, SHOW);
	zassert_equal(h.n_stop, 1);
	zassert_equal(h.n_seen, 1, "the first frame shows the state unknown");
	zassert_equal(h.seen[0].type, FLOW_N_FX_SOLID);
	zassert_equal(h.seen[0].in[0].v, 0xFFFFFF);
	zassert_equal(h.seen[0].now_ms, 1000);
	zassert_equal(status().heartbeat, 1);
	zassert_false(status().fault || status().load_failed || status().src_stale);
	/* nothing arrives: nothing runs */
	flow_engine_run(&h.e, 1020);
	zassert_equal(h.n_seen, 1);
	zassert_equal(status().heartbeat, 2);
}

ZTEST(flow_engine, test_start_values)
{
	harness_init();
	load1(
	    5,
	    FLOW(PUSH
		 "," NODE("h", "hyst", "\"high\":2,\"low\":1") "," NODE("l", "latch", "") "," NODE(
		     "s", "stale", "\"after_ms\":100") "," NODE("g", "fx.gradient",
								"\"zone\":\"ring\",\"priority\":1,"
								"\"stops\":[\"red\",\"blue\"]"),
		 WIRE("p.level", "h.in") "," WIRE("p.heartbeat", "l.set") "," WIRE(
		     "p.heartbeat", "l.reset") "," WIRE("p.level", "s.in")));
	zassert_equal(out_of(FLOW_N_SRC_PUSH)[0].v, FLOW_STATE_UNKNOWN);
	zassert_true(out_of(FLOW_N_SRC_PUSH)[0].flags & FLOW_CELL_VALID);
	zassert_false(out_of(FLOW_N_SRC_PUSH)[1].flags & FLOW_CELL_VALID);
	zassert_false(out_of(FLOW_N_HYST)->flags & FLOW_CELL_VALID);
	zassert_true(out_of(FLOW_N_LATCH)->flags & FLOW_CELL_VALID);
	zassert_equal(out_of(FLOW_N_LATCH)->v, 0);
	zassert_true(out_of(FLOW_N_STALE)->flags & FLOW_CELL_VALID);
	zassert_equal(out_of(FLOW_N_STALE)->v, 0);
	/* an unwired enable is true, so the gradient starts */
	zassert_equal(h.n_seen, 1);
	zassert_equal(h.seen[0].type, FLOW_N_FX_GRADIENT);
	zassert_false(h.seen[0].in[0].flags & FLOW_CELL_VALID);
}

ZTEST(flow_engine, test_push_reaches_every_push_node_and_old_ids_are_refused)
{
	static const char *const two[] = {SHOW, SHOW};
	uint16_t id;

	harness_init();
	harness_load(0, two, 2);
	id = source_of(FLOW_N_SRC_PUSH, 0);
	h.n_seen = 0;
	zassert_equal(post(id, 0, state_value(FLOW_STATE_FAILURE, 7)), 0);
	flow_engine_run(&h.e, 20);
	zassert_equal(h.n_seen, 2);
	zassert_equal(h.seen[0].in[0].v, 0xFF0000);
	zassert_equal(h.seen[1].in[0].v, 0xFF0000);
	zassert_equal(h.seen[1].in[0].produced_ms, 7);

	zassert_equal(post(id + 1U, 0, state_value(0, 0)), -ENOENT);
	zassert_equal(post(id + FLOW_SOURCES_MAX, 0, state_value(0, 0)), -ENOENT);
	flow_engine_load_begin(&h.e, 40);
	zassert_equal(post(id, 0, state_value(0, 0)), -ENOENT, "no post during a load");
	zassert_equal(flow_engine_load_commit(&h.e), 0);
	zassert_equal(post(id, 0, state_value(0, 0)), -ENOENT, "an empty set has no source");
	harness_load(60, two, 2);
	zassert_equal(post(id, 0, state_value(0, 0)), -ENOENT, "the id of an older load");
	flow_engine_post_error(&h.e, id);
	zassert_not_equal(source_of(FLOW_N_SRC_PUSH, 0), id);
}

ZTEST(flow_engine, test_a_set_that_does_not_load)
{
	struct flow_source_info info;
	int rc = 0;

	harness_init();
	zassert_equal(flow_engine_load_commit(&h.e), -EPERM);
	flow_engine_run(&h.e, 0);
	load1(0, SHOW);
	flow_engine_load_begin(&h.e, 20);
	zassert_equal(h.n_stop, 2, "the old effects stop");
	for (int i = 0; i <= CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX; i++) {
		zassert_equal(rc, 0);
		zassert_equal(flow_parse_ok(SHOW, &doc, &err), 0);
		rc = flow_engine_load_add(&h.e, &doc, &err);
	}
	zassert_equal(rc, -EINVAL);
	zassert_equal(err.code, FLOW_ERR_LIMIT_FLOWS);
	zassert_equal(flow_engine_load_add(&h.e, &doc, &err), -EPERM);
	zassert_equal(flow_engine_load_commit(&h.e), -EPERM);
	zassert_true(status().load_failed);
	zassert_equal(flow_engine_source_info(&h.e, 0, &info), -ENOENT);
	h.n_seen = 0;
	flow_engine_run(&h.e, 1000);
	zassert_equal(h.n_seen, 0, "no flow runs after a failed load");
	/* the next load starts clean, and a flow that the glue could not read is remembered */
	load1(1020, SHOW);
	zassert_false(status().load_failed);
	flow_engine_load_begin(&h.e, 1040);
	flow_engine_note_load_failure(&h.e);
	zassert_equal(flow_parse_ok(SHOW, &doc, &err), 0);
	zassert_equal(flow_engine_load_add(&h.e, &doc, &err), 0);
	zassert_equal(flow_engine_load_commit(&h.e), 0);
	zassert_true(status().load_failed);
}

ZTEST(flow_engine, test_source_table)
{
	struct flow_source_info info;

	harness_init();
	load1(
	    0,
	    FLOW(
		NODE("a", "src.manual", "") "," NODE(
		    "b", "src.poll",
		    "\"url\":\"https://h/p\",\"interval_ms\":20000,\"pointer\":\"/x\","
		    "\"credential\":\"ci\"") "," NODE("c", "src.jenkins",
						      "\"url\":\"https://"
						      "j\",\"interval_ms\":10000,"
						      "\"credential\":\"jen\"") "," PUSH
										"," NODE(
										    "t",
										    "src.timer",
										    "\"interval"
										    "_ms\":"
										    "1000") "," POLL("z"),
		""));
	zassert_equal(flow_engine_source_info(&h.e, 0, &info), 0);
	zassert_equal(info.kind, FLOW_N_SRC_PUSH);
	zassert_is_null(info.url);
	zassert_equal(flow_engine_source_info(&h.e, 2, &info), 0);
	zassert_equal(info.kind, FLOW_N_SRC_POLL);
	zassert_equal(info.interval_ms, 20000);
	zassert_mem_equal(info.url, "https://h/p", info.url_len);
	zassert_equal(info.url_len, 11);
	zassert_mem_equal(info.pointer, "/x", 2);
	zassert_mem_equal(info.credential, "ci", 2);
	zassert_equal(info.flows, 1);
	zassert_equal(flow_engine_source_info(&h.e, 3, &info), 0);
	zassert_equal(info.kind, FLOW_N_SRC_JENKINS);
	zassert_mem_equal(info.credential, "jen", 3);
	zassert_is_null(info.pointer);
	zassert_equal(flow_engine_source_info(&h.e, 4, &info), 0);
	zassert_is_null(info.credential);
	zassert_equal(flow_engine_source_info(&h.e, 5, &info), -ENOENT, "a timer is no source");
	zassert_equal(flow_engine_source_info(&h.e, FLOW_SOURCES_MAX, &info), -ENOENT);
}

/* ---- nodes (T3) ---- */

#define X(type, params) NODE("x", type, params)
#define A(port) "," WIRE("a.value", "x." port)
#define B(port) "," WIRE("b.value", "x." port)

/* The numbers a and b go in, one value comes out; NOTHING: the output is not valid. */
ZTEST(flow_engine, test_number_nodes)
{
	enum { NOTHING = INT32_MIN + 77 };
	static const struct {
		const char *node;
		const char *wires;
		int32_t a, b, want;
	} t[] = {
	    {X("math", "\"op\":\"add\""), A("a") B("b"), 2, 3, 5},
	    {X("math", "\"op\":\"add\""), A("a") B("b"), INT32_MAX, 1, INT32_MAX},
	    {X("math", "\"op\":\"add\""), A("a") B("b"), INT32_MIN, -1, INT32_MIN},
	    {X("math", "\"op\":\"sub\""), A("a") B("b"), 2, 3, -1},
	    {X("math", "\"op\":\"sub\""), A("a") B("b"), 0, INT32_MIN, INT32_MAX},
	    {X("math", "\"op\":\"mul\""), A("a") B("b"), INT32_MIN, INT32_MIN, INT32_MAX},
	    {X("math", "\"op\":\"mul\""), A("a") B("b"), INT32_MIN, 2, INT32_MIN},
	    {X("math", "\"op\":\"min\""), A("a") B("b"), -2, 1, -2},
	    {X("math", "\"op\":\"max\""), A("a") B("b"), -2, 1, 1},
	    {X("math", "\"op\":\"min\""), A("a") B("b"), 4, 1, 1},
	    {X("math", "\"op\":\"max\""), A("a") B("b"), 4, 1, 4},
	    {X("scale", "\"in_min\":0,\"in_max\":3"), A("in"), 1, 0, 333},
	    {X("scale", "\"in_min\":0,\"in_max\":3"), A("in"), 2, 0, 666},
	    {X("scale", "\"in_min\":0,\"in_max\":3"), A("in"), 9, 0, 1000},
	    {X("scale", "\"in_min\":0,\"in_max\":3"), A("in"), -9, 0, 0},
	    {X("scale", "\"in_min\":10,\"in_max\":0"), A("in"), 2, 0, 800},
	    {X("scale", "\"in_min\":10,\"in_max\":0"), A("in"), 11, 0, 0},
	    /* toward zero, not down: -10 / 3 */
	    {X("scale", "\"in_min\":0,\"in_max\":3,\"out_min\":0,\"out_max\":-10"), A("in"), 1, 0,
	     -3},
	    {X("scale", "\"in_min\":-1073741824,\"in_max\":1073741824,\"out_min\":1073741824,"
			"\"out_max\":-1073741824"),
	     A("in"), INT32_MAX, 0, -1073741824},
	    {X("in_range", "\"min\":1,\"max\":2"), A("in"), 0, 0, 0},
	    {X("in_range", "\"min\":1,\"max\":2"), A("in"), 1, 0, 1},
	    {X("in_range", "\"min\":1,\"max\":2"), A("in"), 2, 0, 1},
	    {X("in_range", "\"min\":1,\"max\":2"), A("in"), 3, 0, 0},
	    {X("and", ""), A("a") B("b"), 5, -1, 1},
	    {X("and", ""), A("a") B("b"), 5, 0, 0},
	    {X("and", ""), A("a") B("b"), 0, 5, 0},
	    {X("or", ""), A("a") B("b"), 0, 0, 0},
	    {X("or", ""), A("a") B("b"), 0, 2, 1},
	    {X("or", ""), A("a") B("b"), 2, 0, 1},
	    {X("not", ""), A("in"), 0, 0, 1},
	    {X("not", ""), A("in"), 7, 0, 0},
	    {X("cmp", "\"op\":\"eq\",\"value\":4"), A("a"), 4, 0, 1},
	    {X("cmp", "\"op\":\"ne\",\"value\":4"), A("a"), 4, 0, 0},
	    {X("cmp", "\"op\":\"lt\",\"value\":4"), A("a"), 4, 0, 0},
	    {X("cmp", "\"op\":\"le\",\"value\":4"), A("a"), 4, 0, 1},
	    {X("cmp", "\"op\":\"gt\",\"value\":4"), A("a"), 5, 0, 1},
	    {X("cmp", "\"op\":\"gt\",\"value\":4"), A("a"), 4, 0, 0},
	    {X("cmp", "\"op\":\"ge\",\"value\":-2147483648"), A("a"), INT32_MIN, 0, 1},
	    {X("cmp", "\"op\":\"lt\""), A("a") B("b"), INT32_MIN, INT32_MAX, 1},
	    {X("cmp", "\"op\":\"eq\""), A("a") B("b"), 3, 4, 0},
	    {X("map_state", "\"rows\":[[1,\"success\"],[-1,\"failure\"]]"), A("in"), -1, 0,
	     FLOW_STATE_FAILURE},
	    {X("map_state", "\"rows\":[[1,\"success\"],[-1,\"failure\"]]"), A("in"), 2, 0,
	     FLOW_STATE_UNKNOWN},
	    {X("hyst", "\"high\":5,\"low\":2"), A("in"), 5, 0, 1},
	    {X("hyst", "\"high\":5,\"low\":2"), A("in"), 4, 0, 0},
	    {X("stale", "\"after_ms\":1"), A("in"), 4, 0, 1},
	    {X("select", ""), A("cond") A("a") B("b"), 1, 9, 1},
	    {X("select", ""), A("cond") A("a") B("b"), 0, 9, 9},
	    {X("delay", "\"delay_ms\":100"), A("in"), 1, 0, NOTHING},
	};

	harness_init();
	for (size_t i = 0; i < ARRAY_SIZE(t); i++) {
		const struct flow_cell *out;
		uint16_t x = 0;

		(void)snprintf(text, sizeof(text),
			       FLOW(POLL("a") "," POLL("b") "," NODE("dummy", "not", "") ",%s",
				    WIRE("a.value", "dummy.in") "%s"),
			       t[i].node, t[i].wires);
		load1(0, text);
		for (uint16_t n = 0; n < doc.n_nodes; n++) {
			x = strcmp(doc.nodes[n].id, "x") == 0 ? n : x;
		}
		out = &h.e.img.cell[h.e.img.node[x].out_cell];
		zassert_equal(post(source_of(FLOW_N_SRC_POLL, 0), 0, num_value(t[i].a, 1)), 0);
		flow_engine_run(&h.e, 1);
		zassert_equal(post(source_of(FLOW_N_SRC_POLL, 1), 0, num_value(t[i].b, 2)), 0);
		flow_engine_run(&h.e, 2);
		zassert_equal((out->flags & FLOW_CELL_VALID) != 0, t[i].want != NOTHING, "%s",
			      t[i].node);
		zassert_true(t[i].want == NOTHING || out->v == t[i].want, "%s with %d, %d: %d",
			     t[i].node, t[i].a, t[i].b, out->v);
	}
}

/* User states travel by name: each flow has its own numbers. */
ZTEST(flow_engine, test_states_and_texts)
{
#define NAMED(states, value)                                                                                                \
	"{\"schema\":\"lumnal.flow/1\",\"name\":\"t\",\"states\":[" states "],\"nodes\":[" PUSH                             \
	"," POLL("q") "," NODE("c", "cmp", "\"op\":\"eq\",\"value\":\"" value "\"") "," NODE("l", "latest", "") "," NODE(   \
	    "d", "cmp",                                                                                                     \
	    "\"op\":\"eq\"") "],\"wires\":[" WIRE("p.state",                                                                \
						  "c.a") "," WIRE("p.state",                                                \
								  "l.a") "," WIRE("q.state",                                \
										  "l.b") "," WIRE("l.out",                  \
												  "d.a") "," WIRE("q.text", \
														  "d.b") "]}"
	static const char *const two[] = {NAMED("\"lunch\",\"away\"", "away"),
					  NAMED("\"away\"", "away")};
	struct flow_value v[2];
	const struct flow_post both[] = {{0, &v[0]}, {1, &v[1]}};
	uint16_t push;
	uint16_t poll;

	harness_init();
	harness_load(0, two, 2);
	push = source_of(FLOW_N_SRC_PUSH, 0);
	poll = source_of(FLOW_N_SRC_POLL, 0);
	zassert_equal(post(push, 0, text_value("away", 10)), 0);
	flow_engine_run(&h.e, 20);
	for (uint8_t f = 0; f < 2; f++) {
		uint16_t base = f == 0 ? 0 : h.e.img.node_end[0];
		int32_t want = f == 0 ? FLOW_STATE_USER + 1 : FLOW_STATE_USER;

		for (uint16_t n = base; n < h.e.img.node_end[f]; n++) {
			const struct flow_cell *out = &h.e.img.cell[h.e.img.node[n].out_cell];

			if (h.e.img.node[n].type == FLOW_N_SRC_PUSH) {
				zassert_equal(out->v, want);
			}
		}
	}
	/* a name that only one flow knows, and one that nobody knows */
	zassert_equal(post(push, 0, text_value("lunch", 30)), 0);
	flow_engine_run(&h.e, 40);
	zassert_equal(out_of(FLOW_N_SRC_PUSH)->v, FLOW_STATE_USER);
	zassert_equal(h.e.img.cell[h.e.img.node[h.e.img.node_end[0]].out_cell].v,
		      FLOW_STATE_UNKNOWN);

	/* value and text of one poll are one input: the state never shows a value without its text
	 */
	v[0] = num_value(1, 50);
	v[1] = text_value("away", 50);
	zassert_equal(flow_engine_post(&h.e, poll, both, 2), 0);
	flow_engine_run(&h.e, 60);
	zassert_equal(out_of(FLOW_N_SRC_POLL)[4].v, FLOW_STATE_USER + 1);
	zassert_equal(out_of(FLOW_N_SRC_POLL)[2].v, 1);
	zassert_equal(out_of(FLOW_N_LATEST)->v, FLOW_STATE_USER + 1);
	/* a value alone names no state */
	zassert_equal(flow_engine_post(&h.e, poll, both, 1), 0);
	flow_engine_run(&h.e, 80);
	zassert_equal(out_of(FLOW_N_SRC_POLL)[4].v, FLOW_STATE_UNKNOWN);
	zassert_mem_equal(h.e.img.text[0], "away", 5);
	/* all or nothing */
	v[1].type = FLOW_T_NUMBER;
	v[0].num = 99;
	zassert_equal(flow_engine_post(&h.e, poll, both, 2), -EINVAL);
	flow_engine_run(&h.e, 100);
	zassert_equal(out_of(FLOW_N_SRC_POLL)[0].v, 1);
}

ZTEST(flow_engine, test_latest_takes_the_newer_value)
{
	harness_init();
	load1(0, FLOW(POLL("a") "," POLL("b") "," NODE("l", "latest", ""),
		      WIRE("a.value", "l.a") "," WIRE("b.value", "l.b")));
	zassert_false(out_of(FLOW_N_LATEST)->flags & FLOW_CELL_VALID);
	(void)post(source_of(FLOW_N_SRC_POLL, 1), 0, num_value(2, 0xFFFFFFF0U));
	flow_engine_run(&h.e, 20);
	zassert_equal(out_of(FLOW_N_LATEST)->v, 2, "one valid input is enough");
	(void)post(source_of(FLOW_N_SRC_POLL, 0), 0, num_value(1, 0xFFFFFFF0U));
	flow_engine_run(&h.e, 40);
	zassert_equal(out_of(FLOW_N_LATEST)->v, 1, "the same time picks a");
	(void)post(source_of(FLOW_N_SRC_POLL, 1), 0, num_value(3, 5));
	flow_engine_run(&h.e, 60);
	zassert_equal(out_of(FLOW_N_LATEST)->v, 3, "5 is later, past the end of the clock");
	zassert_equal(out_of(FLOW_N_LATEST)->produced_ms, 5);
}

/* ---- events (T3, T40) ---- */

ZTEST(flow_engine, test_latch_and_order_of_effects)
{
	const char *flow =
	    FLOW(NODE("a", "src.manual", "") "," NODE("b", "src.manual", "") "," NODE(
		     "l", "latch",
		     "") "," NODE("g", "fx.gradient",
				  "\"zone\":\"ring\",\"priority\":1,\"stops\":[\"red\","
				  "\"blue\"]") "," NODE("o", "fx.off",
							"\"zone\":\"ring\",\"priority\":2"),
		 WIRE("a.out", "l.set") "," WIRE("b.out", "l.reset") "," WIRE(
		     "l.out", "g.enable") "," WIRE("a.out", "o.trigger"));
	uint16_t a;
	uint16_t b;

	harness_init();
	load1(0, flow);
	a = source_of(FLOW_N_SRC_MANUAL, 0);
	b = source_of(FLOW_N_SRC_MANUAL, 1);
	h.n_seen = 0;
	(void)post(a, 0, event_value(1));
	flow_engine_run(&h.e, 20);
	zassert_equal(out_of(FLOW_N_LATCH)->v, 1);
	zassert_equal(h.n_seen, 2);
	/* reset after set: the gradient runs again and moves behind fx.off, with its last input */
	h.n_seen = 0;
	(void)post(a, 0, event_value(30));
	(void)post(b, 0, event_value(31));
	flow_engine_run(&h.e, 40);
	zassert_equal(out_of(FLOW_N_LATCH)->v, 0);
	zassert_equal(h.n_seen, 2, "one command per effect node");
	zassert_equal(h.seen[0].type, FLOW_N_FX_OFF);
	zassert_equal(h.seen[1].type, FLOW_N_FX_GRADIENT);
	zassert_equal(h.seen[1].in[0].v, 0);
	/* both in one event: reset wins */
	load1(0, FLOW(NODE("a", "src.manual", "") "," NODE("l", "latch", ""),
		      WIRE("a.out", "l.set") "," WIRE("a.out", "l.reset")));
	(void)post(source_of(FLOW_N_SRC_MANUAL, 0), 0, event_value(9));
	flow_engine_run(&h.e, 60);
	zassert_equal(out_of(FLOW_N_LATCH)->v, 0);
	zassert_equal(out_of(FLOW_N_LATCH)->produced_ms, 9);
}

/* Both inputs in one pass, the reset with a newer time through another input. */
ZTEST(flow_engine, test_latch_time_of_two_events)
{
	harness_init();
	load1(0, FLOW(PUSH "," POLL("q") "," NODE("o", "or", "") "," NODE("e", "edge", "") "," NODE(
			  "f", "edge", "") "," NODE("l", "latch", ""),
		      WIRE("p.level", "e.in") "," WIRE("p.level", "o.a") "," WIRE(
			  "q.value",
			  "o.b") "," WIRE("o.out", "f.in") "," WIRE("e.out",
								    "l.set") "," WIRE("f.out",
										      "l.reset")));
	zassert_equal(post(source_of(FLOW_N_SRC_POLL, 0), 0, num_value(0, 90)), 0);
	flow_engine_run(&h.e, 100);
	zassert_equal(post(source_of(FLOW_N_SRC_PUSH, 0), 1, num_value(1, 80)), 0);
	flow_engine_run(&h.e, 120);
	zassert_equal(out_of(FLOW_N_LATCH)->v, 0);
	zassert_equal(out_of(FLOW_N_LATCH)->produced_ms, 90);
}

/* ---- time (T3, T18, T40): each case also over the end of the clock ---- */

static const uint32_t starts[] = {0U, 0xFFFFFFFFU - 150U};

#define TIMED(node, type)                                                                          \
	FLOW(PUSH "," NODE("t", type, node) "," NODE(                                              \
		 "r", "scale",                                                                     \
		 "\"in_min\":0,\"in_max\":1000") "," NODE("f", "fx.level",                         \
							  "\"priority\":1,\"colour\":\"red\""),    \
	     WIRE("p.level", "t.in") "," WIRE("t.out", "r.in") "," WIRE("r.out", "f.level"))

static void level(uint32_t ms, int32_t v)
{
	zassert_equal(post(source_of(FLOW_N_SRC_PUSH, 0), 1, num_value(v, ms)), 0);
}

ZTEST(flow_engine, test_delay)
{
	for (size_t i = 0; i < ARRAY_SIZE(starts); i++) {
		uint32_t t0 = starts[i];

		harness_init();
		load1(t0, TIMED("\"delay_ms\":100", "delay"));
		level(t0, 1);
		flow_engine_run(&h.e, t0);
		flow_engine_run(&h.e, t0 + 99);
		zassert_equal(h.n_seen, 0, "a value that waits wakes nobody");
		level(t0 + 99, 2);
		flow_engine_run(&h.e, t0 + 99);
		flow_engine_run(&h.e, t0 + 198);
		zassert_equal(h.n_seen, 0, "the new value has its own time");
		flow_engine_run(&h.e, t0 + 199);
		zassert_equal(h.n_seen, 1);
		zassert_equal(h.seen[0].in[0].v, 2);
		zassert_equal(h.seen[0].in[0].produced_ms, t0 + 199, "the time of the emission");
		flow_engine_run(&h.e, t0 + 400);
		zassert_equal(h.n_seen, 1);
	}
}

ZTEST(flow_engine, test_two_delays_in_a_chain_lose_nothing)
{
	harness_init();
	load1(
	    0,
	    FLOW(PUSH "," NODE("a", "delay", "\"delay_ms\":20") "," NODE(
		     "b", "delay", "\"delay_ms\":20") "," NODE("f", "fx.level",
							       "\"priority\":1,\"colour\":\"red\""),
		 WIRE("p.level", "a.in") "," WIRE("a.out", "b.in") "," WIRE("b.out", "f.level")));
	level(0, 1);
	flow_engine_run(&h.e, 0);
	level(1, 2);
	/* at 20 the first value goes from a to b; a is due again at 40, together with b */
	flow_engine_run(&h.e, 20);
	zassert_equal(h.n_seen, 0);
	for (uint32_t ms = 40; ms <= 100; ms += 20) {
		flow_engine_run(&h.e, ms);
	}
	zassert_equal(h.n_seen, 1, "the value 1 was replaced before it left a");
	h.n_seen = 0;
	level(100, 3);
	flow_engine_run(&h.e, 100);
	flow_engine_run(&h.e, 120); /* a emits 3; b holds it until 140 */
	level(121, 4);
	flow_engine_run(&h.e, 121); /* a holds 4 until 141 */
	flow_engine_run(&h.e, 141); /* both are due: b emits 3, then takes 4 */
	flow_engine_run(&h.e, 161);
	zassert_equal(h.n_seen, 2);
	zassert_equal(h.seen[0].in[0].v, 3);
	zassert_equal(h.seen[1].in[0].v, 4);
}

ZTEST(flow_engine, test_debounce)
{
	for (size_t i = 0; i < ARRAY_SIZE(starts); i++) {
		uint32_t t0 = starts[i];

		harness_init();
		load1(t0, TIMED("\"stable_ms\":100", "debounce"));
		level(t0, 1);
		flow_engine_run(&h.e, t0);
		level(t0 + 60, 1);
		flow_engine_run(&h.e, t0 + 60);
		flow_engine_run(&h.e, t0 + 100);
		zassert_equal(h.n_seen, 1, "an equal repeat does not restart the time");
		level(t0 + 120, 2);
		flow_engine_run(&h.e, t0 + 120);
		level(t0 + 200, 1);
		flow_engine_run(&h.e, t0 + 200);
		flow_engine_run(&h.e, t0 + 300);
		zassert_equal(h.n_seen, 1, "back at the value that was emitted");
		level(t0 + 320, 0);
		flow_engine_run(&h.e, t0 + 320);
		flow_engine_run(&h.e, t0 + 419);
		zassert_equal(h.n_seen, 1);
		flow_engine_run(&h.e, t0 + 420);
		zassert_equal(h.n_seen, 2);
		zassert_equal(h.seen[1].in[0].v, 0);
	}
}

/* Events: every event restarts the time of debounce, and one comes out. Colours keep "none". */
ZTEST(flow_engine, test_debounce_of_events_and_colours)
{
	harness_init();
	load1(0, FLOW(PUSH "," NODE("t", "debounce", "\"stable_ms\":50") "," NODE(
			  "o", "fx.off", "\"zone\":\"ring\",\"priority\":2"),
		      WIRE("p.heartbeat", "t.in") "," WIRE("t.out", "o.trigger")));
	for (uint32_t round = 0; round < 2; round++) {
		uint32_t t0 = 1000 * round;

		(void)post(source_of(FLOW_N_SRC_PUSH, 0), 2, event_value(t0));
		flow_engine_run(&h.e, t0);
		(void)post(source_of(FLOW_N_SRC_PUSH, 0), 2, event_value(t0 + 40));
		flow_engine_run(&h.e, t0 + 40);
		flow_engine_run(&h.e, t0 + 89);
		zassert_equal(h.n_seen, round);
		flow_engine_run(&h.e, t0 + 90);
		zassert_equal(h.n_seen, round + 1);
	}
	h.n_seen = 0;
	load1(
	    0,
	    FLOW(
		PUSH
		"," NODE("m", "map_colour", "\"rows\":[[\"success\",\"off\"],[\"failure\",\"none\"]]") "," NODE(
		    "t", "debounce", "\"stable_ms\":10") "," SOLID("s"),
		WIRE("p.state", "m.in") "," WIRE("m.out", "t.in") "," WIRE("t.out", "s.colour")));
	flow_engine_run(&h.e, 10);
	zassert_equal(h.n_seen, 1);
	zassert_true(h.seen[0].in[0].flags & FLOW_CELL_NONE);
	/* black is not "none", though both have the value 0 */
	(void)post(source_of(FLOW_N_SRC_PUSH, 0), 0, state_value(FLOW_STATE_SUCCESS, 20));
	flow_engine_run(&h.e, 20);
	flow_engine_run(&h.e, 30);
	zassert_equal(h.n_seen, 2);
	zassert_false(h.seen[1].in[0].flags & FLOW_CELL_NONE);
}

ZTEST(flow_engine, test_stale_node)
{
	for (size_t i = 0; i < ARRAY_SIZE(starts); i++) {
		uint32_t t0 = starts[i];

		harness_init();
		load1(t0, TIMED("\"after_ms\":100", "stale"));
		zassert_equal(h.n_seen, 1, "false from the start");
		flow_engine_run(&h.e, t0 + 99);
		zassert_equal(out_of(FLOW_N_STALE)->v, 0);
		flow_engine_run(&h.e, t0 + 100);
		zassert_equal(out_of(FLOW_N_STALE)->v, 1);
		zassert_equal(h.n_seen, 2);
		flow_engine_run(&h.e, t0 + 5000);
		zassert_equal(h.n_seen, 2, "once");
		level(t0 + 5001, 1);
		flow_engine_run(&h.e, t0 + 5020);
		zassert_equal(out_of(FLOW_N_STALE)->v, 0);
		flow_engine_run(&h.e, t0 + 5119);
		zassert_equal(out_of(FLOW_N_STALE)->v, 0);
		flow_engine_run(&h.e, t0 + 5120);
		zassert_equal(out_of(FLOW_N_STALE)->v, 1);
	}
}

#define TICK(once)                                                                                 \
	FLOW(NODE("t", "src.timer", "\"interval_ms\":1000,\"once\":" once) "," NODE(               \
		 "o", "fx.off", "\"zone\":\"ring\",\"priority\":2"),                               \
	     WIRE("t.out", "o.trigger"))

ZTEST(flow_engine, test_timer)
{
	for (size_t i = 0; i < ARRAY_SIZE(starts); i++) {
		uint32_t t0 = starts[i];

		harness_init();
		load1(t0, TICK("false"));
		flow_engine_run(&h.e, t0 + 999);
		zassert_equal(h.n_seen, 0);
		flow_engine_run(&h.e, t0 + 1000);
		zassert_equal(h.n_seen, 1);
		zassert_equal(h.seen[0].in[0].produced_ms, t0 + 1000);
		/* late by more than one interval: once, and the beat is kept */
		flow_engine_run(&h.e, t0 + 4500);
		zassert_equal(h.n_seen, 2);
		flow_engine_run(&h.e, t0 + 4999);
		zassert_equal(h.n_seen, 2);
		flow_engine_run(&h.e, t0 + 5000);
		flow_engine_run(&h.e, t0 + 5999);
		zassert_equal(h.n_seen, 3);
		harness_init();
		load1(t0, TICK("true"));
		flow_engine_run(&h.e, t0 + 1000);
		flow_engine_run(&h.e, t0 + 2000);
		flow_engine_run(&h.e, t0 + 90000);
		zassert_equal(h.n_seen, 1);
	}
}

/* ---- inbox (T15, SW-020) ---- */

ZTEST(flow_engine, test_wrong_posts)
{
	uint16_t push;
	uint16_t poll;
	uint16_t jenkins;
	uint16_t manual;
	struct flow_value long_text = text_value("", 0);

	memset(long_text.text, 'a', sizeof(long_text.text));
	harness_init();
	load1(0, FLOW(PUSH "," POLL("q") "," NODE(
			  "j", "src.jenkins",
			  "\"url\":\"http://a\",\"interval_ms\":10000") "," NODE("m", "src.manual",
										 ""),
		      ""));
	push = source_of(FLOW_N_SRC_PUSH, 0);
	poll = source_of(FLOW_N_SRC_POLL, 0);
	jenkins = source_of(FLOW_N_SRC_JENKINS, 0);
	manual = source_of(FLOW_N_SRC_MANUAL, 0);
	const struct {
		uint16_t id;
		uint8_t port;
		struct flow_value v;
	} bad[] = {
	    {push, 0, num_value(1, 0)},
	    {push, 0, state_value(FLOW_STATE_USER, 0)}, /* a user state goes by its name */
	    {push, 0, state_value(-1, 0)},
	    {push, 0, long_text},
	    {push, 1, state_value(1, 0)},
	    {push, 2, num_value(1, 0)},
	    {push, 3, num_value(1, 0)},
	    {poll, 0, text_value("a", 0)},
	    {poll, 1, num_value(1, 0)},
	    {poll, 1, long_text},
	    {poll, 2, num_value(1, 0)}, /* the engine sets ok, error and state */
	    {poll, 3, event_value(0)},
	    {poll, 4, state_value(1, 0)},
	    {jenkins, 0, num_value(1, 0)},
	    {jenkins, 1, event_value(0)},
	    {jenkins, 1, state_value(1, 0)},
	    {manual, 0, num_value(1, 0)},
	    {manual, 1, event_value(0)},
	};

	for (size_t i = 0; i < ARRAY_SIZE(bad); i++) {
		zassert_equal(post(bad[i].id, bad[i].port, bad[i].v), -EINVAL, "%u",
			      (unsigned int)i);
	}
	zassert_equal(post(jenkins, 0, text_value("success", 1)), 0);
	zassert_equal(post(push, 0, state_value(FLOW_STATE_SUCCESS, 1)), 0);
	flow_engine_run(&h.e, 20);
	zassert_equal(out_of(FLOW_N_SRC_JENKINS)->v, FLOW_STATE_SUCCESS);
	zassert_equal(out_of(FLOW_N_SRC_PUSH)->v, FLOW_STATE_SUCCESS);
	/* a push and a manual source have no error */
	flow_engine_post_error(&h.e, push);
	flow_engine_post_error(&h.e, manual);
	zassert_equal(h.e.ring_len, 0);
}

ZTEST(flow_engine, test_a_state_is_coalesced_and_the_newest_wins)
{
	uint16_t push;

	harness_init();
	load1(0, SHOW);
	push = source_of(FLOW_N_SRC_PUSH, 0);
	h.n_seen = 0;
	/* a storm of 1000 posts in one tick */
	for (int i = 0; i < 1000; i++) {
		zassert_equal(
		    post(push, 0,
			 state_value(i == 999 ? FLOW_STATE_FAILURE : FLOW_STATE_SUCCESS, 5)),
		    0);
	}
	zassert_equal(post(push, 1, num_value(3, 5)), 0);
	flow_engine_run(&h.e, 20);
	zassert_equal(h.n_seen, 1, "one pass, no stale green");
	zassert_equal(h.seen[0].in[0].v, 0xFF0000);
	zassert_equal(out_of(FLOW_N_SRC_PUSH)[1].v, 3, "the other port is not overwritten");
	zassert_equal(status().posts_coalesced, 999);
	zassert_false(status().fault);
}

ZTEST(flow_engine, test_rate_of_events)
{
	uint16_t push;
	uint16_t manual;

	harness_init();
	load1(0, FLOW(PUSH "," NODE("m", "src.manual", ""), ""));
	push = source_of(FLOW_N_SRC_PUSH, 0);
	manual = source_of(FLOW_N_SRC_MANUAL, 0);
	for (int i = 0; i < 10; i++) {
		zassert_equal(post(push, 2, event_value(0xFFFFFFF0U)), 0);
	}
	zassert_equal(post(push, 2, event_value(0xFFFFFFF0U + 999U)), -EAGAIN);
	zassert_equal(post(manual, 0, event_value(5)), 0);
	zassert_equal(post(manual, 0, event_value(5)), 0);
	zassert_equal(post(manual, 0, event_value(1004)), -EAGAIN);
	zassert_equal(status().posts_coalesced, 2);
	flow_engine_run(&h.e, 20);
	zassert_equal(post(push, 2, event_value(0xFFFFFFF0U + 1000U)), 0);
	zassert_equal(post(manual, 0, event_value(1005)), 0);
	zassert_false(status().fault);
}

/* One call with an event over the rate: the code of the event, and the state is taken. */
ZTEST(flow_engine, test_one_call_with_a_dropped_event)
{
	struct flow_value beat = event_value(1);
	struct flow_value state = state_value(FLOW_STATE_FAILURE, 1);
	struct flow_post many[12];

	harness_init();
	load1(0, SHOW);
	for (size_t i = 0; i < 11; i++) {
		many[i] = (struct flow_post){2, &beat};
	}
	many[11] = (struct flow_post){0, &state};
	zassert_equal(flow_engine_post(&h.e, source_of(FLOW_N_SRC_PUSH, 0), many, 12), -EAGAIN);
	flow_engine_run(&h.e, 20);
	zassert_equal(out_of(FLOW_N_SRC_PUSH)->v, FLOW_STATE_FAILURE);
}

ZTEST(flow_engine, test_a_full_queue_faults_the_flows_of_the_source)
{
	static const char *const three[] = {
	    SHOW, FLOW(NODE("m", "src.manual", ""), ""),
	    FLOW(PUSH "," POLL("q") "," MAP "," SOLID("s"),
		 WIRE("q.state", "m.in") "," WIRE("m.out", "s.colour"))};
	uint16_t push;

	harness_init();
	harness_load(0, three, 3);
	push = source_of(FLOW_N_SRC_PUSH, 0);
	h.n_seen = 0;
	for (uint32_t i = 0; i < CONFIG_LUMNAL_FLOW_QUEUE; i++) {
		zassert_equal(post(push, 2, event_value(1000U * i)), 0);
	}
	zassert_equal(post(push, 0, state_value(FLOW_STATE_SUCCESS, 1)), 0);
	zassert_false(status().fault);
	zassert_equal(post(push, 2, event_value(900000)), -ENOSPC);
	/* the fault shows at once, before the next run */
	zassert_true(status().fault);
	zassert_equal(status().faulted_flows, 0x5);
	zassert_equal(status().overruns, 1);
	flow_engine_run(&h.e, 20);
	zassert_equal(h.n_seen, 0, "a faulted flow shows no success");
	/* the flow with the manual source goes on, and the queue has room again */
	zassert_equal(post(source_of(FLOW_N_SRC_MANUAL, 0), 0, event_value(30)), 0);
	flow_engine_run(&h.e, 40);
	zassert_true(out_of(FLOW_N_SRC_MANUAL)->flags & FLOW_CELL_VALID);
	/* a failed poll into a full queue is not silent either */
	harness_load(60, three, 3);
	zassert_false(status().fault, "a load clears the fault");
	for (uint32_t i = 0; i <= CONFIG_LUMNAL_FLOW_QUEUE; i++) {
		flow_engine_post_error(&h.e, source_of(FLOW_N_SRC_POLL, 0));
	}
	zassert_equal(status().faulted_flows, 0x4);
	flow_engine_run(&h.e, 80);
	flow_engine_run(&h.e, 100);
	zassert_equal(status().faulted_flows, 0x4);
}

/* ---- source errors and staleness (T38, T42) ---- */

ZTEST(flow_engine, test_source_error)
{
	const char *flow = FLOW(
	    POLL("q") "," NODE("j", "src.jenkins",
			       "\"url\":\"http://a\",\"interval_ms\":10000") "," MAP "," SOLID("s"),
	    WIRE("j.state", "m.in") "," WIRE("m.out", "s.colour"));
	uint16_t poll;
	uint16_t jenkins;
	struct flow_value good = text_value("success", 1);
	const struct flow_post one = {1, &good};

	harness_init();
	load1(0, flow);
	poll = source_of(FLOW_N_SRC_POLL, 0);
	jenkins = source_of(FLOW_N_SRC_JENKINS, 0);
	(void)flow_engine_post(&h.e, poll, &one, 1);
	(void)post(jenkins, 0, state_value(FLOW_STATE_SUCCESS, 1));
	flow_engine_run(&h.e, 20);
	for (uint32_t i = 1; i <= 4; i++) {
		bool failed = i >= 3;

		h.n_seen = 0;
		flow_engine_post_error(&h.e, poll);
		flow_engine_post_error(&h.e, jenkins);
		flow_engine_run(&h.e, 20 + 20 * i);
		zassert_equal(out_of(FLOW_N_SRC_POLL)[2].v, 0, "ok is false after one error");
		zassert_equal(out_of(FLOW_N_SRC_POLL)[3].produced_ms, 20 + 20 * i);
		zassert_equal(out_of(FLOW_N_SRC_POLL)[4].v,
			      failed ? FLOW_STATE_UNKNOWN : FLOW_STATE_SUCCESS);
		zassert_equal(status().src_error, failed);
		zassert_equal(h.n_seen, failed ? 1 : 0);
		zassert_true(!failed || h.seen[0].in[0].v == 0xFFFFFF, "the old state is gone");
	}
	/* a value and then three errors in one tick: the value does not come back */
	(void)post(jenkins, 0, state_value(FLOW_STATE_SUCCESS, 200));
	(void)flow_engine_post(&h.e, poll, &one, 1);
	for (int i = 0; i < 3; i++) {
		flow_engine_post_error(&h.e, jenkins);
		flow_engine_post_error(&h.e, poll);
	}
	flow_engine_run(&h.e, 200);
	zassert_equal(out_of(FLOW_N_SRC_JENKINS)->v, FLOW_STATE_UNKNOWN);
	zassert_equal(out_of(FLOW_N_SRC_POLL)[4].v, FLOW_STATE_UNKNOWN);
	zassert_equal(out_of(FLOW_N_SRC_POLL)[2].v, 0);
	zassert_true(status().src_error);
	/* the next good value ends the error */
	(void)post(jenkins, 0, state_value(FLOW_STATE_FAILURE, 230));
	(void)flow_engine_post(&h.e, poll, &one, 1);
	zassert_false(status().src_error);
	flow_engine_run(&h.e, 240);
	zassert_equal(out_of(FLOW_N_SRC_JENKINS)->v, FLOW_STATE_FAILURE);
	zassert_equal(out_of(FLOW_N_SRC_POLL)[2].v, 1);
	zassert_equal(out_of(FLOW_N_SRC_POLL)[4].v, FLOW_STATE_SUCCESS);
}

ZTEST(flow_engine, test_source_stale)
{
#define SLOW NODE("q", "src.poll", "\"url\":\"http://a\",\"interval_ms\":200000")
	for (size_t i = 0; i < ARRAY_SIZE(starts); i++) {
		uint32_t t0 = starts[i];

		harness_init();
		load1(t0, SHOW);
		flow_engine_run(&h.e, t0 + 299999);
		zassert_false(status().src_stale);
		flow_engine_run(&h.e, t0 + 300000);
		zassert_true(status().src_stale);
		/* it stays, also when the difference of the clock starts at 0 again */
		flow_engine_run(&h.e, t0 + 20);
		zassert_true(status().src_stale);
		zassert_equal(post(source_of(FLOW_N_SRC_PUSH, 0), 2, event_value(t0)), 0);
		flow_engine_run(&h.e, t0 + 300020);
		zassert_false(status().src_stale, "a heartbeat is enough");
		flow_engine_run(&h.e, t0 + 600019);
		zassert_false(status().src_stale);
		flow_engine_run(&h.e, t0 + 600020);
		zassert_true(status().src_stale);

		/* a poll: three intervals when that is longer; an error counts as a sign of life */
		load1(t0, FLOW(SLOW, ""));
		flow_engine_run(&h.e, t0 + 599999);
		zassert_false(status().src_stale);
		flow_engine_run(&h.e, t0 + 600000);
		zassert_true(status().src_stale);
		flow_engine_post_error(&h.e, source_of(FLOW_N_SRC_POLL, 0));
		flow_engine_run(&h.e, t0 + 600020);
		zassert_false(status().src_stale);

		/* a push node in a set with a poll that works (owner answer of 2026-12-19) */
		load1(t0, FLOW(PUSH "," POLL("q"), ""));
		zassert_equal(post(source_of(FLOW_N_SRC_POLL, 0), 0, num_value(1, t0)), 0);
		flow_engine_run(&h.e, t0 + 299999);
		zassert_false(status().src_stale);
		zassert_equal(post(source_of(FLOW_N_SRC_POLL, 0), 0, num_value(1, t0)), 0);
		flow_engine_run(&h.e, t0 + 300000);
		zassert_true(status().src_stale);

		/* nothing that can be stale */
		load1(t0, FLOW(NODE("m", "src.manual", ""), ""));
		flow_engine_run(&h.e, t0 + 2000000000U);
		zassert_false(status().src_stale);
	}
}

/* ---- cost (T21, SW-015) ---- */

ZTEST(flow_engine, test_a_pass_over_its_budget_faults_its_flow)
{
	static const char *const two[] = {SHOW, SHOW};

	harness_init();
	harness_load(0, two, 2);
	/* the clock is read at the start and after each pass */
	h.step_us[1] = CONFIG_LUMNAL_FLOW_EVENT_BUDGET_US;
	h.step_us[2] = CONFIG_LUMNAL_FLOW_EVENT_BUDGET_US + 1;
	h.reads = 0;
	h.n_seen = 0;
	zassert_equal(post(source_of(FLOW_N_SRC_PUSH, 0), 0, state_value(FLOW_STATE_SUCCESS, 1)),
		      0);
	flow_engine_run(&h.e, 20);
	zassert_equal(h.reads, 3);
	zassert_equal(status().faulted_flows, 0x2, "at the budget passes, over it faults");
	zassert_equal(h.n_seen, 1, "the command of the faulted flow is dropped");
	zassert_equal(h.seen[0].node, 2);
	/* only the other flow goes on */
	h.reads = 8;
	zassert_equal(post(source_of(FLOW_N_SRC_PUSH, 0), 0, state_value(FLOW_STATE_FAILURE, 21)),
		      0);
	flow_engine_run(&h.e, 40);
	zassert_equal(h.n_seen, 2);
	zassert_equal(status().faulted_flows, 0x2);
	harness_load(60, two, 2);
	zassert_false(status().fault);
}

ZTEST(flow_engine, test_a_tick_over_its_budget_faults_the_flow_with_the_most_time)
{
	static const char *const two[] = {SHOW, SHOW};
	uint16_t push;

	BUILD_ASSERT((2 * 700 + 2 * 1800 == 5000) && (CONFIG_LUMNAL_FLOW_TICK_BUDGET_US == 5000));
	for (uint32_t over = 0; over < 2; over++) {
		harness_init();
		harness_load(0, two, 2);
		push = source_of(FLOW_N_SRC_PUSH, 0);
		/* an event and a value: flow 0, 1, 0, 1 */
		h.step_us[1] = 700;
		h.step_us[2] = 1800;
		h.step_us[3] = 700;
		h.step_us[4] = 1800 + over;
		h.reads = 0;
		h.n_seen = 0;
		zassert_equal(post(push, 2, event_value(1)), 0);
		zassert_equal(post(push, 0, state_value(FLOW_STATE_SUCCESS, 1)), 0);
		flow_engine_run(&h.e, 20);
		zassert_equal(status().faulted_flows, over == 0 ? 0 : 0x2);
		zassert_equal(h.n_seen, 2 - over);
	}
	/* the first flow is the one, also when it has a timer only */
	static const char *const timers[] = {TICK("false"), SHOW};

	harness_init();
	harness_load(0, timers, 2);
	h.step_us[1] = 5001;
	h.reads = 0;
	flow_engine_run(&h.e, 1000);
	zassert_equal(status().faulted_flows, 0x1);
	zassert_equal(h.n_seen, 1, "only the first frame of the second flow");
	h.reads = 8;
	flow_engine_run(&h.e, 2000);
	zassert_equal(h.reads, 9, "a faulted flow has no timer pass");
}

/* A set at the limits of nodes and flows loads and runs (SW-015). */
ZTEST(flow_engine, test_largest_set)
{
	harness_init();
	flow_engine_load_begin(&h.e, 0);
	for (int f = 0; f < CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX; f++) {
		size_t at = (size_t)snprintf(
		    text, sizeof(text), "{\"schema\":\"lumnal.flow/1\",\"name\":\"t\",\"nodes\":[");
		int nodes = CONFIG_LUMNAL_FLOW_NODES_MAX / CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX;

		for (int n = 0; n < nodes; n++) {
			at += (size_t)snprintf(&text[at], sizeof(text) - at,
					       n == 0 ? POLL("n%d") : "," PUSH_N, n);
		}
		(void)snprintf(&text[at], sizeof(text) - at, "],\"wires\":[]}");
		zassert_equal(flow_parse_ok(text, &doc, &err), 0, "%s", flow_err_name(err.code));
		zassert_equal(flow_engine_load_add(&h.e, &doc, &err), 0);
	}
	zassert_equal(flow_engine_load_commit(&h.e), 0);
	zassert_equal(h.e.img.n_nodes, CONFIG_LUMNAL_FLOW_NODES_MAX);
	zassert_equal(h.e.img.n_cells, FLOW_CELLS_MAX, "no cell is over");
	zassert_equal(post(source_of(FLOW_N_SRC_PUSH, 0), 1, num_value(5, 1)), 0);
	flow_engine_run(&h.e, 20);
	zassert_false(status().fault);
	TC_PRINT("struct flow_engine: %u bytes\n", (unsigned int)sizeof(struct flow_engine));
}

ZTEST_SUITE(flow_engine, NULL, NULL, NULL, NULL, NULL);
