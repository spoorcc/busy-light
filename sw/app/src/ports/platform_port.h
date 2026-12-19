/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Platform port of the power cap application (ADR-0040, plan 30). Pure C, no Zephyr include.
 *
 * The application layer (app/power_cap_app.c) reaches the GPIO inputs, the interrupts, the retained
 * store, the reset cause, the watchdog, the clock and the log only through struct platform_port.
 * An adapter fills the table in: power_cap_zephyr.c on the target and on native_sim.
 *
 * The LED frame output is a port too: led_driver.h, called only by led_out.c (SW-011, the choke
 * point checked by scripts/check_led_choke_point.py). It is not part of this table, so that the
 * choke point stays in one place.
 *
 * Interrupt context: only the function passed to arm_edges is called from an interrupt, and it
 * only latches (SW-009). Everything else in the table is called from the main loop or from boot.
 */
#ifndef LUMNAL_PLATFORM_PORT_H
#define LUMNAL_PLATFORM_PORT_H

#include <stdbool.h>
#include <stdint.h>

#include "power_cap.h"

enum platform_input {
	PLATFORM_INPUT_CC_HIGH = 0, /* CC_OK_1A5 (GPIO0): advertised current is 1.5 A or more */
	PLATFORM_INPUT_SUPPLY_OK    /* GATE_OK_RB (GPIO6) and FAULT_N (GPIO10) are both high (ADR-0036) */
};

enum platform_event {
	PLATFORM_EVENT_STARTED = 0,     /* a = reset cause, b = 1 when the cap is locked */
	PLATFORM_EVENT_CAP_CHANGED,     /* a = cap level, b = LED budget in microamps */
	PLATFORM_EVENT_LOCKED,          /* SW-007 lock in force; sent once per start */
	PLATFORM_EVENT_WDT_START_FAILED /* a = error code (as uint32_t) */
};

/* Called by the interrupt that the adapter installed for an edge. */
typedef void (*platform_edge_fn)(void *ctx, enum power_edge edge);

struct platform_port {
	void *user;

	/* Inputs (SW-009). configure_inputs returns 0 or -errno. */
	int (*configure_inputs)(void *user);
	bool (*read_input)(void *user, enum platform_input input);
	void (*disarm_edges)(void *user);
	int (*arm_edges)(void *user, platform_edge_fn on_edge, void *ctx);

	/* Boot and retained store (SW-007). */
	enum power_reset_cause (*reset_cause)(void *user);
	void (*store_read)(void *user, struct power_cap_store *out);
	void (*store_write)(void *user, const struct power_cap_store *s);

	/* Watchdog (SW-010). wdt_start returns 0 or -errno. */
	int (*wdt_start)(void *user);
	void (*wdt_feed)(void *user);

	/* Time and events. */
	uint32_t (*now_ms)(void *user);
	void (*event)(void *user, enum platform_event ev, uint32_t a, uint32_t b);
};

#endif /* LUMNAL_PLATFORM_PORT_H */
