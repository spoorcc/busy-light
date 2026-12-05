/* SPDX-License-Identifier: Apache-2.0 */
#include <string.h>

#include "led_driver.h"
#include "led_driver_stub.h"

struct led_stub led_stub;

void led_stub_reset(void)
{
	(void)memset(&led_stub, 0, sizeof(led_stub));
}

void led_driver_send(const struct led_rgb *frame, uint16_t n_led)
{
	if (n_led > STUB_MAX_LED) {
		n_led = STUB_MAX_LED;
	}
	if (led_stub.sends == 0U) {
		(void)memcpy(led_stub.first, frame, (size_t)n_led * sizeof(struct led_rgb));
		led_stub.first_n = n_led;
	}
	(void)memcpy(led_stub.last, frame, (size_t)n_led * sizeof(struct led_rgb));
	led_stub.last_n = n_led;
	led_stub.sends++;
}
