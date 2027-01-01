/* SPDX-License-Identifier: Apache-2.0 */
/*
 * A Wi-Fi driver for the test, with the rules of the driver of Zephyr v4.5.0 for the ESP32-C3
 * (drivers/wifi/esp32/src/esp_wifi_drv.c): a join is refused while the old one is there, with an
 * event and an error; the end of a join comes later, as a "disconnect" when it was joined and as a
 * failed "connect" when it was not.
 */
#ifndef FAKE_DRIVER_H
#define FAKE_DRIVER_H

#include <stdbool.h>
#include <stdint.h>

#include <zephyr/net/net_if.h>
#include <zephyr/net/wifi_mgmt.h>

enum fake_state { F_STOPPED, F_STARTED, F_CONNECTING, F_CONNECTED };

struct fake_driver {
	/* the answers of the test */
	int connect_rc;
	int early; /* a result that comes before connect returns; -1: none */
	int scan_rc;
	int ap_rc;
	int ap_stop_rc;
	bool event_lost; /* the client with the number 1 is away, without an event */
	bool silent;	 /* it never tells the end */
	bool no_scan;	 /* the scan has no end */
	bool bridge;	 /* a frame of one interface arrives at the other */
	int set_rc; /* of the power */
	int stop_rc;
	/* what happened */
	bool limited; /* the rates */
	int8_t power;
	uint32_t starts; /* without the limits */
	enum fake_state state;
	bool ap;
	uint32_t connects;
	uint32_t disconnects;
	uint32_t scans;
	char ssid[33];
	char psk[65];
	enum wifi_security_type security;
	uint8_t channel;
};
extern struct fake_driver drv;
extern struct net_if *drv_sta, *drv_ap;

/* A start by the driver. Without the limits it is counted. */
void fake_start(void);

void fake_driver_reset(void);
void fake_joined(void);
void fake_failed(int status);
void fake_lost(void);
void fake_client(uint8_t last_of_mac, bool there);
void fake_net(const char *ssid, size_t len, int rssi, enum wifi_security_type security);

#endif
