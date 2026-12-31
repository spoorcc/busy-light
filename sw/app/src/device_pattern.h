/* SPDX-License-Identifier: Apache-2.0 */
/* The states of the device that the ring shows in the place of the flow (SYS-018; plan 39 section
 * 4.8). Each one is different without its colour. Pure C. */
#ifndef LUMNAL_DEVICE_PATTERN_H
#define LUMNAL_DEVICE_PATTERN_H

#include <stdint.h>

struct flow_frame; /* flow/flow_fx.h */

enum device_pattern {
	DP_NONE,
	DP_START,
	DP_NOT_SET_UP,
	DP_SETUP,
	DP_SETUP_FAILED,
	DP_CONNECTING,
	DP_READY,
	DP_CONN_LOST,
	DP_RESET,
	DP_UPDATE, /* a new firmware arrives (SYS-029) */
	DP_COUNT
};

/* f is clear. elapsed_ms: since the start of this pattern. */
void device_pattern_frame(enum device_pattern p, struct flow_frame *f, uint32_t elapsed_ms);

#endif /* LUMNAL_DEVICE_PATTERN_H */
