/* SPDX-License-Identifier: Apache-2.0 */
/* The functions of the radio that wifi_mgmt of Zephyr v4.5.0 does not have for these chips
 * (plan 39 section 4.3; ADR-0006 item 1). The first five are for radio_limit.h. Only the Wi-Fi thread. 0 or a negative errno. */
#ifndef LUMNAL_WIFI_RADIO_H
#define LUMNAL_WIFI_RADIO_H

#include <stdbool.h>
#include <stdint.h>

/* The next scan, join or access point starts it again. */
int wifi_radio_stop(void);
int wifi_radio_no_11b(void);
int wifi_radio_start(void);
int wifi_radio_set_power(int8_t power);
int wifi_radio_get_power(int8_t *power); /* -ESHUTDOWN: it is stopped */
/* This client is on the access point now. */
bool wifi_radio_has(const uint8_t mac[6]);
/* Sends one client of the access point away. -ENOENT: it is not there. */
int wifi_radio_send_away(const uint8_t mac[6]);

#endif /* LUMNAL_WIFI_RADIO_H */
