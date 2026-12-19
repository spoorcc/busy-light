/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Zephyr adapter of the power cap application (plan 13 S2, ADR-0040, plan 30). It implements
 * the role ports of app/power_cap_app.h for the inputs GPIO0 (CC_OK_1A5), GPIO6 (GATE_OK_RB) and
 * GPIO10 (FAULT_N),
 * their edge interrupts, the main loop and the log. The application is in app/power_cap_app.c, the
 * logic in power_cap.c and led_out.c; hardware access that native_sim cannot emulate is in
 * power_cap_hw.h (the retained store, the reset cause and the watchdog).
 */
#ifndef LUMNAL_POWER_CAP_ZEPHYR_H
#define LUMNAL_POWER_CAP_ZEPHYR_H

#include "app/power_cap_app.h"
#include "led_out.h"
#include "power_cap.h"

#define POWER_CAP_ZEPHYR_MAX_LED POWER_CAP_APP_MAX_LED

/*
 * Configures GPIO0, GPIO6 and GPIO10 as inputs (GPIO0 without a pull), GPIO3, GPIO20 and GPIO21 as
 * inputs with the pull-down, reads the reset cause and the retained store, runs power_cap_boot,
 * installs the falling-edge interrupts, starts the watchdog, marks the inputs valid and starts
 * led_out (its first frame is all dark; the LED driver must be ready).
 * Returns 0 or -errno. On an error the inputs stay invalid and the level stays DEFAULT.
 */
int power_cap_zephyr_init(const struct power_cap_config *cfg, const struct led_out_config *lcfg);

/*
 * One pass of the main loop: reads the inputs, runs led_out_poll, power_cap_service (which feeds
 * the watchdog) and led_out_poll again. A failed read counts as low, which gives DEFAULT.
 */
void power_cap_zephyr_pass(void);

/* The main loop: a k_msleep loop, not a timer and not an interrupt (SW-010). Does not return. */
void power_cap_zephyr_run(void);

/* The output function for the animation firmware. */
struct led_out_ctx *power_cap_zephyr_led_out(void);

/* The cap logic state, read only (log, tests). */
const struct power_cap_ctx *power_cap_zephyr_ctx(void);

#endif /* LUMNAL_POWER_CAP_ZEPHYR_H */
