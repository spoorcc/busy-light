/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The body of a push request (SYS-040; plan 36 section 4.2): one JSON object with one member,
 * {"state": "success"}, {"level": 42.5} or {"heartbeat": true}. Pure C. The input is untrusted.
 */
#ifndef LUMNAL_PUSH_BODY_H
#define LUMNAL_PUSH_BODY_H

#include <stddef.h>
#include <stdint.h>

#include "flow/flow_config.h"

enum push_kind { PUSH_STATE, PUSH_LEVEL, PUSH_HEARTBEAT };

struct push_event {
	enum push_kind kind;
	int32_t level;
	char state[FLOW_TEXT_MAX + 1U]; /* ends with a zero */
};

/* 0, or -EINVAL; then *out is not valid. */
int push_body_parse(const uint8_t *body, size_t len, struct push_event *out);

#endif /* LUMNAL_PUSH_BODY_H */
