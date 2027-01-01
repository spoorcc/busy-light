/* SPDX-License-Identifier: Apache-2.0 */
/* State of the simulation panel, see sim_state.h (plan 32, SYS-037). */
#include "sim_state.h"

#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

#include <zephyr/data/json.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/util.h>

#define N_LED CONFIG_LUMNAL_LED_COUNT
#define RGB_DIGITS 6U
#define SEQ_MAX INT32_MAX

static const struct sim_inputs start_inputs = {
    .cc_ok_1a5 = false, .hold_ok = true, .fault_n = true};

static K_MUTEX_DEFINE(lock);
static struct led_rgb shown[N_LED];
static uint32_t n_sent;
static struct sim_status status;
static struct sim_inputs wanted = {.cc_ok_1a5 = false, .hold_ok = true, .fault_n = true};
static struct led_rgb test_frame[N_LED];
static bool test_pending;
static bool test_on;
static uint32_t test_seq;

struct test_request {
	int32_t led;
	const char *rgb;
};

static const struct json_obj_descr inputs_descr[] = {
    JSON_OBJ_DESCR_PRIM(struct sim_inputs, cc_ok_1a5, JSON_TOK_TRUE),
    JSON_OBJ_DESCR_PRIM(struct sim_inputs, hold_ok, JSON_TOK_TRUE),
    JSON_OBJ_DESCR_PRIM(struct sim_inputs, fault_n, JSON_TOK_TRUE),
    JSON_OBJ_DESCR_PRIM(struct sim_inputs, button, JSON_TOK_TRUE),
};

static const struct json_obj_descr test_descr[] = {
    JSON_OBJ_DESCR_PRIM(struct test_request, led, JSON_TOK_NUMBER),
    JSON_OBJ_DESCR_PRIM(struct test_request, rgb, JSON_TOK_STRING),
};

struct push_request {
	const char *source;
	const char *state;
	int32_t level;
	bool error;
};
enum { PUSH_SOURCE, PUSH_STATE, PUSH_LEVEL, PUSH_ERROR };

static const struct json_obj_descr push_descr[] = {
    JSON_OBJ_DESCR_PRIM(struct push_request, source, JSON_TOK_STRING),
    JSON_OBJ_DESCR_PRIM(struct push_request, state, JSON_TOK_STRING),
    JSON_OBJ_DESCR_PRIM(struct push_request, level, JSON_TOK_NUMBER),
    JSON_OBJ_DESCR_PRIM(struct push_request, error, JSON_TOK_TRUE),
};

struct flow_request {
	const char *preset;
};
static const struct json_obj_descr flow_descr[] = {
    JSON_OBJ_DESCR_PRIM(struct flow_request, preset, JSON_TOK_STRING),
};

void sim_state_reset(void)
{
	(void)k_mutex_lock(&lock, K_FOREVER);
	(void)memset(shown, 0, sizeof(shown));
	(void)memset(&status, 0, sizeof(status));
	n_sent = 0U;
	wanted = start_inputs;
	test_pending = false;
	test_on = false;
	test_seq = 0U;
	(void)k_mutex_unlock(&lock);
}

void sim_state_put_frame(const struct led_rgb *frame, uint16_t n_led)
{
	(void)k_mutex_lock(&lock, K_FOREVER);
	(void)memcpy(shown, frame, MIN((size_t)n_led, ARRAY_SIZE(shown)) * sizeof(shown[0]));
	n_sent++;
	(void)k_mutex_unlock(&lock);
}

void sim_state_put_status(const struct sim_status *st)
{
	(void)k_mutex_lock(&lock, K_FOREVER);
	status = *st;
	(void)k_mutex_unlock(&lock);
}

void sim_state_strong_charger(void)
{
	k_mutex_lock(&lock, K_FOREVER);
	wanted.cc_ok_1a5 = true;
	k_mutex_unlock(&lock);
}

void sim_state_get_inputs(struct sim_inputs *out)
{
	(void)k_mutex_lock(&lock, K_FOREVER);
	*out = wanted;
	(void)k_mutex_unlock(&lock);
}

bool sim_state_take_test(struct led_rgb *frame, uint16_t n_led, uint32_t *seq)
{
	bool taken;

	(void)k_mutex_lock(&lock, K_FOREVER);
	taken = test_pending;
	if (taken) {
		(void)memset(frame, 0, (size_t)n_led * sizeof(*frame));
		(void)memcpy(frame, test_frame,
			     MIN((size_t)n_led, ARRAY_SIZE(test_frame)) * sizeof(*frame));
		*seq = test_seq;
		test_pending = false;
	}
	(void)k_mutex_unlock(&lock);
	return taken;
}

int sim_state_post_inputs(char *json, size_t len)
{
	struct sim_inputs next;
	int64_t found;

	(void)k_mutex_lock(&lock, K_FOREVER);
	next = wanted; /* the parser writes only the given keys */
	found = json_obj_parse(json, len, inputs_descr, ARRAY_SIZE(inputs_descr), &next);
	if (found > 0) {
		wanted = next;
	}
	(void)k_mutex_unlock(&lock);
	return (found > 0) ? 0 : -EINVAL;
}

static int parse_rgb(const char *text, struct led_rgb *out)
{
	uint8_t bytes[3];

	if ((strlen(text) != RGB_DIGITS) ||
	    (hex2bin(text, RGB_DIGITS, bytes, sizeof(bytes)) != sizeof(bytes))) {
		return -EINVAL;
	}
	*out = (struct led_rgb){.r = bytes[0], .g = bytes[1], .b = bytes[2]};
	return 0;
}

int sim_state_post_test(char *json, size_t len)
{
	struct test_request req = {.led = 0, .rgb = NULL};
	struct led_rgb colour;
	int seq;

	if ((json_obj_parse(json, len, test_descr, ARRAY_SIZE(test_descr), &req) !=
	     (int64_t)BIT_MASK(ARRAY_SIZE(test_descr))) ||
	    (req.led < -1) || (req.led >= N_LED) || (parse_rgb(req.rgb, &colour) != 0)) {
		return -EINVAL;
	}
	(void)k_mutex_lock(&lock, K_FOREVER);
	for (int32_t i = 0; i < N_LED; i++) {
		test_frame[i] = ((req.led == -1) || (req.led == i)) ? colour : (struct led_rgb){0};
	}
	test_pending = true;
	test_on = true;
	test_seq = (test_seq < SEQ_MAX) ? (test_seq + 1U) : 1U;
	seq = (int)test_seq;
	(void)k_mutex_unlock(&lock);
	return seq;
}

bool sim_state_test_on(void)
{
	bool on;

	(void)k_mutex_lock(&lock, K_FOREVER);
	on = test_on;
	(void)k_mutex_unlock(&lock);
	return on;
}

void sim_state_end_test(void)
{
	(void)k_mutex_lock(&lock, K_FOREVER);
	test_on = false;
	test_pending = false;
	(void)k_mutex_unlock(&lock);
}

int sim_state_parse_push(char *json, size_t len, struct sim_push *out)
{
	struct push_request req = {0};
	int64_t found = json_obj_parse(json, len, push_descr, ARRAY_SIZE(push_descr), &req);

	if ((found < 0) || ((found & BIT(PUSH_SOURCE)) == 0)) {
		return -EINVAL;
	}
	out->jenkins = strcmp(req.source, "jenkins") == 0;
	if (!out->jenkins && (strcmp(req.source, "push") != 0)) {
		return -EINVAL;
	}
	found &= ~(int64_t)BIT(PUSH_SOURCE);
	if (found == (int64_t)BIT(PUSH_STATE)) {
		int n = snprintf(out->state, sizeof(out->state), "%s", req.state);

		out->kind = SIM_PUSH_STATE;
		return ((n > 0) && ((size_t)n < sizeof(out->state))) ? 0 : -EINVAL;
	}
	if (found == (int64_t)BIT(PUSH_LEVEL)) {
		out->kind = SIM_PUSH_LEVEL;
		out->level = req.level;
		return 0;
	}
	out->kind = SIM_PUSH_ERROR;
	return ((found == (int64_t)BIT(PUSH_ERROR)) && req.error) ? 0 : -EINVAL;
}

int sim_state_parse_flow(char *json, size_t len, const char **name)
{
	struct flow_request req = {0};

	if (json_obj_parse(json, len, flow_descr, ARRAY_SIZE(flow_descr), &req) !=
	    (int64_t)BIT_MASK(ARRAY_SIZE(flow_descr))) {
		return -EINVAL;
	}
	*name = req.preset;
	return 0;
}

/* Adds text at *used; a text that does not fit leaves *used at len. */
static void __printf_like(4, 5) add(char *buf, size_t len, size_t *used, const char *fmt, ...)
{
	va_list args;
	int n;

	va_start(args, fmt);
	n = vsnprintf(&buf[*used], len - *used, fmt, args);
	va_end(args);
	*used = ((n < 0) || ((size_t)n >= (len - *used))) ? len : (*used + (size_t)n);
}

static const char *json_bool(bool value) { return value ? "true" : "false"; }

int sim_state_frame_json(char *buf, size_t len)
{
	size_t used = 0U;

	(void)k_mutex_lock(&lock, K_FOREVER);
	add(buf, len, &used,
	    "{\"n\":%u,\"seq\":%u,\"level\":%u,\"budget_ua\":%u,\"locked\":%s,\"backoff_s\":%u,",
	    n_sent, status.seq, status.level, status.budget_ua, json_bool(status.locked),
	    status.backoff_s);
	add(buf, len, &used, "\"preset\":\"%s\",\"rank\":%u,\"held\":%u,\"store\":%u,\"test\":%s,",
	    (status.preset != NULL) ? status.preset : "", status.rank, status.held, status.store,
	    json_bool(test_on));
	add(buf, len, &used, "\"cc_ok_1a5\":%s,\"hold_ok\":%s,\"fault_n\":%s,\"button\":%s,\"f\":[",
	    json_bool(status.inputs.cc_ok_1a5), json_bool(status.inputs.hold_ok),
	    json_bool(status.inputs.fault_n), json_bool(status.inputs.button));
	for (size_t i = 0U; i < ARRAY_SIZE(shown); i++) {
		add(buf, len, &used, "%s\"%02x%02x%02x\"", (i == 0U) ? "" : ",", shown[i].r,
		    shown[i].g, shown[i].b);
	}
	add(buf, len, &used, "]}");
	(void)k_mutex_unlock(&lock);
	return (used < len) ? (int)used : -ENOMEM;
}
