/* SPDX-License-Identifier: Apache-2.0 */
/* Recording stub of the LED driver for the led_out tests (not scanned by the choke point check). */
#ifndef LED_DRIVER_STUB_H
#define LED_DRIVER_STUB_H

#include <stdbool.h>
#include <stdint.h>

#include "led_out.h"

#define STUB_MAX_LED 64U

struct led_stub {
	struct led_rgb last[STUB_MAX_LED];
	struct led_rgb first[STUB_MAX_LED];
	uint32_t sends;
	uint16_t last_n;
	uint16_t first_n;
};

extern struct led_stub led_stub;

void led_stub_reset(void);

#endif /* LED_DRIVER_STUB_H */
