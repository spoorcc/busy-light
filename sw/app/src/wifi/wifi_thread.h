/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The thread that joins the network of the user (SW-030, SYS-012, SYS-018; ADR-0039; plan 39
 * section 4.2). It gives events and the time to wifi_plan, and does what the plan says: the radio,
 * the settings, the poll thread and the pattern on the ring. It never touches the LEDs or the
 * watchdog.
 */
#ifndef LUMNAL_WIFI_THREAD_H
#define LUMNAL_WIFI_THREAD_H

#include "wifi_port.h"

#define WIFI_NETS_MAX 16U
#define WIFI_HOST_MAX 24U /* lumnal-xxxxxx.local */

struct wifi_info {
	enum wifi_state state;
	enum wifi_reason reason;       /* of the last try that failed */
	char ssid[WIFI_SSID_MAX + 1U]; /* the network in use or in a try; empty: none */
	uint32_t address;	       /* network order; 0: none */
	bool scanning;
	char host[WIFI_HOST_MAX];
};

/* After app_start and poll_thread_start, one time. */
void wifi_thread_start(void);

/* All of these: any thread, after the start. */
void wifi_thread_info(struct wifi_info *to);

/* The networks of the last scan, the strongest first. The number of them. */
size_t wifi_thread_nets(struct wifi_net *to, size_t cap);
/* A new scan. 0, or -EBUSY: one runs, or the state has no scan. */
int wifi_thread_scan(void);

/* The form of the setup page. 0: the join begins. -EINVAL: a field is wrong. -EBUSY: not in
 * W_SETUP. -EIO: no random numbers. It makes the slow hash. */
int wifi_thread_setup(const struct wifi_login *l, const char *web_password);
/* The page showed the result: the setup network can stop. 0 or -EBUSY. */
int wifi_thread_setup_done(void);
/* The button was down for 5 s. True: the device is set up, and the caller must start "setup again"
 * (ADR-0039). False: the setup network starts or stays, or the press has no function now. */
bool wifi_thread_button(void);
/* Another network. 0, -EINVAL, or -EBUSY: not in W_ONLINE. */
int wifi_thread_change(const struct wifi_login *l);

#endif /* LUMNAL_WIFI_THREAD_H */
