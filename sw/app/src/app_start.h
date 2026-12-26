/* SPDX-License-Identifier: Apache-2.0 */
/* The start after power_cap_zephyr_init (plan 33 section 4.4; SYS-019, SW-023, SW-024). */
#ifndef LUMNAL_APP_START_H
#define LUMNAL_APP_START_H

#include <stdbool.h>

#include "cfg/cfg_store.h"
#include "wifi/wifi_port.h"

/* The areas of the flash (ADR-0042, ADR-0046). NULL: the area cannot be opened. */
struct app_flash {
	const struct cfg_flash *settings;
	const struct cfg_flash *identity;
	const struct cfg_flash *connection; /* used only with CONFIG_LUMNAL_POLL */
};

/*
 * Sends a dark frame, loads the settings, and starts the stored flow. An error of the settings does
 * not stop the start: the device runs with the defaults. flash: the
 * areas must stay valid. watchdog: the watchdog did the last reset; then the device starts with
 * default-status and keeps the stored name. port: the radio, NULL: there is none; it starts here
 * only when the device needs a new identity. The current stays at DEFAULT until the end. Returns 0,
 * or a negative errno of the flows: the LEDs stay dark.
 *
 * *identity gets the result of identity_load, or -ENOTSUP without CONFIG_LUMNAL_PUSH.
 * It does not change the return value: the light works without an identity (SW-027).
 */
int app_start(const struct app_flash *flash, const struct wifi_port *port, bool watchdog,
	      int *identity);

#endif /* LUMNAL_APP_START_H */
