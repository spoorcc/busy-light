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
#include "net/net_server.h"
#endif

LOG_MODULE_REGISTER(app_start, LOG_LEVEL_INF);

#define NAME_MAX_LEN 32U
#define FIRST_FLOW_MS 40 /* the flow thread runs one time before the loop looks for it */

#if defined(CONFIG_LUMNAL_PUSH)
static const struct wifi_port *radio; /* for radio_on */

static int radio_on(void) { return (radio == NULL) ? -ENODEV : radio->on(power_cap_zephyr_pass); }
#endif

/* The other areas. Each can take 4.8 s for its erases too, so a pass feeds the watchdog before and
 * after each. The identity is the last one: when it needs a new key, the radio starts after the
 * last erase (plan 39 section 4.4). The LEDs stay dark: without the hook, because the mux would
 * show the flow thread, which does not run yet, as a fault. The result of identity_load. */
static int load_network_areas(const struct app_flash *flash, const struct wifi_port *port)
{
	int rc = -ENOTSUP;

#if defined(CONFIG_LUMNAL_PUSH)
	size_t size = 0U;
	k_thread_stack_t *stack = net_server_stack(&size);
	struct identity_start from = {.flash = flash->identity, .radio_on = radio_on};

	radio = port;
	if (port != NULL) {
		port->mac(from.mac);
	}
	power_cap_zephyr_set_frame_hook(NULL, NULL);
	power_cap_zephyr_pass();
#if defined(CONFIG_LUMNAL_POLL)
	int stored = cfg_service_init(CFG_CONNECTION, flash->connection);

	power_cap_zephyr_pass();
	if ((stored != 0) && (stored != -ENOENT)) {
		LOG_ERR("connection to Jenkins: %d, there is none", stored);
	}
#endif
	rc = identity_load(&from, stack, size);
	power_cap_zephyr_pass();
	if (rc != 0) {
		LOG_ERR("identity: %d, no push receiver", rc);
	}
	power_cap_zephyr_set_frame_hook(app_frame_pass, NULL);
#else
	ARG_UNUSED(flash);
	ARG_UNUSED(port);
#endif
	return rc;
}

static int start(const struct app_flash *flash, const struct wifi_port *port, bool watchdog,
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
	rc = cfg_service_init(CFG_SETTINGS, flash->settings);
	if ((rc != 0) && (rc != -ENOENT)) {
		LOG_ERR("settings: %d, the defaults are used", rc);
	}
	*identity = load_network_areas(flash, port);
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

int app_start(const struct app_flash *flash, const struct wifi_port *port, bool watchdog,
	      int *identity)
{
	int rc;

	power_cap_zephyr_hold(true);
	rc = start(flash, port, watchdog, identity);
	power_cap_zephyr_hold(false);
	return rc;
}
