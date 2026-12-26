/* SPDX-License-Identifier: Apache-2.0 */
/* See wifi_radio.h. No test on a PC reaches this file: it needs the library of the chip. */
#include "wifi_radio.h"

#include <errno.h>

#include <esp_wifi.h>

int wifi_radio_stop(void) { return (esp_wifi_stop() == ESP_OK) ? 0 : -EIO; }

/* 0: it is not there. */
static uint16_t number(const uint8_t mac[6])
{
	uint16_t aid = 0U;

	return (esp_wifi_ap_get_sta_aid(mac, &aid) == ESP_OK) ? aid : 0U;
}

bool wifi_radio_has(const uint8_t mac[6]) { return number(mac) != 0U; }

int wifi_radio_send_away(const uint8_t mac[6])
{
	uint16_t aid = number(mac);

	if (aid == 0U) {
		return -ENOENT; /* 0 would send all clients away */
	}
	return (esp_wifi_deauth_sta(aid) == ESP_OK) ? 0 : -EIO;
}
