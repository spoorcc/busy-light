/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Application layer of the power cap (ADR-0040, plan 30): the boot sequence, the wiring of the edge
 * interrupts and the main-loop pass of power_cap and led_out. Requirements SW-005 to SW-011.
 *
 * Pure C, no Zephyr include. Everything outside the domain (power_cap.c, led_out.c) is reached
 * through struct platform_port (ports/platform_port.h); the LED frames go through led_driver.h.
 * The adapter owns one struct power_cap_app and calls the functions below.
 *
 * Threading: power_cap_app_init and power_cap_app_pass run in the main loop. The edge function
 * (passed to arm_edges) runs in the interrupt and only calls power_cap_on_edge (see power_cap.h).
 */
#ifndef LUMNAL_POWER_CAP_APP_H
#define LUMNAL_POWER_CAP_APP_H

#include <stdbool.h>

#include "led_out.h"
#include "ports/platform_port.h"
#include "power_cap.h"

#define POWER_CAP_APP_MAX_LED 64U

struct power_cap_app {
	const struct platform_port *plat;
	struct power_cap_ctx pc;
	struct led_out_ctx lo;
	struct led_rgb held[POWER_CAP_APP_MAX_LED];
	struct led_rgb reference[POWER_CAP_APP_MAX_LED];
	struct led_rgb out[POWER_CAP_APP_MAX_LED];
	bool lock_logged;
};

/*
 * Boot sequence (SW-007, SW-009): disarm the old edges, start power_cap, configure the inputs,
 * read the first GATE_OK_RB, the reset cause and the retained store, run power_cap_boot, start the
 * watchdog, arm the edges, start led_out (its first frame is dark), then mark the inputs valid.
 * Returns 0, or -EINVAL for a null pointer, n_led above POWER_CAP_APP_MAX_LED, or the error of the
 * first step that fails. On an error the inputs stay invalid and the level stays DEFAULT.
 */
int power_cap_app_init(struct power_cap_app *a, const struct platform_port *plat,
		       const struct power_cap_config *cfg, const struct led_out_config *lcfg);

/* One pass of the main loop (SW-010): reads the inputs, sends the held frame if the cap changed,
 * runs power_cap_service (which feeds the watchdog) and sends again. Call at least every frame_ms. */
void power_cap_app_pass(struct power_cap_app *a);

#endif /* LUMNAL_POWER_CAP_APP_H */
