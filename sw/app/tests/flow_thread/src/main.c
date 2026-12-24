/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The flow thread with the real engine, mux and limiter, and with presets of this test: one of them
 * is broken (plan 30 T28, T35; SYS-058, SYS-062). Time is the simulated clock of native_sim.
 */
#include <errno.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/ztest.h>

#include "flow/flow_presets.h"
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

#define PRESET(name, text)                                                                         \
	{                                                                                          \
		name, text, sizeof(text) - 1U                                                      \
	}
const struct flow_preset flow_presets[] = {PRESET("default-status", PUSH),
					   PRESET("jenkins", JENKINS), PRESET("no-json", "{"),
					   PRESET("bad-wire", BAD_WIRE)};
const size_t flow_presets_count = ARRAY_SIZE(flow_presets);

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

ZTEST_SUITE(flow_thread, NULL, setup, before, NULL, NULL);
