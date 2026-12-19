/* SPDX-License-Identifier: Apache-2.0 */
/* Application layer of the power cap, see power_cap_app.h (ADR-0040). Requirements SW-005 to SW-011. */
#include "power_cap_app.h"

#include <errno.h>
#include <stddef.h>

static void ops_store_save(void *user, const struct power_cap_store *s)
{
	struct power_cap_app *a = user;

	a->plat->store_write(a->plat->user, s);
}

static void ops_cap_changed(void *user, enum power_level level, uint32_t budget_ua)
{
	struct power_cap_app *a = user;

	a->plat->event(a->plat->user, PLATFORM_EVENT_CAP_CHANGED, (uint32_t)level, budget_ua);
}

static void ops_wdt_feed(void *user)
{
	struct power_cap_app *a = user;

	a->plat->wdt_feed(a->plat->user);
}

static uint32_t led_budget(void *user)
{
	struct power_cap_app *a = user;

	return power_cap_budget_ua(&a->pc);
}

/* The edge interrupt of the adapter: latches only (power_cap_on_edge). */
static void app_on_edge(void *ctx, enum power_edge edge)
{
	struct power_cap_app *a = ctx;

	power_cap_on_edge(&a->pc, edge);
}

int power_cap_app_init(struct power_cap_app *a, const struct platform_port *plat,
		       const struct power_cap_config *cfg, const struct led_out_config *lcfg)
{
	struct power_cap_ops ops;
	struct power_cap_store retained;
	enum power_reset_cause cause;
	bool supply_first;
	int rc;

	if ((a == NULL) || (plat == NULL) || (cfg == NULL) || (lcfg == NULL) ||
	    (lcfg->n_led > POWER_CAP_APP_MAX_LED)) {
		return -EINVAL;
	}
	a->plat = plat;
	a->lock_logged = false;
	ops.store_save = ops_store_save;
	ops.cap_changed = ops_cap_changed;
	ops.wdt_feed = ops_wdt_feed;
	ops.user = a;

	plat->disarm_edges(plat->user);
	rc = power_cap_init(&a->pc, cfg, &ops); /* inputs are not valid: DEFAULT (SW-009) */
	if (rc != 0) {
		return rc;
	}
	rc = plat->configure_inputs(plat->user);
	if (rc != 0) {
		return rc;
	}
	/* First read of GATE_OK_RB, before power_cap_boot (SW-007, SW-009). */
	supply_first = plat->read_input(plat->user, PLATFORM_INPUT_SUPPLY_OK);
	cause = plat->reset_cause(plat->user);
	plat->store_read(plat->user, &retained);
	power_cap_boot(&a->pc, cause, supply_first, &retained);

	rc = plat->wdt_start(plat->user);
	if (rc != 0) {
		plat->event(plat->user, PLATFORM_EVENT_WDT_START_FAILED, (uint32_t)rc, 0U);
		return rc;
	}
	rc = plat->arm_edges(plat->user, app_on_edge, a);
	if (rc != 0) {
		return rc;
	}
	rc = led_out_init(&a->lo, lcfg, led_budget, a, a->held, a->reference, a->out);
	if (rc != 0) {
		return rc; /* the inputs stay invalid: DEFAULT (SW-009) */
	}
	power_cap_set_inputs_valid(&a->pc, true); /* last: pins, store, watchdog and edges are ready */
	plat->event(plat->user, PLATFORM_EVENT_STARTED, (uint32_t)cause,
		    power_cap_locked(&a->pc) ? 1U : 0U);
	return 0;
}

void power_cap_app_pass(struct power_cap_app *a)
{
	const struct platform_port *p = a->plat;
	struct power_cap_inputs in;

	/* A failed read is low: GATE_OK_RB low and a default advertisement both give DEFAULT. */
	in.cc_high = p->read_input(p->user, PLATFORM_INPUT_CC_HIGH);
	in.supply_ok = p->read_input(p->user, PLATFORM_INPUT_SUPPLY_OK);
	led_out_poll(&a->lo);
	power_cap_service(&a->pc, &in, p->now_ms(p->user));
	led_out_poll(&a->lo);
	if (power_cap_locked(&a->pc) && !a->lock_logged) {
		a->lock_logged = true;
		p->event(p->user, PLATFORM_EVENT_LOCKED, 0U, 0U);
	}
}
