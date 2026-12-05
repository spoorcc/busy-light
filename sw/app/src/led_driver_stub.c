/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Logged no-op LED driver for the app build until the real driver exists (plan 13 S2, SW-011).
 * The real driver sets CONFIG_BUSY_LIGHT_LED_DRIVER_STUB=n and supplies led_driver_send.
 * Integration with the real driver is not verified (SW-011 criterion 8).
 */
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "led_driver.h"

LOG_MODULE_REGISTER(led_driver_stub, LOG_LEVEL_INF);

#if defined(CONFIG_BUSY_LIGHT_LED_DRIVER_STUB)
void led_driver_send(const struct led_rgb *frame, uint16_t n_led)
{
	LOG_DBG("led_driver_send: %u LEDs, first %u %u %u", (unsigned int)n_led,
		(unsigned int)frame[0].r, (unsigned int)frame[0].g, (unsigned int)frame[0].b);
}
#endif
