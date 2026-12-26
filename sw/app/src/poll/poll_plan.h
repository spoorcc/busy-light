/* SPDX-License-Identifier: Apache-2.0 */
/*
 * When the next poll starts (SYS-006, SYS-010, SW-028; plan 38 section 4.5). Pure C. Only the poll
 * thread uses it.
 */
#ifndef LUMNAL_POLL_PLAN_H
#define LUMNAL_POLL_PLAN_H

#include <stdbool.h>
#include <stdint.h>

#include "poll_reason.h"

#define POLL_LOGINS_MAX 3U
#define POLL_WAIT_LOGIN_MS 240000U /* below the 5 min of FLOW_STALE_MS: no false "stale" */
#define POLL_WAIT_FAILED_MS 300000U
#define POLL_GAP_MS 2000U /* between the starts of two polls */
#define POLL_STOPPED UINT32_MAX

/* All zero: no poll yet, the first one starts at once. */
struct poll_plan {
	uint32_t start_ms; /* of the last poll */
	uint32_t wait_ms;  /* after start_ms */
	uint8_t refused;   /* logins refused since the last good poll */
	bool polled;	   /* start_ms and wait_ms are valid */
};

/* The user saved the connection: poll soon, and count the refused logins again from zero. */
void poll_plan_connection(struct poll_plan *p);

/* Another flow: poll soon, but not after a refused login. */
void poll_plan_flow(struct poll_plan *p);

/* The poll that started at start_ms gave this result. login: the login went out. */
/* NOLINTNEXTLINE(bugprone-easily-swappable-parameters): the order of plan 38 section 5.2 */
void poll_plan_done(struct poll_plan *p, uint32_t start_ms, uint32_t interval_ms,
		    enum poll_reason reason, bool login);

/* Milliseconds to the next poll; 0: now; POLL_STOPPED: not before poll_plan_connection. */
uint32_t poll_plan_wait(const struct poll_plan *p, uint32_t now_ms);

#endif /* LUMNAL_POLL_PLAN_H */
