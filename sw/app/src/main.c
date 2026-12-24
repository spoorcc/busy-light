/* SPDX-License-Identifier: Apache-2.0 */
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "app_config.h"
#include "flow_thread.h"
#include "power_cap_zephyr.h"
#if defined(CONFIG_LUMNAL_SIM_PANEL)
#include <posix_board_if.h>

#include "sim/sim_panel.h"
#endif

LOG_MODULE_REGISTER(main, LOG_LEVEL_INF);

int main(void)
{
	struct power_cap_config cfg;
	struct led_out_config lcfg;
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
	rc = flow_thread_start();
	if (rc != 0) {
		LOG_ERR("flows: %d", rc); /* the LEDs stay dark */
		return rc;
	}
	power_cap_zephyr_set_frame_hook(flow_thread_show, NULL);
#if defined(CONFIG_LUMNAL_SIM_PANEL)
	if (sim_panel_start() != 0) {
		posix_exit(1); /* plan 32: no silent start beside another simulation */
	}
#endif
	power_cap_zephyr_run(); /* SW-010: the loop that feeds the watchdog; does not return */
	return 0;
}
