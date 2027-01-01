/* SPDX-License-Identifier: Apache-2.0 */
#include <zephyr/app_version.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "app_config.h"
#include "app_start.h"
#include "button/button_zephyr.h"
#include "cfg/cfg_flash_zephyr.h"
#include "power_cap_zephyr.h"
#if defined(CONFIG_LUMNAL_PUSH)
#include "net/net_server.h"
#include "net/push_http.h"
#if !defined(CONFIG_LUMNAL_WIFI)
#include <zephyr/net/socket.h>
#endif
#endif
#if defined(CONFIG_LUMNAL_POLL)
#include "poll/poll_thread.h"
#endif
#if defined(CONFIG_LUMNAL_WIFI)
#include "web/web_api.h"
#include "web/web_setup.h"
#include "wifi/wifi_thread.h"
#endif
#if defined(CONFIG_LUMNAL_UPDATE)
#include "update/update_job.h"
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

#if defined(CONFIG_LUMNAL_PUSH)
static void start_server(void)
{
	struct net_routes routes = {.lan = push_http_route, .setup = NULL};
#if defined(CONFIG_LUMNAL_WIFI)
	routes.lan = web_api_route;
	routes.setup = web_setup_route; /* the Wi-Fi thread gives the mode */
#else
	struct net_in_addr address = {0};

	(void)zsock_inet_pton(NET_AF_INET, CONFIG_LUMNAL_PUSH_ADDRESS, &address);
	net_server_mode(NET_LAN, NULL, address.s_addr);
#endif
	net_server_start(&routes);
}
#endif

int main(void)
{
	static struct cfg_flash settings; /* the three stay in use */
	static struct cfg_flash id_area;
	static struct cfg_flash connection;
	struct app_flash flash;
	struct power_cap_config cfg;
	struct led_out_config lcfg;
	const struct wifi_port *radio = NULL;
	int identity;
	int rc;

	LOG_INF("lumnal starting, version " APP_VERSION_STRING " (" STRINGIFY(APP_BUILD_VERSION) ")");
	app_power_cap_config(&cfg);
	app_led_out_config(&lcfg);
	rc = power_cap_zephyr_init(&cfg, &lcfg);
	if (rc != 0) {
		/* The inputs stay invalid and the level stays DEFAULT; the watchdog is not fed. */
		LOG_ERR("power cap init failed: %d", rc);
		return rc;
	}
#if defined(CONFIG_LUMNAL_SIM_PANEL)
	sim_panel_connect(); /* before the choice of the radio mode */
#endif
	flash.settings = opened(cfg_flash_zephyr_open(&settings), &settings);
	flash.identity = opened(cfg_flash_zephyr_open_identity(&id_area), &id_area);
	/* also without the poll: a reset empties it */
	flash.connection = opened(cfg_flash_zephyr_open_connection(&connection), &connection);
	rc = button_zephyr_init();
	if (rc != 0) {
		LOG_ERR("no button: %d", rc);
	}
#if defined(CONFIG_LUMNAL_UPDATE)
	rc = update_job_init(update_flash_get()); /* before the threads */
	if (rc != 0) {
		LOG_ERR("the hash of this firmware: %d", rc);
	}
#endif
#if defined(CONFIG_LUMNAL_WIFI)
	radio = wifi_port_get();
#endif
	rc = app_start(&flash, radio, power_cap_zephyr_watchdog_reset(), &identity);
	if (rc != 0) {
		LOG_ERR("flows: %d", rc); /* the LEDs stay dark */
		return rc;
	}
#if defined(CONFIG_LUMNAL_UPDATE)
	update_job_started();
#endif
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
	if (identity == 0) {
		start_server();
	}
#endif
	power_cap_zephyr_run(); /* SW-010: the loop that feeds the watchdog; does not return */
	return 0;
}
