/* SPDX-License-Identifier: Apache-2.0 */
/* The engine with the real effects, for the suites that look at frames. */
#ifndef FLOW_LIGHT_H
#define FLOW_LIGHT_H

#include <stdio.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "flow/flow_fx.h"
#include "flow/flow_parse.h"

static struct flow_engine engine;
static struct flow_fx fx;
static struct flow_frame frame; /* the last rendered one */
static bool lit;

static void light_run(void *user, const struct flow_activation *act, uint32_t now_ms)
{
	ARG_UNUSED(user);
	flow_fx_run(&fx, act, now_ms);
}
static void light_stop(void *user)
{
	ARG_UNUSED(user);
	flow_fx_stop_all(&fx);
}
static uint32_t light_cost(void *user)
{
	ARG_UNUSED(user);
	return 0;
}

static inline void light_load_text(const char *text, size_t len, uint32_t now_ms)
{
	static const struct flow_fx_port port = {light_run, light_stop};
	static const struct flow_engine_config cfg = {.cost_us = light_cost, .fx = &port};
	static struct flow_doc doc;
	static struct flow_error err;

	zassert_equal(flow_parse(text, len, &doc, &err), 0, "%s: %s", flow_err_name(err.code),
		      text);
	zassert_equal(flow_validate(&doc, &err), 0, "%s: %s", flow_err_name(err.code), text);
	flow_fx_init(&fx);
	zassert_equal(flow_engine_init(&engine, &cfg), 0);
	flow_engine_load_begin(&engine, now_ms);
	zassert_equal(flow_engine_load_add(&engine, &doc, &err), 0);
	zassert_equal(flow_engine_load_commit(&engine), 0);
	lit = flow_fx_render(&fx, now_ms, &frame);
}

static inline void light_at(uint32_t now_ms)
{
	flow_engine_run(&engine, now_ms);
	lit = flow_fx_render(&fx, now_ms, &frame);
}

/* The nth source of a kind. */
static inline void light_post(uint8_t kind, unsigned int nth, uint8_t port, struct flow_value v)
{
	const struct flow_post one = {port, &v};
	struct flow_source_info info;

	for (uint8_t i = 0; i < FLOW_SOURCES_MAX; i++) {
		if (flow_engine_source_info(&engine, i, &info) == 0 && info.kind == kind &&
		    nth-- == 0) {
			zassert_equal(flow_engine_post(&engine, info.id, &one, 1), 0);
			return;
		}
	}
	zassert_unreachable("no such source");
}
static inline void light_state(uint8_t kind, const char *name, uint32_t now_ms)
{
	struct flow_value v = {.type = FLOW_T_TEXT, .produced_ms = now_ms};

	(void)snprintf(v.text, sizeof(v.text), "%s", name);
	light_post(kind, 0, 0, v);
}
static inline void light_number(uint8_t kind, uint8_t port, int32_t num, uint32_t now_ms)
{
	light_post(kind, 0, port,
		   (struct flow_value){.type = FLOW_T_NUMBER, .produced_ms = now_ms, .num = num});
}
static inline uint32_t led_hex(const struct led_rgb *c)
{
	return ((uint32_t)c->r << 16) | ((uint32_t)c->g << 8) | c->b;
}

#endif /* FLOW_LIGHT_H */
