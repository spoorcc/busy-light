/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Push handler (SYS-003, SYS-004, SYS-005; neutral body of ADR-0005 item 7). Pure C, no OS calls, no HTTP parsing:
 * the transport adapter (plan 31 step 2) gives the token, the body and the time, and sends back the code.
 *
 * Body: JSON with exactly one of "state" (running, success, unstable, failed, aborted) or "level" (an integer
 * from 0 to 1000, tenths of a percent). Order of checks: rate limit, token (constant time), size (1 KiB),
 * body. A request that is refused changes nothing.
 */
#ifndef LUMNAL_CORE_STATUS_PUSH_H
#define LUMNAL_CORE_STATUS_PUSH_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "core/status_state.h"

#define STATUS_PUSH_MAX_BODY 1024U /* SYS-005: more than 1 KiB is refused */
#define STATUS_PUSH_TOKEN_MAX 64U

enum status_push_code {
	STATUS_PUSH_OK = 200,
	STATUS_PUSH_BAD_REQUEST = 400,
	STATUS_PUSH_UNAUTHORIZED = 401,
	STATUS_PUSH_TOO_LARGE = 413,
	STATUS_PUSH_RATE_LIMITED = 429,
};

struct status_push {
	char token[STATUS_PUSH_TOKEN_MAX + 1U];
	size_t token_len;
	uint32_t max_per_window; /* the limit of [SYS-005] is set by the owner; passed in at init */
	uint32_t window_s;
	uint32_t window_start_s;
	uint32_t count;
	bool window_open;
	bool has_state;
	enum status_state state;
	bool has_level;
	uint16_t level_permille;
};

/* 0, or -EINVAL: empty or too long token, no requests allowed, or a zero window */
int status_push_init(struct status_push *p, const char *token, uint32_t max_per_window, uint32_t window_s);

/* Handles one push request. Returns a status code of enum status_push_code. */
int status_push_handle(struct status_push *p, uint32_t now_s, const char *token, size_t token_len,
		       const char *body, size_t body_len);

#endif /* LUMNAL_CORE_STATUS_PUSH_H */
