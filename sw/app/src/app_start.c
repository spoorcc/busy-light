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

/* The LEDs stay dark. The passes feed the watchdog, because the area of the identity can take 4.8 s
 * for its erases too. Without the hook: the mux would show the flow thread, which does not run yet,
 * as a fault. */
static int load_identity(const struct cfg_flash *flash)
{
	int rc = -ENOTSUP;

#if defined(CONFIG_LUMNAL_PUSH)
	size_t size = 0U;
	k_thread_stack_t *stack = push_server_stack(&size);

	power_cap_zephyr_set_frame_hook(NULL, NULL);
	power_cap_zephyr_pass();
	rc = identity_load(flash, stack, size);
	power_cap_zephyr_pass();
	power_cap_zephyr_set_frame_hook(app_frame_pass, NULL);
	if (rc != 0) {
		LOG_ERR("identity: %d, no push receiver", rc);
	}
#else
	ARG_UNUSED(flash);
#endif
	return rc;
}

int app_start(const struct cfg_flash *flash, const struct cfg_flash *id_flash, bool watchdog,
	      int *identity)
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
	rc = cfg_service_init(CFG_SETTINGS, flash);
	if ((rc != 0) && (rc != -ENOENT)) {
		LOG_ERR("settings: %d, the defaults are used", rc);
	}
	*identity = load_identity(id_flash);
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
