/* SPDX-License-Identifier: Apache-2.0 */
/* See wifi_radio.h. No test on a PC reaches this file: it needs the library of the chip. */
#include "wifi_radio.h"

#include <errno.h>

#include <esp_wifi.h>

static int result(esp_err_t rc) { return (rc == ESP_OK) ? 0 : -EIO; }

int wifi_radio_stop(void) { return result(esp_wifi_stop()); }

int wifi_radio_no_11b(void)
{
	int rc = result(esp_wifi_config_11b_rate(WIFI_IF_STA, true));

	return (rc == 0) ? result(esp_wifi_config_11b_rate(WIFI_IF_AP, true)) : rc;
}

int wifi_radio_start(void) { return result(esp_wifi_start()); }

int wifi_radio_set_power(int8_t power) { return result(esp_wifi_set_max_tx_power(power)); }

int wifi_radio_get_power(int8_t *power)
{
	esp_err_t rc = esp_wifi_get_max_tx_power(power);

	return (rc == ESP_ERR_WIFI_NOT_STARTED) ? -ESHUTDOWN : result(rc);
}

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
