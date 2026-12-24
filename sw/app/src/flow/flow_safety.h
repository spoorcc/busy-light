/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The flash limit (SYS-057; annex section 10; docs/verification/reports/analysis-flash-limit.md).
 * Pure C. Every frame of the device passes here, once per tick, before the current limiter. No flow
 * and no setting changes it.
 */
#ifndef LUMNAL_FLOW_SAFETY_H
#define LUMNAL_FLOW_SAFETY_H

#include "flow_fx.h"

#define FLOW_FLASH_KEEP (FLOW_FLASH_CHANGES + 1U)
/* ring, arc_a, arc_b, centre and each LED; each for light and for red */
#define FLOW_FLASH_SIGNALS (2U * (4U + FLOW_LEDS))

/* Finds the turning points of one signal. */
struct flow_swing {
	uint16_t ref; /* the last peak or valley */
	uint8_t dir;
	uint8_t n;		      /* changes in the window */
	uint16_t at[FLOW_FLASH_KEEP]; /* their times, oldest first, low 16 bits */
};

struct flow_safety {
	bool started;
	uint32_t last_ms;
	struct flow_frame out; /* what the LEDs show now */
	struct flow_swing swing[FLOW_FLASH_SIGNALS];
};

enum flow_safety_result {
	FLOW_SAFETY_PASS, /* out is the new frame */
	FLOW_SAFETY_HELD  /* out is still the frame before */
};

void flow_safety_init(struct flow_safety *s);
/*
 * Call it for every frame, about every 20 ms. A frame that would make a fourth flash within one
 * second is held; a hold ends after one second at the latest. A device indication is not holdable:
 * it always passes and its changes count for the frames after it.
 */
enum flow_safety_result flow_safety_filter(struct flow_safety *s, uint32_t now_ms, bool holdable,
					   const struct flow_frame *in);

#endif /* LUMNAL_FLOW_SAFETY_H */
