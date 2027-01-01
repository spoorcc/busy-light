/* SPDX-License-Identifier: Apache-2.0 */
/* See app_start.h. */
#include "app_start.h"

#include <errno.h>

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "app_frame.h"
#include "cfg/cfg_service.h"
#include "event_log.h"
#include "flow_thread.h"
#include "power_cap_zephyr.h"
#include "reset.h"
#include "restart_hw.h"

#if defined(CONFIG_LUMNAL_PUSH)
#include "net/identity.h"
#include "net/net_server.h"
#endif

LOG_MODULE_REGISTER(app_start, LOG_LEVEL_INF);

#define NAME_MAX_LEN 32U
#define RADIO_TRIES 3U
#define RADIO_AGAIN_MS 1000U
#define FIRST_FLOW_MS 40 /* the flow thread runs one time before the loop looks for it */

#if defined(CONFIG_LUMNAL_PUSH)
static const struct wifi_port *radio; /* for radio_on */

/* A limit of the radio can fail one time (SW-045 (4)). */
static int radio_on(void)
{
	int rc = (radio == NULL) ? -ENODEV : radio->on(power_cap_zephyr_pass);

	for (uint32_t i = 1U; (radio != NULL) && (rc != 0) && (i < RADIO_TRIES); i++) {
		for (uint32_t t = 0U; t < RADIO_AGAIN_MS; t += CONFIG_LUMNAL_LOOP_MS) {
			k_msleep(CONFIG_LUMNAL_LOOP_MS);
			power_cap_zephyr_pass();
		}
		rc = radio->on(power_cap_zephyr_pass);
	}
	return rc;
}
#endif

/* The other areas. Each can take 4.8 s for its erases too, so a pass feeds the watchdog before and
 * after each. The identity is the last one: when it needs a new key, the radio starts after the
 * last erase (plan 39 section 4.4). The result of identity_load. */
static int load_network_areas(const struct app_flash *flash, const struct wifi_port *port)
{
	int rc = -ENOTSUP;

#if defined(CONFIG_LUMNAL_PUSH)
	size_t size = 0U;
	k_thread_stack_t *stack = net_server_stack(&size);
	struct identity_start from = {.flash = flash->identity, .radio_on = radio_on};

	radio = port;
	if (port != NULL) {
		port->full(power_cap_zephyr_choose_radio()); /* before the first scan */
		port->mac(from.mac);
	}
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
#else
	ARG_UNUSED(flash);
	ARG_UNUSED(port);
#endif
	return rc;
}

static void forget_word(void) { restart_hw_set_reset(RESET_NONE); }

/* The reset that the word asks for, or the one that a power cut stopped. False: the flash still has
 * old settings, and the next start tries again. */
static bool do_reset(const struct app_flash *flash)
{
	const struct reset_tools tools = {cfg_service_slot(), power_cap_zephyr_pass, forget_word};
	enum reset_kind asked = restart_hw_reset();
	uint8_t stored;
	int rc;

	if ((asked == RESET_NONE) &&
	    (cfg_service_get(CFG_SETTINGS, CFG_ID_RESET, &stored, sizeof(stored)) == -ENOENT)) {
		return true;
	}
	rc = reset_complete(flash, asked, &tools);
	forget_word(); /* also when it is not possible */
	LOG_WRN("reset %d: %d", (int)asked, rc);
	if (rc == 0) {
		event_log_add(EV_RESET);
	}
	(void)cfg_service_init(CFG_SETTINGS, flash->settings);
	power_cap_zephyr_pass();
	return rc != -ENOTEMPTY;
}

static void load_brightness(void)
{
	uint8_t percent;

	if (cfg_service_get(CFG_SETTINGS, CFG_ID_MAX_BRIGHTNESS, &percent, sizeof(percent)) == 1) {
		flow_thread_max(percent);
	}
}

static int start(const struct app_flash *flash, const struct wifi_port *port, bool watchdog,
		 int *identity)
{
	char name[NAME_MAX_LEN + 1U] = {0};
	const char *preset = NULL;
	bool clean;
	int rc = flow_thread_init();

	*identity = -ENOTSUP;
	if (rc != 0) {
		return rc;
	}
	flow_thread_pattern_wifi(DP_START); /* it hides that the flow thread does not run yet */
	power_cap_zephyr_set_frame_hook(app_frame_pass, NULL);
	/* LEDs that were on before a warm reset go dark; it also feeds the watchdog before the
	 * erases, which can take 4.8 s (plan 33 section 4.4). */
	power_cap_zephyr_pass();
	rc = cfg_service_init(CFG_SETTINGS, flash->settings);
	if ((rc != 0) && (rc != -ENOENT)) {
		LOG_ERR("settings: %d, the defaults are used", rc);
	}
	clean = do_reset(flash);
	load_brightness();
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
	flow_thread_pattern_wifi(clean ? DP_NONE : DP_CONN_LOST);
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
