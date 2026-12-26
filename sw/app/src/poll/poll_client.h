/* SPDX-License-Identifier: Apache-2.0 */
/* One poll of Jenkins, from the time to the answer (SYS-007, SYS-030, SYS-031, SW-014, SW-028;
 * plan 38 section 4.2). Only the poll thread, after net_limit_join(NET_LIMIT_POLL). */
#ifndef LUMNAL_POLL_CLIENT_H
#define LUMNAL_POLL_CLIENT_H

#include <stdbool.h>
#include <stdint.h>

#include "connection.h"
#include "poll_reason.h"

#define POLL_TOTAL_MS 20000U

struct poll_answer {
	const char *state; /* a constant; NULL when the poll failed */
	uint16_t http;	   /* the code of the answer; 0: none */
	bool login;	   /* the login went out, perhaps only a part of it */
};

/*
 * At most POLL_TOTAL_MS, without the lookup of the PC. c has passed connection_check, and does not
 * change during the call: Zephyr keeps a pointer to the certificate. again: the last poll failed
 * with POLL_CERT_DATE. same: asked just before the login goes out; false ends the poll with
 * POLL_ABANDONED.
 */
enum poll_reason poll_client_run(const struct connection *c, bool again, bool (*same)(void),
				 struct poll_answer *to);

#endif /* LUMNAL_POLL_CLIENT_H */
