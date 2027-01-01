/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Zephyr glue of power_cap and led_out (plan 13 S2; SW-005 to SW-011): the inputs
 * (CC_OK_1A5, HOLD_OK and FAULT_N; the pins are in the files of boards/), their edge interrupts, the retained store, the reset
 * cause, the watchdog, the main loop and the hookup of led_out to the driver. The logic is in
 * power_cap.c and led_out.c; hardware access that native_sim cannot emulate is in power_cap_hw.h.
 */
#ifndef LUMNAL_POWER_CAP_ZEPHYR_H
#define LUMNAL_POWER_CAP_ZEPHYR_H

#include "led_out.h"
#include "power_cap.h"

#define POWER_CAP_ZEPHYR_MAX_LED 64U

/*
 * Configures CC_OK_1A5, HOLD_OK and FAULT_N as inputs (CC_OK_1A5 without a pull), the unused pins as
 * inputs with the pull-down, reads the reset cause and the retained store, runs power_cap_boot,
 * installs the interrupts for the change to inactive, starts the watchdog, marks the inputs valid and starts
 * led_out (its first frame is all dark; the LED driver must be ready).
 * Returns 0 or -errno. On an error the inputs stay invalid and the level stays DEFAULT.
 */
int power_cap_zephyr_init(const struct power_cap_config *cfg, const struct led_out_config *lcfg);

/*
 * The source of the frames (plan 30 section 5.3, SW-011): called once in every pass, before the
 * first led_out_poll, in the main loop, so it may call led_out_submit. NULL: no hook.
 */
void power_cap_zephyr_set_frame_hook(void (*hook)(void *user, uint32_t now_ms), void *user);

/*
 * One pass of the main loop: reads the inputs, calls the frame hook, runs led_out_poll, power_cap_service (which feeds
 * the watchdog) and led_out_poll again. A failed read counts as low, which gives DEFAULT.
 */
void power_cap_zephyr_pass(void);

/*
 * The main thread, during the start and an update (plan 39 section 4.4): true: the current stays at
 * DEFAULT, and the passes read the source and feed the watchdog as always. false: normal work.
 */
void power_cap_zephyr_hold(bool hold);

/*
 * The main thread, before the first scan (SW-045): waits for a stable reading of the source, with
 * passes, and chooses the radio mode of this start. True: the full mode. Without
 * CONFIG_LUMNAL_RADIO_LIMIT it is always true, without a wait and without the rules of SW-045.
 */
bool power_cap_zephyr_choose_radio(void);

/* Any thread: the radio has no limit and it does not stop. The LEDs are dark until false. */
void power_cap_zephyr_radio_stuck(bool stuck);

/* The main loop: a k_msleep loop, not a timer and not an interrupt (SW-010). Does not return. */
void power_cap_zephyr_run(void);

/* True: the watchdog did the reset before this start. After power_cap_zephyr_init. */
bool power_cap_zephyr_watchdog_reset(void);

/* The output function for the animation firmware. */
struct led_out_ctx *power_cap_zephyr_led_out(void);

/* The cap logic state, read only (log, tests). */
const struct power_cap_ctx *power_cap_zephyr_ctx(void);

#endif /* LUMNAL_POWER_CAP_ZEPHYR_H */
