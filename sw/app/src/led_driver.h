/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The LED driver entry point (plan 13 S2, SW-011 criterion 12). Declared here, called only by
 * led_out.c and defined by the real driver (out of scope), by led_driver_stub.c in the app build
 * or by a recording stub in a test directory. scripts/check_led_choke_point.py fails if another
 * file under sw/app/src includes this header or names led_driver_send.
 */
#ifndef BUSY_LIGHT_LED_DRIVER_H
#define BUSY_LIGHT_LED_DRIVER_H

#include <stdint.h>

#include "led_out.h"

void led_driver_send(const struct led_rgb *frame, uint16_t n_led);

#endif /* BUSY_LIGHT_LED_DRIVER_H */
