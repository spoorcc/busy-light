/* SPDX-License-Identifier: Apache-2.0 */
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "app_config.h"
#include "app_start.h"
#include "cfg/cfg_flash_zephyr.h"
#include "power_cap_zephyr.h"
#if defined(CONFIG_LUMNAL_PUSH)
#include "net/net_server.h"
#include "net/push_http.h"
#endif
#if defined(CONFIG_LUMNAL_POLL)
#include "poll/poll_thread.h"
#endif
#if defined(CONFIG_LUMNAL_WIFI)
#include "wifi/wifi_thread.h"
#endif
#if defined(CONFIG_LUMNAL_SIM_PANEL)
#include <posix_board_if.h>

#include "sim/sim_panel.h"
#include "wifi/wifi_port_sim.h"
#endif

LOG_MODULE_REGISTER(main, LOG_LEVEL_INF);

static const struct cfg_flash *opened(int rc, const struct cfg_flash *area)
{
	if (rc != 0) {
		LOG_ERR("an area of the flash: %d", rc);
		return NULL;
	}
	return area;
}

int main(void)
{
	static struct cfg_flash settings; /* the three stay in use */
	static struct cfg_flash id_area;
#if defined(CONFIG_LUMNAL_POLL)
	static struct cfg_flash connection;
#endif
	struct app_flash flash;
	struct power_cap_config cfg;
	struct led_out_config lcfg;
	const struct wifi_port *radio = NULL;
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
	flash.settings = opened(cfg_flash_zephyr_open(&settings), &settings);
	flash.identity = opened(cfg_flash_zephyr_open_identity(&id_area), &id_area);
	flash.connection = NULL;
#if defined(CONFIG_LUMNAL_POLL)
	flash.connection = opened(cfg_flash_zephyr_open_connection(&connection), &connection);
#endif
#if defined(CONFIG_LUMNAL_WIFI)
	radio = wifi_port_get();
#endif
	rc = app_start(&flash, radio, power_cap_zephyr_watchdog_reset(), &identity);
	if (rc != 0) {
		LOG_ERR("flows: %d", rc); /* the LEDs stay dark */
		return rc;
	}
#if defined(CONFIG_LUMNAL_POLL)
	poll_thread_start(); /* before the panel, which changes the connection */
#endif
#if defined(CONFIG_LUMNAL_SIM_PANEL)
	wifi_port_sim_set_up();
#endif
#if defined(CONFIG_LUMNAL_WIFI)
	wifi_thread_start(); /* before the server */
#endif
#if defined(CONFIG_LUMNAL_SIM_PANEL)
	if (sim_panel_start() != 0) {
		posix_exit(1); /* plan 32: no silent start beside another simulation */
	}
#endif
#if defined(CONFIG_LUMNAL_PUSH)
	if ((identity == 0) && (net_server_start(push_http_route) != 0)) {
#if defined(CONFIG_LUMNAL_SIM_PANEL)
		posix_exit(1); /* the same reason */
#endif
	}
#endif
	power_cap_zephyr_run(); /* SW-010: the loop that feeds the watchdog; does not return */
	return 0;
}
