/* SPDX-License-Identifier: Apache-2.0 */
/*
 * LED driver for a development board only (SW-011; asked by the owner on 2026-12-30): its one RGB
 * LED shows the first LED of the ring. It says nothing about the timing or the current of 36 LEDs.
 */
#include "led_driver_devkit.h"

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "led_driver.h"

LOG_MODULE_REGISTER(led_driver_devkit, LOG_LEVEL_INF);

#define DIM 8U /* the LED has no cover, and full power is unpleasant to look at */

/* A colour that is on stays on. */
static uint8_t dim(uint8_t v) { return (uint8_t)((v + (DIM - 1U)) / DIM); }

void led_driver_send(const struct led_rgb *frame, uint16_t n_led)
{
	static bool failed;
	int rc;

	if (n_led == 0U) {
		return;
	}
	rc = devkit_led_set(dim(frame[0].r), dim(frame[0].g), dim(frame[0].b));
	if ((rc != 0) && !failed) {
		LOG_ERR("the RGB LED: %d", rc);
	}
	failed = rc != 0;
}
