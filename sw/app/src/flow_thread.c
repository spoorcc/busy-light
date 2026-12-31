/* SPDX-License-Identifier: Apache-2.0 */
/* The flow thread, see flow_thread.h. */
#include "flow_thread.h"

#include <errno.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/atomic.h>

#include "flow/flow_fx.h"
#include "flow/flow_parse.h"
#include "flow/flow_presets.h"
#include "power_cap_zephyr.h"

LOG_MODULE_REGISTER(flow, LOG_LEVEL_INF);

#define LOCK_WAIT K_MSEC(5) /* of the main loop, which feeds the watchdog */
#define NO_PRESET (-1)

/* SW-015: everything that stays in RAM. The document buffer of the loader is not part of it. */
BUILD_ASSERT((sizeof(struct flow_engine) + sizeof(struct flow_fx) + sizeof(struct frame_mux) +
	      sizeof(struct frame_mux_flow) + CONFIG_LUMNAL_FLOW_STACK) <=
		 CONFIG_LUMNAL_FLOW_RAM_MAX,
	     "SW-015: RAM budget of the flows");
BUILD_ASSERT(CONFIG_LUMNAL_LED_COUNT == FLOW_LEDS, "the effects know 36 LEDs");

static K_MUTEX_DEFINE(lock); /* the inbox of the engine, published, loading */
static K_THREAD_STACK_DEFINE(stack, CONFIG_LUMNAL_FLOW_STACK);
static struct k_thread thread;

/* the flow thread */
static struct flow_engine engine;
static struct flow_fx fx;

/* Under the lock. Until the first block of the flow thread the LEDs stay dark, not idle. */
static struct frame_mux_flow published = {.lit = true};

static atomic_t heartbeat;
static atomic_t loading;
static atomic_t loads; /* that are complete */
static atomic_t wanted = ATOMIC_INIT(NO_PRESET);
static atomic_t running = ATOMIC_INIT(NO_PRESET);

/* the main loop */
static struct frame_mux mux;

/* ---- the flow thread ---- */

static uint32_t cost_us(void *user)
{
	k_thread_runtime_stats_t stats;

	ARG_UNUSED(user);
	if (k_thread_runtime_stats_get(k_current_get(), &stats) != 0) {
		return 0U;
	}
	return (uint32_t)k_cyc_to_us_floor64(stats.execution_cycles);
}

static void take_lock(void *user)
{
	ARG_UNUSED(user);
	(void)k_mutex_lock(&lock, K_FOREVER);
}
static void give_lock(void *user)
{
	ARG_UNUSED(user);
	(void)k_mutex_unlock(&lock);
}

static void fx_run(void *user, const struct flow_activation *act, uint32_t now_ms)
{
	flow_fx_run(user, act, now_ms);
}
static void fx_stop_all(void *user) { flow_fx_stop_all(user); }

/* The preset that a person asked for, or NO_PRESET. From then on `loading` is set. One lock section
 * for both: a push must not see the old flow between them. The lock also makes sure that no post is
 * on its way in the engine when a load starts. */
static atomic_val_t take_wanted(void)
{
	atomic_val_t next;

	take_lock(NULL);
	next = atomic_set(&wanted, NO_PRESET);
	if (next != NO_PRESET) {
		atomic_set(&loading, 1);
	}
	give_lock(NULL);
	return next;
}

static void end_loading(void)
{
	take_lock(NULL);
	atomic_set(&loading, 0);
	(void)atomic_inc(&loads);
	give_lock(NULL);
	(void)atomic_inc(&heartbeat); /* a long load is over */
}

static void load(const struct flow_preset *preset)
{
	static struct flow_doc doc; /* 5 KiB; only the flow thread */
	struct flow_error err = {0};
	int rc;

	flow_engine_load_begin(&engine, k_uptime_get_32());
	rc = flow_parse(preset->text, preset->len, &doc, &err);
	rc = (rc == 0) ? flow_validate(&doc, &err) : rc;
	rc = (rc == 0) ? flow_engine_load_add(&engine, &doc, &err) : rc;
	rc = (rc == 0) ? flow_engine_load_commit(&engine) : rc;
	if (rc == 0) {
		LOG_INF("flow %s", preset->name);
	} else {
		flow_engine_note_load_failure(&engine);
		LOG_ERR("flow %s: %d %s", preset->name, rc, flow_err_name(err.code));
	}
	end_loading();
}

static void publish(uint32_t now_ms)
{
	static struct frame_mux_flow next; /* only the flow thread */
	struct flow_status status;

	next.lit = flow_fx_render(&fx, now_ms, &next.frame);
	flow_engine_status(&engine, &status);
	next.fault = status.fault || status.load_failed;
	next.src_error = status.src_error;
	next.src_stale = status.src_stale;
	take_lock(NULL);
	published = next;
	give_lock(NULL);
	(void)atomic_inc(&heartbeat);
}

/* GCOVR_EXCL_START: the loop never returns; the simulation tests run it (sim_tests) */
static void run(void *a, void *b, void *c)
{
	ARG_UNUSED(a);
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	for (;;) {
		atomic_val_t next = take_wanted();

		if (next != NO_PRESET) {
			load(&flow_presets[next]);
			atomic_set(&running, next);
		}
		flow_engine_run(&engine, k_uptime_get_32());
		publish(k_uptime_get_32());
		k_msleep((int32_t)FLOW_TICK_MS);
	}
}
/* GCOVR_EXCL_STOP */

/* ---- from any thread ---- */

int flow_thread_select(const char *preset)
{
	for (size_t i = 0U; i < flow_presets_count; i++) {
		if (strcmp(flow_presets[i].name, preset) == 0) {
			atomic_set(&wanted, (atomic_val_t)i);
			return 0;
		}
	}
	return -ENOENT;
}

const char *flow_thread_preset(void)
{
	atomic_val_t i = atomic_get(&running);

	return (i == NO_PRESET) ? "" : flow_presets[i].name;
}

static int post_locked(uint8_t kind, uint8_t port, const struct flow_value *value)
{
	const struct flow_post one = {port, value};
	struct flow_source_info info;

	if (atomic_get(&loading) != 0) {
		return -EAGAIN;
	}
	for (uint8_t i = 0U; i < (uint8_t)FLOW_SOURCES_MAX; i++) {
		if ((flow_engine_source_info(&engine, i, &info) != 0) || (info.kind != kind)) {
			continue;
		}
		if (value == NULL) {
			flow_engine_post_error(&engine, info.id);
			return 0;
		}
		return flow_engine_post(&engine, info.id, &one, 1U);
	}
	return -ENOENT;
}

/* The engine takes the same lock again: a Zephyr mutex permits that. */
int flow_thread_post(uint8_t kind, uint8_t port, const struct flow_value *value)
{
	int rc;

	take_lock(NULL);
	rc = post_locked(kind, port, value);
	give_lock(NULL);
	return rc;
}

static bool knows_state(uint8_t flows, const char *name)
{
	bool known = strcmp(name, "unknown") == 0;

	for (uint8_t i = 0U; (i < (uint8_t)CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX) && !known; i++) {
		known = ((flows & BIT(i)) != 0U) &&
			(flow_image_state_id(&engine.img, i, name) != (int32_t)FLOW_STATE_UNKNOWN);
	}
	return known;
}

static int push_locked(const struct push_event *event)
{
	struct flow_value value = {.produced_ms = k_uptime_get_32()};
	struct flow_post one = {.value = &value};
	struct flow_source_info info;
	uint8_t i = 0U;
	int rc;

	if ((atomic_get(&loading) != 0) || (atomic_get(&wanted) != NO_PRESET)) {
		return -EAGAIN;
	}
	while ((flow_engine_source_info(&engine, i, &info) != 0) ||
	       (info.kind != (uint8_t)FLOW_N_SRC_PUSH)) {
		i++;
		if (i == (uint8_t)FLOW_SOURCES_MAX) {
			return -ENOENT;
		}
	}
	if (event->kind == PUSH_STATE) {
		if (!knows_state(info.flows, event->state)) {
			return -EINVAL;
		}
		value.type = FLOW_T_TEXT;
		(void)memcpy(value.text, event->state, sizeof(value.text));
	} else if (event->kind == PUSH_LEVEL) {
		one.port = 1U;
		value.type = FLOW_T_NUMBER;
		value.num = event->level;
	} else {
		one.port = 2U;
		value.type = FLOW_T_EVENT;
	}
	rc = flow_engine_post(&engine, info.id, &one, 1U);
	/* Too many heartbeats (-EAGAIN): the sign of life arrived. A full queue (-ENOSPC): the
	 * engine shows its fault. The sender can do nothing about either. */
	return ((rc == -EAGAIN) || (rc == -ENOSPC)) ? 0 : rc;
}

int flow_thread_push(const struct push_event *event)
{
	int rc;

	take_lock(NULL);
	rc = push_locked(event);
	give_lock(NULL);
	return rc;
}

uint32_t flow_thread_poll(uint32_t *load)
{
	struct flow_source_info info;
	uint32_t shortest = 0U;

	take_lock(NULL);
	*load = (uint32_t)atomic_get(&loads);
	for (uint8_t i = 0U; (i < (uint8_t)FLOW_SOURCES_MAX) && (atomic_get(&loading) == 0); i++) {
		if ((flow_engine_source_info(&engine, i, &info) == 0) &&
		    (info.kind == (uint8_t)FLOW_N_SRC_JENKINS) &&
		    ((shortest == 0U) || (info.interval_ms < shortest))) {
			shortest = info.interval_ms;
		}
	}
	give_lock(NULL);
	return shortest;
}

/* value NULL: `failures` failures. */
static int poll_post(const struct flow_value *value, uint32_t failures)
{
	const struct flow_post one = {.value = value};
	struct flow_source_info info;
	int rc = -ENOENT;

	take_lock(NULL);
	if ((atomic_get(&loading) != 0) || (atomic_get(&wanted) != NO_PRESET)) {
		give_lock(NULL);
		return -EAGAIN;
	}
	for (uint8_t i = 0U; i < (uint8_t)FLOW_SOURCES_MAX; i++) {
		if ((flow_engine_source_info(&engine, i, &info) != 0) ||
		    (info.kind != (uint8_t)FLOW_N_SRC_JENKINS)) {
			continue;
		}
		rc = 0;
		for (uint32_t n = 0U; n < failures; n++) {
			flow_engine_post_error(&engine, info.id);
		}
		if (value != NULL) {
			/* only a full queue can fail, and then the engine shows its fault */
			(void)flow_engine_post(&engine, info.id, &one, 1U);
		}
	}
	give_lock(NULL);
	return rc;
}

int flow_thread_poll_result(const char *state, uint32_t start_ms)
{
	struct flow_value value = {.type = FLOW_T_TEXT, .produced_ms = start_ms};

	if (state == NULL) {
		return poll_post(NULL, 1U);
	}
	(void)strncpy(value.text, state, FLOW_TEXT_MAX);
	return poll_post(&value, 0U);
}

int flow_thread_poll_failed(void) { return poll_post(NULL, FLOW_ERRORS_MAX); }

/* ---- the main loop ---- */

#if defined(CONFIG_LUMNAL_SIM_PANEL)
static struct flow_frame test_frame;
static bool test_on;

void flow_thread_test_frame(const struct led_rgb *frame)
{
	test_on = frame != NULL;
	if (test_on) {
		(void)memcpy(test_frame.led, frame, sizeof(test_frame.led));
	}
}
#endif

static atomic_t pattern_wifi = ATOMIC_INIT(DP_NONE);
static atomic_t pattern_button = ATOMIC_INIT(DP_NONE);
static atomic_t light_off;
static bool update; /* only the main loop */
static atomic_t max_percent = ATOMIC_INIT(100);

void flow_thread_pattern_wifi(enum device_pattern p)
{
	(void)atomic_set(&pattern_wifi, (atomic_val_t)p);
}

void flow_thread_pattern_button(enum device_pattern p)
{
	(void)atomic_set(&pattern_button, (atomic_val_t)p);
}

void flow_thread_update(bool on) { update = on; }

bool flow_thread_update_shown(void)
{
	return frame_mux_shows_update(&mux) && led_out_settled(power_cap_zephyr_led_out()) &&
	       (power_cap_level(power_cap_zephyr_ctx()) == POWER_LEVEL_DEFAULT);
}

bool flow_thread_alive(uint32_t now_ms) { return frame_mux_flow_alive(&mux, now_ms); }

void flow_thread_light(bool on) { (void)atomic_set(&light_off, on ? 0 : 1); }
bool flow_thread_light_on(void) { return atomic_get(&light_off) == 0; }

void flow_thread_max(uint8_t percent)
{
	(void)atomic_set(&max_percent, CLAMP(percent, FLOW_MAX_PERCENT_LEAST, 100U));
}
uint8_t flow_thread_max_percent(void) { return (uint8_t)atomic_get(&max_percent); }

static void mux_device(void *user, struct frame_mux_device *to)
{
	enum device_pattern button = (enum device_pattern)atomic_get(&pattern_button);

	ARG_UNUSED(user);
	to->update = update;
	to->off = !flow_thread_light_on();
	to->pattern = (button != DP_NONE) ? button : (enum device_pattern)atomic_get(&pattern_wifi);
	to->max_percent = flow_thread_max_percent();
}

static bool mux_flow(void *user, struct frame_mux_flow *to)
{
	ARG_UNUSED(user);
	if (k_mutex_lock(&lock, LOCK_WAIT) != 0) {
		return false;
	}
	*to = published;
	(void)k_mutex_unlock(&lock);
#if defined(CONFIG_LUMNAL_SIM_PANEL)
	if (test_on) {
		*to = (struct frame_mux_flow){.frame = test_frame, .lit = true};
	}
#endif
	return true;
}

static void mux_health(void *user, struct frame_mux_health *to)
{
	ARG_UNUSED(user);
	to->heartbeat = (uint32_t)atomic_get(&heartbeat);
	to->loading = atomic_get(&loading) != 0;
}

void flow_thread_show(void *user, uint32_t now_ms)
{
	ARG_UNUSED(user);
	frame_mux_step(&mux, now_ms);
}

const struct frame_mux *flow_thread_mux(void) { return &mux; }

int flow_thread_init(void)
{
	static const struct flow_fx_port port = {fx_run, fx_stop_all};
	const struct flow_engine_config cfg = {cost_us, take_lock, give_lock, &port, &fx};
	const struct frame_mux_config mcfg = {power_cap_zephyr_led_out(), mux_device, mux_flow,
					      mux_health, NULL};
	int rc = flow_engine_init(&engine, &cfg);

	published = (struct frame_mux_flow){.lit = true}; /* no thread uses it yet */
	flow_fx_init(&fx);
	return (rc == 0) ? frame_mux_init(&mux, &mcfg) : rc;
}

int flow_thread_start(const char *preset)
{
	int rc = (preset != NULL) ? flow_thread_select(preset) : -ENOENT;

	if ((rc != 0) && (preset != NULL)) {
		LOG_WRN("no flow with the stored name");
	}
	rc = (rc != 0) ? flow_thread_select("default-status") : 0;
	if (rc != 0) {
		return rc;
	}
	(void)k_thread_create(&thread, stack, K_THREAD_STACK_SIZEOF(stack), run, NULL, NULL, NULL,
			      CONFIG_LUMNAL_FLOW_PRIORITY, 0U, K_NO_WAIT);
	(void)k_thread_name_set(&thread, "flow");
	return 0;
}
