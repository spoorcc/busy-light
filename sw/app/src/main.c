/* SPDX-License-Identifier: Apache-2.0 */
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "app_config.h"
#include "power_cap_zephyr.h"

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
		/* ADR-0040 failure contract: the inputs stay invalid and the level stays DEFAULT, and the
		 * edges are disarmed. If the watchdog started, it runs unfed and resets the device
		 * about 8 s later. If wdt_start itself failed, no watchdog runs (plan 30 section 7). */
		LOG_ERR("power cap init failed: %d", rc);
		return rc;
	}
	power_cap_zephyr_run(); /* SW-010: the loop that feeds the watchdog; does not return */
	return 0;
}
