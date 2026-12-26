/* SPDX-License-Identifier: Apache-2.0 */
/* See wifi_radio.h. No test on a PC reaches this file: it needs the library of the chip. */
#include "wifi_radio.h"

#include <errno.h>

#include <esp_wifi.h>

int wifi_radio_stop(void) { return (esp_wifi_stop() == ESP_OK) ? 0 : -EIO; }

int wifi_radio_send_away(const uint8_t mac[6])
{
	uint16_t aid = 0U;

	/* 0 would send all clients away */
	if ((esp_wifi_ap_get_sta_aid(mac, &aid) != ESP_OK) || (aid == 0U)) {
		return -ENOENT;
	}
	return (esp_wifi_deauth_sta(aid) == ESP_OK) ? 0 : -EIO;
}
