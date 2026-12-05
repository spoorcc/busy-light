/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Hardware seam of the power cap glue (plan 13 S2): the reset cause, the retained store and the
 * watchdog. power_cap_hw.c implements it on the target (hwinfo, .rtc_noinit, watchdog0).
 * The glue test links sw/app/tests/power_cap_zephyr/src/fakes.c instead (link-time seam), because
 * native_sim has no watchdog node and its hwinfo reports only power-on and software causes.
 */
#ifndef BUSY_LIGHT_POWER_CAP_HW_H
#define BUSY_LIGHT_POWER_CAP_HW_H

#include "power_cap.h"

/* Reads the reset cause and clears it. Anything that is not power-on, brown-out or watchdog is
 * POWER_RESET_OTHER. */
enum power_reset_cause power_cap_hw_reset_cause(void);

/* Copies the retained store. The content may be invalid (power_cap_store_valid). */
void power_cap_hw_store_read(struct power_cap_store *out);

/*
 * Writes the retained store word by word: the validity word is invalidated first and written last,
 * so a reset during the write leaves a store that does not match. Callable from the loop and from
 * the interrupt; the pointer is the live store, so every word is read at the time it is written.
 */
void power_cap_hw_store_write(const struct power_cap_store *s);

/* Starts the hardware watchdog (timeout [8] s, SW-010). 0 or -errno. */
int power_cap_hw_wdt_start(void);

/* Feeds the watchdog. Called only from the loop pass. */
void power_cap_hw_wdt_feed(void);

#endif /* BUSY_LIGHT_POWER_CAP_HW_H */
