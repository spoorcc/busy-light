/* SPDX-License-Identifier: Apache-2.0 */
/* See app_start.h. */
#include "app_start.h"

#include <errno.h>

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "app_frame.h"
#include "cfg/cfg_service.h"
#include "flow_thread.h"
#include "power_cap_zephyr.h"

#if defined(CONFIG_LUMNAL_PUSH)
#include "net/identity.h"
#include "net/push_server.h"
#endif

LOG_MODULE_REGISTER(app_start, LOG_LEVEL_INF);

#define NAME_MAX_LEN 32U
#define FIRST_FLOW_MS 40 /* the flow thread runs one time before the loop looks for it */

/* The other areas. Each can take 4.8 s for its erases too, so a pass feeds the watchdog before and
 * after each. The LEDs stay dark: without the hook, because the mux would show the flow thread,
 * which does not run yet, as a fault. The result of identity_load. */
static int load_network_areas(const struct app_flash *flash)
{
	int rc = -ENOTSUP;

#if defined(CONFIG_LUMNAL_PUSH)
	size_t size = 0U;
	k_thread_stack_t *stack = push_server_stack(&size);

	power_cap_zephyr_set_frame_hook(NULL, NULL);
	power_cap_zephyr_pass();
	rc = identity_load(flash->identity, stack, size);
	power_cap_zephyr_pass();
	if (rc != 0) {
		LOG_ERR("identity: %d, no push receiver", rc);
	}
#if defined(CONFIG_LUMNAL_POLL)
	int stored = cfg_service_init(CFG_CONNECTION, flash->connection);

	power_cap_zephyr_pass();
	if ((stored != 0) && (stored != -ENOENT)) {
		LOG_ERR("connection to Jenkins: %d, there is none", stored);
	}
#endif
	power_cap_zephyr_set_frame_hook(app_frame_pass, NULL);
#else
	ARG_UNUSED(flash);
#endif
	return rc;
}

int app_start(const struct app_flash *flash, bool watchdog, int *identity)
{
	char name[NAME_MAX_LEN + 1U] = {0};
	const char *preset = NULL;
	int rc = flow_thread_init();

	*identity = -ENOTSUP;
	if (rc != 0) {
		return rc;
	}
	power_cap_zephyr_set_frame_hook(app_frame_pass, NULL);
	/* LEDs that were on before a warm reset go dark; it also feeds the watchdog before the
	 * erases, which can take 4.8 s (plan 33 section 4.4). */
	power_cap_zephyr_pass();
	rc = cfg_service_init(CFG_SETTINGS, flash->settings);
	if ((rc != 0) && (rc != -ENOENT)) {
		LOG_ERR("settings: %d, the defaults are used", rc);
	}
	*identity = load_network_areas(flash);
	if (cfg_service_get(CFG_SETTINGS, CFG_ID_FLOW, name, NAME_MAX_LEN) > 0) {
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
