/* SPDX-License-Identifier: Apache-2.0 */
/*
 * One radio (plan 39 sections 3 and 5.3): the only border between our code and the Wi-Fi of the
 * chip or of the simulation. Before wifi_thread_start only on(), from the main thread; then only
 * the Wi-Fi thread. No call blocks longer than 2 s, except on().
 */
#ifndef LUMNAL_WIFI_PORT_H
#define LUMNAL_WIFI_PORT_H

#include <stdbool.h>
#include <stdint.h>

#include <zephyr/net/net_if.h>

#include "wifi_plan.h"
#include "wifi_record.h"

struct wifi_net {
	char ssid[WIFI_SSID_MAX + 1U];
	int8_t rssi;
	uint8_t security; /* enum wifi_security */
};

struct wifi_port {
	/* SW-045: the radio mode, one time, before each other call. Without it: limited. */
	void (*full)(bool full);
	/* Starts the radio, scans, and waits at most 5 s with `pass`. 0 or a negative errno. */
	int (*on)(void (*pass)(void));
	int (*off)(void);
	void (*pass)(void); /* two times in a second: the work that an event left */
	int (*scan)(void);
	int (*ap)(const char *ssid, const char *password); /* NULL: off */
	/* False after a fault of the radio; then call ap() again. -EBUSY: not yet. */
	bool (*ap_there)(void);
	struct net_if *(*ap_iface)(void); /* of the access point; NULL: only the simulation */
	/* NULL: leave. The events of this join have the number `attempt`. */
	int (*join)(const struct wifi_login *login, uint32_t attempt);
	uint32_t (*address)(void);     /* of the station, network order; 0: none */
	uint32_t (*time_server)(void); /* from DHCP; 0: none */
	void (*mac)(uint8_t to[6]);
};

const struct wifi_port *wifi_port_get(void);

/* From the port, any thread. An event of an old attempt is dropped; 0: it has no attempt. */
void wifi_thread_event(enum wifi_event e, uint32_t attempt);
/* A network of the scan. It works before wifi_thread_start too. */
void wifi_thread_found(const struct wifi_net *net);

#endif /* LUMNAL_WIFI_PORT_H */
