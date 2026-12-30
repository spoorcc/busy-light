/* SPDX-License-Identifier: Apache-2.0 */
/* The RGB LED of a development board. It is apart from led_driver_devkit.c, because Zephyr has a
 * struct led_rgb of its own. */
#ifndef LUMNAL_LED_DRIVER_DEVKIT_H
#define LUMNAL_LED_DRIVER_DEVKIT_H

#include <stdint.h>

/* 0 or a negative errno. */
int devkit_led_set(uint8_t r, uint8_t g, uint8_t b);

#endif /* LUMNAL_LED_DRIVER_DEVKIT_H */
