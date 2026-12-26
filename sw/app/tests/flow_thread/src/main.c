/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The flow thread with the real engine, mux and limiter, and with presets of this test: one of them
 * is broken (plan 30 T28, T35; SYS-058, SYS-062). Push events of the network: plan 36 N3a, SYS-040.
 * Time is the simulated clock of native_sim.
 */
#include <errno.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/ztest.h>

#include "flow/flow_presets.h"
#include "flow/flow_validate.h"
#include "flow_thread.h"
#include "led_driver_stub.h"
#include "power_cap_zephyr.h"

#define HEAD "{\"schema\":\"lumnal.flow/1\",\"name\":\"t\",\"nodes\":["
#define SOLID                                                                                      \
	"{\"id\":\"m\",\"type\":\"map_colour\",\"params\":{\"rows\":[[\"unknown\",\"#333333\"],"   \
	"[\"success\",\"green\"]]}},{\"id\":\"f\",\"type\":\"fx.solid\",\"params\":{\"zone\":"     \
	"\"ring\",\"priority\":1}}],\"wires\":[[\"s.state\",\"m.in\"],[\"m.out\",\"f.colour\"]]}"
#define PUSH HEAD "{\"id\":\"s\",\"type\":\"src.push\"}," SOLID
#define JENKINS                                                                                    \
	HEAD "{\"id\":\"s\",\"type\":\"src.jenkins\",\"params\":{\"url\":\"http://a\","            \
	     "\"interval_ms\":10000}}," SOLID
#define BAD_WIRE HEAD "{\"id\":\"s\",\"type\":\"src.push\"}],\"wires\":[[\"s.x\",\"s.y\"]]}"

#define OWN_STATE                                                                                  \
	"{\"schema\":\"lumnal.flow/1\",\"name\":\"t\",\"states\":[\"meeting\"],\"nodes\":["        \
	"{\"id\":\"s\",\"type\":\"src.push\"}," SOLID
#define LEVEL                                                                                      \
	HEAD                                                                                       \
	    "{\"id\":\"s\",\"type\":\"src.push\"},{\"id\":\"l\",\"type\":\"fx.level\",\"params\":" \
	    "{\"priority\":1,\"colour\":\"green\",\"background\":\"off\"}}],"                      \
	    "\"wires\":[[\"s.level\",\"l.level\"]]}"

#define PRESET(name, text)                                                                         \
	{                                                                                          \
		name, text, sizeof(text) - 1U                                                      \
	}
#define TWO_JENKINS                                                                                \
	HEAD                                                                                       \
	    "{\"id\":\"s\",\"type\":\"src.jenkins\",\"params\":{\"url\":\"http://a\","             \
	    "\"interval_ms\":60000}},{\"id\":\"s2\",\"type\":\"src.jenkins\",\"params\":{"         \
	    "\"url\":\"http://b\",\"interval_ms\":20000}},{\"id\":\"m2\",\"type\":\"map_colour\"," \
	    "\"params\":{\"rows\":[[\"success\",\"blue\"]]}},{\"id\":\"f2\",\"type\":\"fx."        \
	    "solid\","                                                                             \
	    "\"params\":{\"zone\":\"arc_b\",\"priority\":1}},"                                     \
	    "{\"id\":\"m\",\"type\":\"map_colour\",\"params\":{\"rows\":[[\"unknown\",\"#"         \
	    "333333\"],"                                                                           \
	    "[\"success\",\"green\"]]}},{\"id\":\"f\",\"type\":\"fx.solid\",\"params\":{\"zone\":" \
	    "\"arc_a\",\"priority\":1}}],\"wires\":[[\"s.state\",\"m.in\"],[\"m.out\",\"f."        \
	    "colour\"],"                                                                           \
	    "[\"s2.state\",\"m2.in\"],[\"m2.out\",\"f2.colour\"]]}"

const struct flow_preset flow_presets[] = {
    PRESET("default-status", PUSH),    PRESET("jenkins", JENKINS),     PRESET("no-json", "{"),
    PRESET("bad-wire", BAD_WIRE),      PRESET("own-state", OWN_STATE), PRESET("level", LEVEL),
    PRESET("two-jenkins", TWO_JENKINS)};
const size_t flow_presets_count = ARRAY_SIZE(flow_presets);

static uint32_t load_ms; /* the time that a load takes */
int __real_flow_validate(struct flow_doc *doc, struct flow_error *err);
int __wrap_flow_validate(struct flow_doc *doc, struct flow_error *err)
{
	if (load_ms > 0U) {
		k_msleep((int32_t)load_ms);
	}
	return __real_flow_validate(doc, err);
}

static struct led_out_ctx out;
static struct led_rgb held[FLOW_LEDS], reference[FLOW_LEDS], sent[FLOW_LEDS];

static uint32_t budget(void *user)
{
	ARG_UNUSED(user);
	return 4000000U; /* no limit */
}
struct led_out_ctx *power_cap_zephyr_led_out(void) { return &out; }

static void main_loop(uint32_t ms)
{
	for (uint32_t t = 0; t < ms; t += 20) {
		flow_thread_show(NULL, k_uptime_get_32());
		k_msleep(20);
	}
}
/* The same, and exact: a sleep ends at a tick, so many of them take longer than their sum. */
static void main_loop_until(int64_t end_ms)
{
	while (k_uptime_get() < end_ms) {
		main_loop(20);
	}
}
static uint32_t first_led(void)
{
	const struct led_rgb *c = &led_stub.last[0];

	return ((uint32_t)c->r << 16) | ((uint32_t)c->g << 8) | c->b;
}
static int state(uint8_t kind, const char *name)
{
	struct flow_value v = {.type = FLOW_T_TEXT, .produced_ms = k_uptime_get_32()};

	strcpy(v.text, name);
	return flow_thread_post(kind, 0, &v);
}
static void choose(const char *preset)
{
	zassert_equal(flow_thread_select(preset), 0);
	main_loop(100);
	zassert_str_equal(flow_thread_preset(), preset);
}

static void *setup(void)
{
	static const struct led_out_config cfg = {{14400, 14400, 14400}, 1200, FLOW_LEDS};

	zassert_equal(led_out_init(&out, &cfg, budget, NULL, held, reference, sent), 0);
	zassert_str_equal(flow_thread_preset(), "");
	zassert_equal(flow_thread_init(), 0);
	zassert_equal(flow_thread_start("no-such-flow"), 0);
	/* the main loop is faster than the thread: dark, not the idle light */
	flow_thread_show(NULL, k_uptime_get_32());
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FLOW);
	zassert_equal(led_stub.last[32].r, 0);
	main_loop(100);
	zassert_equal(first_led(), 0x333333, "the first colour is unknown");
	return NULL;
}
static void before(void *unused)
{
	ARG_UNUSED(unused);
	choose("default-status");
	main_loop(1200); /* no change is left in the window of the flash limit */
}

ZTEST(flow_thread, test_values)
{
	zassert_equal(state(FLOW_N_SRC_PUSH, "success"), 0);
	main_loop(60);
	zassert_equal(first_led(), 0x00FF00);
	zassert_equal(state(FLOW_N_SRC_JENKINS, "success"), -ENOENT);
	zassert_equal(flow_thread_select("nothing"), -ENOENT);
	zassert_str_equal(flow_thread_preset(), "default-status");
}

/* SYS-017, SYS-015: the button, the brightness and the Wi-Fi together. */
ZTEST(flow_thread, test_the_device)
{
	zassert_equal(state(FLOW_N_SRC_PUSH, "success"), 0);
	main_loop(60);
	zassert_true(flow_thread_light_on());
	flow_thread_light(false);
	main_loop(1200);
	zassert_equal(first_led(), 0U);
	zassert_false(flow_thread_light_on());
	flow_thread_light(true);
	flow_thread_max(50U);
	main_loop(1200);
	zassert_equal(first_led(), 0x008000);
	flow_thread_max(0U);
	zassert_equal(flow_thread_max_percent(), 10U);
	flow_thread_max(200U);
	zassert_equal(flow_thread_max_percent(), 100U);
	flow_thread_pattern_wifi(DP_READY);
	main_loop(1200);
	zassert_equal(first_led(), 0xFFFFFF);
	flow_thread_pattern_button(DP_RESET); /* the button goes first */
	main_loop(1200);
	zassert_equal(first_led(), 0xFF0000);
	flow_thread_pattern_button(DP_NONE);
	main_loop(1200);
	zassert_equal(first_led(), 0xFFFFFF);
	flow_thread_pattern_wifi(DP_NONE);
	main_loop(1200);
	zassert_equal(first_led(), 0x00FF00);
}

ZTEST(flow_thread, test_source_error)
{
	choose("jenkins");
	for (int i = 0; i < 3; i++) {
		zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FLOW);
		zassert_equal(flow_thread_post(FLOW_N_SRC_JENKINS, 0, NULL), 0);
		main_loop(60);
	}
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_ERROR);
	zassert_equal(state(FLOW_N_SRC_JENKINS, "success"), 0);
	main_loop(60);
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FLOW);
}

/* A flow that does not load shows the fault, and not the last colour. */
ZTEST(flow_thread, test_load_failure)
{
	static const char *const broken[] = {"no-json", "bad-wire"};

	for (size_t i = 0; i < ARRAY_SIZE(broken); i++) {
		zassert_equal(state(FLOW_N_SRC_PUSH, "success"), 0);
		main_loop(60);
		choose(broken[i]);
		zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FAULT);
		zassert_true(led_stub.last[0].r > 0 && led_stub.last[0].g == 0);
		zassert_equal(state(FLOW_N_SRC_PUSH, "success"), -ENOENT);
		choose("default-status");
		zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FLOW);
	}
}

static void find_flow(const struct k_thread *thread, void *to)
{
	if (strcmp(k_thread_name_get((k_tid_t)thread), "flow") == 0) {
		*(k_tid_t *)to = (k_tid_t)thread;
	}
}

ZTEST(flow_thread, test_a_thread_that_stops)
{
	k_tid_t flow = NULL;

	k_thread_foreach(find_flow, &flow);
	zassert_not_null(flow);
	zassert_equal(state(FLOW_N_SRC_PUSH, "success"), 0);
	main_loop(100);
	k_thread_suspend(flow);
	main_loop(140);
	zassert_equal(first_led(), 0x00FF00);
	main_loop(120);
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FAULT);
	k_thread_resume(flow);
	main_loop(60);
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FLOW);
}

/* ---- events of the network ---- */

static int push_state(const char *name)
{
	struct push_event e = {.kind = PUSH_STATE};

	strcpy(e.state, name);
	return flow_thread_push(&e);
}
static int push_level(int32_t level)
{
	const struct push_event e = {.kind = PUSH_LEVEL, .level = level};

	return flow_thread_push(&e);
}
static int heartbeat(void)
{
	const struct push_event e = {.kind = PUSH_HEARTBEAT};

	return flow_thread_push(&e);
}

ZTEST(flow_thread, test_push_states)
{
	zassert_ok(push_state("success"));
	main_loop(60);
	zassert_equal(first_led(), 0x00FF00);
	zassert_equal(push_state("meeting"), -EINVAL, "a state of another flow");
	zassert_equal(push_state("Success"), -EINVAL);
	main_loop(60);
	zassert_equal(first_led(), 0x00FF00, "a refused state changes nothing");
	zassert_ok(push_state("unknown"));
	main_loop(60);
	zassert_equal(first_led(), 0x333333);
	choose("own-state");
	zassert_ok(push_state("meeting"));
	zassert_ok(push_state("failure"), "a built-in state");
}

ZTEST(flow_thread, test_push_levels)
{
	choose("level");
	zassert_ok(push_level(0));
	main_loop(60);
	zassert_equal(led_stub.last[0].g, 0);
	zassert_ok(push_level(1000));
	main_loop(60);
	for (size_t i = 0; i < 32; i++) {
		zassert_equal(led_stub.last[i].g, 255, "LED %zu: %u", i, led_stub.last[i].g);
	}
}

ZTEST(flow_thread, test_push_without_an_input)
{
	choose("jenkins");
	zassert_equal(push_state("success"), -ENOENT);
	zassert_equal(push_state("nothing"), -ENOENT, "before the check of the state");
	zassert_equal(heartbeat(), -ENOENT);
}

ZTEST(flow_thread, test_push_during_a_load)
{
	zassert_ok(push_state("success"));
	main_loop(60);
	zassert_ok(flow_thread_select("own-state"));
	zassert_equal(push_state("success"), -EAGAIN, "the change waits");
	load_ms = 100U;
	main_loop(60);
	zassert_equal(push_state("success"), -EAGAIN, "the load runs");
	zassert_equal(state(FLOW_N_SRC_PUSH, "success"), -EAGAIN);
	load_ms = 0U;
	main_loop(100);
	zassert_str_equal(flow_thread_preset(), "own-state");
	zassert_ok(push_state("meeting"));
}

ZTEST(flow_thread, test_push_heartbeats)
{
	k_tid_t flow = NULL;

	/* the 11th in one second is over the rate of the engine, but it is a sign of life */
	for (int i = 0; i < 11; i++) {
		zassert_ok(heartbeat());
	}
	main_loop(1200);
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FLOW);
	/* a full queue: the sender gets no error, and the light shows the fault */
	k_thread_foreach(find_flow, &flow);
	k_thread_suspend(flow);
	for (int i = 0; i < 20; i++) {
		zassert_ok(heartbeat());
		if (i == 9) {
			k_msleep(1000);
		}
	}
	k_thread_resume(flow);
	main_loop(100);
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FAULT);
	zassert_ok(push_state("success"), "a flow with a fault");
	main_loop(60);
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FAULT);
}

ZTEST(flow_thread, test_push_is_a_sign_of_life)
{
	int64_t start = k_uptime_get();

	zassert_ok(push_state("success"));
	main_loop_until(start + 299000);
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FLOW);
	start = k_uptime_get();
	zassert_ok(heartbeat());
	main_loop_until(start + 299000);
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FLOW);
	main_loop_until(start + 301000);
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_STALE, "SYS-033: 5 min");
	zassert_ok(push_state("success"));
	main_loop(1200);
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FLOW);
}

/* ---- the poll of Jenkins (plan 38 M7) ---- */

ZTEST(flow_thread, test_poll_without_a_node)
{
	uint32_t load = 0U;

	zassert_equal(flow_thread_poll(&load), 0U);
	zassert_equal(flow_thread_poll_result("success", 0U), -ENOENT);
	zassert_equal(flow_thread_poll_result(NULL, 0U), -ENOENT);
	zassert_equal(flow_thread_poll_failed(), -ENOENT);
	main_loop(60);
	zassert_equal(first_led(), 0x333333);
}

ZTEST(flow_thread, test_poll_gives_a_state_to_two_nodes)
{
	uint32_t before_load = 0U;
	uint32_t load = 0U;

	(void)flow_thread_poll(&before_load);
	choose("two-jenkins");
	zassert_equal(flow_thread_poll(&load), 20000U, "the shortest interval");
	zassert_equal(load, before_load + 1U);
	zassert_ok(flow_thread_poll_result("success", k_uptime_get_32()));
	main_loop(60);
	zassert_equal(first_led(), 0x00FF00);
	zassert_equal(led_stub.last[20].b, 255U);
	zassert_equal(flow_thread_poll(&load), 20000U);
	zassert_equal(load, before_load + 1U, "a result is not a load");
}

ZTEST(flow_thread, test_poll_failures)
{
	choose("two-jenkins");
	zassert_ok(flow_thread_poll_result("success", k_uptime_get_32()));
	for (int i = 0; i < 3; i++) {
		main_loop(60);
		zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FLOW, "failure %d", i);
		zassert_ok(flow_thread_poll_result(NULL, k_uptime_get_32()));
	}
	main_loop(60);
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_ERROR, "SYS-010: the third one");
	zassert_ok(flow_thread_poll_result("unknown", k_uptime_get_32()));
	main_loop(60);
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_FLOW);
	zassert_ok(flow_thread_poll_failed());
	main_loop(60);
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_ERROR, "at once");
}

ZTEST(flow_thread, test_poll_during_a_load)
{
	uint32_t load = 0U;
	uint32_t after = 0U;

	choose("jenkins");
	zassert_equal(flow_thread_poll(&load), 10000U);
	zassert_ok(flow_thread_select("two-jenkins"));
	zassert_equal(flow_thread_poll_result("success", 0U), -EAGAIN, "the change waits");
	load_ms = 100U;
	main_loop(60);
	zassert_equal(flow_thread_poll(&after), 0U, "the load runs");
	zassert_equal(after, load);
	zassert_equal(flow_thread_poll_result(NULL, 0U), -EAGAIN);
	zassert_equal(flow_thread_poll_failed(), -EAGAIN);
	load_ms = 0U;
	main_loop(100);
	zassert_equal(flow_thread_poll(&after), 20000U);
	zassert_equal(after, load + 1U);
	zassert_ok(flow_thread_poll_failed());
	main_loop(60);
	zassert_equal(flow_thread_mux()->rank, FRAME_MUX_ERROR, "directly after a load");
}

ZTEST_SUITE(flow_thread, NULL, setup, before, NULL, NULL);
