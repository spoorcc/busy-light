/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The thread that asks Jenkins, the connection that it uses, and the last result (SYS-006, SYS-007,
 * SYS-010, SW-028, SW-029; plan 38 sections 4.1 and 4.5). It gives values to the flow engine only:
 * it never touches the LEDs or the watchdog.
 */
#ifndef LUMNAL_POLL_THREAD_H
#define LUMNAL_POLL_THREAD_H

#include <stdbool.h>
#include <stdint.h>

#include "connection.h"
#include "flow/flow_desc.h"
#include "poll_cert.h"
#include "poll_reason.h"

struct poll_info {
	char url[CONNECTION_URL_MAX + 1U]; /* empty: there is no connection */
	char user[CONNECTION_TEXT_MAX + 1U];
	char time_server[CONNECTION_TEXT_MAX + 1U];
	bool token; /* there is one; its text never leaves this module */
	bool old;   /* the permission for old encryption */
	struct poll_cert_info cert;
	enum poll_reason reason; /* of the last poll with this connection */
	uint16_t http;
	char state[FLOW_TEXT_MAX + 1U]; /* of the last good poll; empty: none */
	uint32_t age_ms;		/* of the last poll; 0 with POLL_NEVER */
	uint8_t tries_left;		/* refused logins until the polls stop */
};

/* After cfg_service_init(CFG_CONNECTION) and flow_thread_start, one time: takes the stored
 * connection and starts the thread. */
void poll_thread_start(void);

/*
 * Any thread, after the start. Fills the fields that the user left empty (connection_keep), checks
 * and stores. 0: the connection is in use, and a result of the old one no longer counts. Else a
 * negative enum connection_error, and nothing changed. *c is erased in all cases.
 */
int poll_thread_set(struct connection *c);

/* Any thread, after the start: no more polls, and the area is wiped. 0, or -EROFS: nothing changed.
 */
int poll_thread_remove(void);

/*
 * Any thread (plan 39 section 4.2). false: the device has no network. Then no poll starts, and the
 * result of a running one does not count. With CONFIG_LUMNAL_WIFI the start is false.
 * dhcp_time_server: network order, 0: none. It is used when the user gave no time server.
 */
void poll_thread_online(bool online, uint32_t dhcp_time_server);

/* Any thread, after the start: the user permits old encryption for the server (SW-038). */
bool poll_thread_old(void);

/* Any thread, after the start. */
void poll_thread_info(struct poll_info *to);

#endif /* LUMNAL_POLL_THREAD_H */
