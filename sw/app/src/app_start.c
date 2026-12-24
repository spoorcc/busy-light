/* SPDX-License-Identifier: Apache-2.0 */
/* See app_start.h. */
#include "app_start.h"

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "app_frame.h"
#include "cfg/cfg_service.h"
#include "flow_thread.h"
#include "power_cap_zephyr.h"

LOG_MODULE_REGISTER(app_start, LOG_LEVEL_INF);

#define NAME_MAX_LEN 32U
#define FIRST_FLOW_MS 40 /* the flow thread runs one time before the loop looks for it */

int app_start(const struct cfg_flash *flash, bool watchdog)
{
	char name[NAME_MAX_LEN + 1U] = {0};
	const char *preset = NULL;
	int rc = flow_thread_init();

	if (rc != 0) {
		return rc;
	}
	power_cap_zephyr_set_frame_hook(app_frame_pass, NULL);
	/* LEDs that were on before a warm reset go dark; it also feeds the watchdog before the
	 * erases, which can take 4.8 s (plan 33 section 4.4). */
	power_cap_zephyr_pass();
	rc = cfg_service_init(flash);
	if ((rc != 0) && (rc != -ENOENT)) {
		LOG_ERR("settings: %d, the defaults are used", rc);
	}
	if (cfg_service_get(CFG_ID_FLOW, name, NAME_MAX_LEN) > 0) {
		preset = name;
	}
	if (watchdog && (preset != NULL)) {
		LOG_WRN("reset by the watchdog: default flow, not %s", name);
		preset = NULL;
	}
	rc = flow_thread_start(preset);
	if (rc == 0) {
		k_msleep(FIRST_FLOW_MS);
	}
	return rc;
}
