/* SPDX-License-Identifier: Apache-2.0 */
/* One LED value, shared by the LED output and the flow modules (plan 30 section 5.1). */
#ifndef LUMNAL_LED_RGB_H
#define LUMNAL_LED_RGB_H

#include <stdint.h>

struct led_rgb {
	uint8_t r;
	uint8_t g;
	uint8_t b;
};

#endif /* LUMNAL_LED_RGB_H */
