/* SPDX-License-Identifier: Apache-2.0 */
/* See led_driver_devkit.h. */
#include "led_driver_devkit.h"

#include <errno.h>

#include <zephyr/device.h>
#include <zephyr/drivers/led_strip.h>

int devkit_led_set(uint8_t r, uint8_t g, uint8_t b)
{
	static const struct device *const strip = DEVICE_DT_GET(DT_ALIAS(led_strip));
	struct led_rgb pixel = {.r = r, .g = g, .b = b};

	return device_is_ready(strip) ? led_strip_update_rgb(strip, &pixel, 1U) : -ENODEV;
}
