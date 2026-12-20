/* SPDX-License-Identifier: Apache-2.0 */
/* Application layer of the power cap, see power_cap_app.h (ADR-0041). Requirements SW-005 to SW-011. */
#include "power_cap_app.h"

#include <errno.h>
#include <stddef.h>

static void log_event(const struct power_cap_app *a, enum app_event ev, uint32_t x, uint32_t y)
{
	if (a->p->log != NULL) {
		a->p->log(ev, x, y);
	}
}

static void ops_store_save(void *user, const struct power_cap_store *s)
{
	struct power_cap_app *a = user;

	a->p->state.save(a->p->state.user, s);
}

static void ops_cap_changed(void *user, enum power_level level, uint32_t budget_ua)
{
	struct power_cap_app *a = user;

	log_event(a, APP_EVENT_CAP_CHANGED, (uint32_t)level, budget_ua);
}

static void ops_wdt_feed(void *user)
{
	struct power_cap_app *a = user;

	a->p->device.wdt_feed(a->p->device.user);
}

static uint32_t led_budget(void *user)
{
	struct power_cap_app *a = user;

	return power_cap_budget_ua(&a->pc);
}

/* The edge sink of the adapter: latches only (power_cap_on_edge). */
static void app_on_edge(void *ctx, enum power_edge edge)
{
	struct power_cap_app *a = ctx;

	power_cap_on_edge(&a->pc, edge);
}

int power_cap_app_init(struct power_cap_app *a, const struct power_cap_ports *ports,
		       const struct power_cap_config *cfg, const struct led_out_config *lcfg)
{
	struct power_cap_ops ops;
	struct power_cap_store retained;
	enum power_reset_cause cause;
	bool supply_first;
	int rc;

	if ((a == NULL) || (ports == NULL) || (cfg == NULL) || (lcfg == NULL) ||
	    (lcfg->n_led > POWER_CAP_APP_MAX_LED)) {
		return -EINVAL;
	}
	a->p = ports;
	a->lock_logged = false;
	a->sink.ctx = a;
	a->sink.on_edge = app_on_edge;
	ops.store_save = ops_store_save;
	ops.cap_changed = ops_cap_changed;
	ops.wdt_feed = ops_wdt_feed;
	ops.user = a;

	ports->supply.disarm(ports->supply.user);
	rc = power_cap_init(&a->pc, cfg, &ops); /* inputs are not valid: DEFAULT (SW-009) */
	if (rc != 0) {
		return rc;
	}
	rc = ports->supply.prepare(ports->supply.user);
	if (rc != 0) {
		return rc;
	}
	/* First read of GATE_OK_RB, before power_cap_boot (SW-007, SW-009). */
	supply_first = ports->supply.supply_good(ports->supply.user);
	cause = ports->state.reset_cause(ports->state.user);
	ports->state.load(ports->state.user, &retained);
	power_cap_boot(&a->pc, cause, supply_first, &retained);

	rc = ports->device.wdt_start(ports->device.user);
	if (rc != 0) {
		log_event(a, APP_EVENT_WDT_START_FAILED, (uint32_t)rc, 0U);
		return rc;
	}
	/* ADR-0041 failure contract (owner decision 3, RV-039): a failed start after the watchdog
	 * has started leaves the watchdog running and unfed, so the device resets about 8 s later
	 * into a known state (a watchdog reset, counted by SW-007). No edge stays live: the start
	 * disarms before it returns. The inputs stay invalid, so the level stays DEFAULT (SW-009). */
	rc = ports->supply.arm(ports->supply.user, &a->sink);
	if (rc != 0) {
		ports->supply.disarm(ports->supply.user);
		return rc;
	}
	rc = led_out_init(&a->lo, lcfg, led_budget, a, a->held, a->reference, a->out);
	if (rc != 0) {
		ports->supply.disarm(ports->supply.user);
		return rc;
	}
	power_cap_set_inputs_valid(&a->pc, true); /* last: pins, store, watchdog and edges are ready */
	log_event(a, APP_EVENT_STARTED, (uint32_t)cause, power_cap_locked(&a->pc) ? 1U : 0U);
	return 0;
}

void power_cap_app_pass(struct power_cap_app *a)
{
	const struct power_cap_ports *p = a->p;
	struct power_cap_inputs in;

	/* A failed read is low: GATE_OK_RB low and a default advertisement both give DEFAULT. */
	in.cc_high = p->supply.advertised_high(p->supply.user);
	in.supply_ok = p->supply.supply_good(p->supply.user);
	led_out_poll(&a->lo);
	power_cap_service(&a->pc, &in, p->device.now_ms(p->device.user));
	led_out_poll(&a->lo);
	if (power_cap_locked(&a->pc) && !a->lock_logged) {
		a->lock_logged = true;
		log_event(a, APP_EVENT_LOCKED, 0U, 0U);
	}
}
