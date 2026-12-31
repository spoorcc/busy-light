/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The rule for a firmware on trial (SYS-029; plan 40 section 4.4): it stays when it was healthy for
 * 20 s without a gap, and goes back 25 s after its start. The way back then ends within 60 s. Pure
 * C; the main loop uses it.
 */
#ifndef LUMNAL_UPDATE_CONFIRM_H
#define LUMNAL_UPDATE_CONFIRM_H

#include <stdbool.h>
#include <stdint.h>

#define CONFIRM_HEALTHY_MS 20000U
#define CONFIRM_LIMIT_MS 25000U /* after the start */
#define CONFIRM_AGAIN_MS 1000U	/* after a write that failed */

struct confirm_seen {
	bool healthy;	/* the light and both network threads run */
	bool network;	/* the device has joined one */
	bool port_open; /* of the server, for the user's network */
};

enum confirm_do {
	CONFIRM_NOTHING, /* it is not on trial */
	CONFIRM_WAIT,
	CONFIRM_NOW,	/* write the confirmation, then call update_confirm_done */
	CONFIRM_RESTART /* the bootloader puts the old firmware back */
};

struct update_confirm {
	bool trial;
	bool healthy;
	bool failed; /* a write */
	uint32_t start_ms;
	uint32_t healthy_ms; /* since then */
	uint32_t failed_ms;
};

/* now_ms: as near to the start as possible. */
void update_confirm_init(struct update_confirm *c, bool trial, uint32_t now_ms);
/* Each pass of the main loop. After CONFIRM_RESTART the answer stays. */
enum confirm_do update_confirm_step(struct update_confirm *c, const struct confirm_seen *seen,
				    uint32_t now_ms);
void update_confirm_done(struct update_confirm *c, bool ok, uint32_t now_ms);

#endif
