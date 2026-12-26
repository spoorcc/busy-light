/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The networks around the simulated radio, and their part of the panel (plan 39 section 6.2;
 * SYS-012, SYS-037; native_sim only). No radio and no socket here, so ztest runs it.
 */
#ifndef LUMNAL_SIM_WIFI_H
#define LUMNAL_SIM_WIFI_H

#include <stdbool.h>
#include <stddef.h>

#include "wifi/wifi_port.h"
#include "wifi/wifi_thread.h"

#define SIM_WIFI_JSON_MAX 512U
#define SIM_WIFI_NETS 4U
/* The simulation starts as a device that is set up, unless it runs with --new. */
#define SIM_WIFI_HOME "Home"
#define SIM_WIFI_PASSWORD "correct horse"
#define SIM_WIFI_WEB_PASSWORD "simulation"

enum sim_wifi_mode {
	SIM_WIFI_OK,
	SIM_WIFI_REFUSES, /* as a router with another password */
	SIM_WIFI_NO_ADDRESS,
	SIM_WIFI_GONE,
	SIM_WIFI_MODES
};

struct sim_wifi_net {
	struct wifi_net net;
	const char *password;
	enum sim_wifi_mode mode;
};

/* Any thread. False: there is no such network. */
bool sim_wifi_find(const char *ssid, struct sim_wifi_net *to);
bool sim_wifi_get(size_t index, struct sim_wifi_net *to);

/* The answer of a join: WE_JOINED, WE_REFUSED or WE_NOT_FOUND. */
enum wifi_event sim_wifi_join(const struct wifi_login *login);

/* {"net": "Home", "mode": "ok" | "refuses" | "no_address" | "gone"}. 0 or -EINVAL. */
int sim_wifi_post(char *json, size_t len);

/* The length, or -ENOMEM. */
int sim_wifi_json(char *buf, size_t len, const struct wifi_info *info);

#endif /* LUMNAL_SIM_WIFI_H */
