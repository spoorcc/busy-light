/* SPDX-License-Identifier: Apache-2.0 */
/* The states of the device that the ring shows in the place of the flow (SYS-018; plan 39 section
 * 4.8). */
#ifndef LUMNAL_DEVICE_PATTERN_H
#define LUMNAL_DEVICE_PATTERN_H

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
	DP_COUNT
};

#endif /* LUMNAL_DEVICE_PATTERN_H */
