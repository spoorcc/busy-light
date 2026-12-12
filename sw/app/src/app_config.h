/* SPDX-License-Identifier: Apache-2.0 */
/* The Kconfig values as the structures of power_cap and led_out (SW-005 to SW-011). */
#ifndef BUSY_LIGHT_APP_CONFIG_H
#define BUSY_LIGHT_APP_CONFIG_H

#include "led_out.h"
#include "power_cap.h"

void app_power_cap_config(struct power_cap_config *cfg);
void app_led_out_config(struct led_out_config *cfg);

#endif /* BUSY_LIGHT_APP_CONFIG_H */
