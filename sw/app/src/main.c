/* SPDX-License-Identifier: Apache-2.0 */
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "app_config.h"
#include "app_start.h"
#include "cfg/cfg_flash_zephyr.h"
#include "power_cap_zephyr.h"
#if defined(CONFIG_LUMNAL_PUSH)
#include "net/push_server.h"
#endif
#if defined(CONFIG_LUMNAL_SIM_PANEL)
#include <posix_board_if.h>

#include "sim/sim_panel.h"
#endif

LOG_MODULE_REGISTER(main, LOG_LEVEL_INF);

int main(void)
{
	static struct cfg_flash flash; /* stays in use */
	static struct cfg_flash id_flash;
	const struct cfg_flash *settings = &flash;
	const struct cfg_flash *id_area = &id_flash;
	struct power_cap_config cfg;
	struct led_out_config lcfg;
	int identity;
	int rc;

	LOG_INF("lumnal starting");
	app_power_cap_config(&cfg);
	app_led_out_config(&lcfg);
	rc = power_cap_zephyr_init(&cfg, &lcfg);
	if (rc != 0) {
		/* The inputs stay invalid and the level stays DEFAULT; the watchdog is not fed. */
		LOG_ERR("power cap init failed: %d", rc);
		return rc;
	}
	rc = cfg_flash_zephyr_open(&flash);
	if (rc != 0) {
		LOG_ERR("flash: %d", rc);
		settings = NULL;
	}
	rc = cfg_flash_zephyr_open_identity(&id_flash);
	if (rc != 0) {
		LOG_ERR("flash of the identity: %d", rc);
		id_area = NULL;
	}
	rc = app_start(settings, id_area, power_cap_zephyr_watchdog_reset(), &identity);
	if (rc != 0) {
		LOG_ERR("flows: %d", rc); /* the LEDs stay dark */
		return rc;
	}
#if defined(CONFIG_LUMNAL_SIM_PANEL)
	if (sim_panel_start() != 0) {
		posix_exit(1); /* plan 32: no silent start beside another simulation */
	}
#endif
#if defined(CONFIG_LUMNAL_PUSH)
	if ((identity == 0) && (push_server_start() != 0)) {
#if defined(CONFIG_LUMNAL_SIM_PANEL)
		posix_exit(1); /* the same reason */
#endif
	}
#endif
	power_cap_zephyr_run(); /* SW-010: the loop that feeds the watchdog; does not return */
	return 0;
}
