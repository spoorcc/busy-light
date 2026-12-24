/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The preset flows on the real engine (plan 30 T9, TC-359, engine level only). The test sees which
 * effect node has which colour. The frames on the LEDs need flow_fx, which does not exist yet.
 */
#include <stdio.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "flow/flow_engine.h"
#include "flow/flow_parse.h"
#include "flow/flow_presets.h"

#define NONE (-1)

static struct flow_engine e;
static struct flow_doc doc;
static struct flow_error err;
/* the last command of each effect node: its colour or level, NONE when it shows nothing */
static struct {
	uint8_t type;
	int32_t shown;
} fx[CONFIG_LUMNAL_FLOW_NODES_MAX];
static char shown[256];

static void run(void *user, const struct flow_activation *act, uint32_t now_ms)
{
	const struct flow_rt_node *node = &act->img->node[act->node];

	ARG_UNUSED(user);
	ARG_UNUSED(now_ms);
	fx[act->node].type = node->type;
	fx[act->node].shown = (act->in[0].flags & FLOW_CELL_NONE) != 0U ? NONE : act->in[0].v;
}
static void stop_all(void *user)
{
	ARG_UNUSED(user);
	memset(fx, 0, sizeof(fx));
}
static uint32_t cost(void *user)
{
	ARG_UNUSED(user);
	return 0;
}

static void load(const char *name)
{
	static const struct flow_fx_port port = {run, stop_all};
	static const struct flow_engine_config cfg = {.cost_us = cost, .fx = &port};

	for (size_t i = 0; i < flow_presets_count; i++) {
		if (strcmp(flow_presets[i].name, name) == 0) {
			zassert_equal(
			    flow_parse(flow_presets[i].text, flow_presets[i].len, &doc, &err), 0,
			    "%s", flow_err_name(err.code));
			zassert_equal(flow_validate(&doc, &err), 0, "%s", flow_err_name(err.code));
			zassert_equal(flow_engine_init(&e, &cfg), 0);
			flow_engine_load_begin(&e, 0);
			zassert_equal(flow_engine_load_add(&e, &doc, &err), 0);
			zassert_equal(flow_engine_load_commit(&e), 0);
			return;
		}
	}
	zassert_unreachable("no preset %s", name);
}

/* "solid 00ff00 blink ff0000": what the effects show, in the order of the nodes. */
static const char *effects(void)
{
	size_t at = 0;

	shown[0] = '\0';
	for (size_t n = 0; n < ARRAY_SIZE(fx); n++) {
		if (fx[n].type == FLOW_N_FX_LEVEL) {
			at += (size_t)snprintf(&shown[at], sizeof(shown) - at, "%slevel %d",
					       at > 0 ? " " : "", fx[n].shown);
		} else if (fx[n].type != 0 && fx[n].shown != NONE) {
			at += (size_t)snprintf(&shown[at], sizeof(shown) - at, "%s%s %06x",
					       at > 0 ? " " : "", &flow_desc(fx[n].type)->name[3],
					       (unsigned int)fx[n].shown);
		} else {
			/* nothing to see */
		}
	}
	return shown;
}

static void post(uint8_t kind, uint8_t port, struct flow_value v, uint32_t now)
{
	const struct flow_post one = {port, &v};
	struct flow_source_info info;

	for (uint8_t i = 0; i < FLOW_SOURCES_MAX; i++) {
		if (flow_engine_source_info(&e, i, &info) == 0 && info.kind == kind) {
			zassert_equal(flow_engine_post(&e, info.id, &one, 1), 0);
			flow_engine_run(&e, now);
			return;
		}
	}
	zassert_unreachable("no source");
}
static void state(uint8_t kind, const char *name, uint32_t now)
{
	struct flow_value v = {.type = FLOW_T_TEXT, .produced_ms = now};

	(void)snprintf(v.text, sizeof(v.text), "%s", name);
	post(kind, 0, v, now);
}

ZTEST(flow_presets, test_every_preset_starts_with_unknown)
{
	zassert_equal(flow_presets_count, 5);
	for (size_t i = 0; i < flow_presets_count; i++) {
		load(flow_presets[i].name);
		zassert_str_equal(effects(), "solid 333333", "%s", flow_presets[i].name);
	}
}

/* SYS-061 and annex 11a. */
ZTEST(flow_presets, test_one_appearance_for_each_state)
{
	static const char *const want[][2] = {
	    {"building", "rotate 0000ff"},    {"success", "solid 00ff00"},
	    {"unstable", "solid ffd000"},     {"failure", "blink ff0000"},
	    {"aborted", "solid a000ff"},      {"unknown", "solid 333333"},
	    {"no-such-state", "solid 333333"}};

	for (int preset = 0; preset < 2; preset++) {
		load(preset == 0 ? "default-status" : "jenkins-build");
		for (size_t i = 0; i < ARRAY_SIZE(want); i++) {
			state(preset == 0 ? FLOW_N_SRC_PUSH : FLOW_N_SRC_JENKINS, want[i][0],
			      1000U * i);
			zassert_str_equal(effects(), want[i][1], "%s", want[i][0]);
		}
	}
}

ZTEST(flow_presets, test_level_gauge)
{
	static const int32_t want[][2] = {{0, 0},      {25, 250},   {50, 500},
					  {100, 1000}, {130, 1000}, {-5, 0}};
	char text[48];

	load("level-gauge");
	for (size_t i = 0; i < ARRAY_SIZE(want); i++) {
		struct flow_value v = {.type = FLOW_T_NUMBER, .num = want[i][0]};

		post(FLOW_N_SRC_PUSH, 1, v, 1000U * i);
		(void)snprintf(text, sizeof(text), "level %d", want[i][1]);
		zassert_not_null(strstr(effects(), text), "%d: %s", want[i][0], effects());
	}
}

ZTEST(flow_presets, test_blink_on_failure)
{
	load("blink-on-failure");
	state(FLOW_N_SRC_PUSH, "success", 20000);
	zassert_str_equal(effects(), "solid 00ff00");
	state(FLOW_N_SRC_PUSH, "failure", 30000);
	zassert_str_equal(effects(), "blink ff0000");
	/* the same state again does not restart the ten seconds */
	state(FLOW_N_SRC_PUSH, "failure", 35000);
	flow_engine_run(&e, 39999);
	zassert_str_equal(effects(), "blink ff0000");
	flow_engine_run(&e, 40000);
	zassert_str_equal(effects(), "blink ff0000 solid ff0000",
			  "the blink itself ends by its count");
	state(FLOW_N_SRC_PUSH, "building", 41000);
	zassert_str_equal(effects(), "solid 0000ff");
	/* a new failure soon after blinks again */
	state(FLOW_N_SRC_PUSH, "failure", 42000);
	zassert_str_equal(effects(), "blink ff0000");
	flow_engine_run(&e, 52000);
	zassert_str_equal(effects(), "blink ff0000 solid ff0000");
}

ZTEST(flow_presets, test_meeting_and_build)
{
	load("meeting-and-build");
	state(FLOW_N_SRC_PUSH, "meeting", 100);
	zassert_str_equal(effects(), "solid ff0000");
	state(FLOW_N_SRC_JENKINS, "failure", 200);
	zassert_not_null(strstr(effects(), "pulse ff6000"));
	zassert_not_null(strstr(effects(), "solid ff0000"), "still there, below the build");
	state(FLOW_N_SRC_JENKINS, "success", 300);
	state(FLOW_N_SRC_PUSH, "free", 400);
	zassert_str_equal(effects(), "solid 00ff00");
}

ZTEST_SUITE(flow_presets, NULL, NULL, NULL, NULL, NULL);
