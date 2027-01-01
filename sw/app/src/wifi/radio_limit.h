/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The limited mode of the radio (SW-045; ADR-0054; plan 41 section 4.3): no 802.11b rates, and at
 * most RADIO_LIMIT_POWER. Pure C: the library of the chip is behind struct radio_limit_calls. One
 * thread at a time. In the full mode each function does nothing.
 */
#ifndef LUMNAL_RADIO_LIMIT_H
#define LUMNAL_RADIO_LIMIT_H

#include <stdbool.h>
#include <stdint.h>

#define RADIO_LIMIT_POWER 72	   /* 18 dBm, in steps of 0.25 dBm */
#define RADIO_LIMIT_AGAIN_MS 30000U /* after a failure */

/* 0 or a negative errno. */
struct radio_limit_calls {
	int (*stop)(void);
	int (*no_11b)(void); /* the station and the access point; only while the radio is stopped */
	int (*start)(void);
	int (*set_power)(int8_t power);
	int (*get_power)(int8_t *power); /* -ESHUTDOWN: the radio is stopped */
};

struct radio_limit {
	const struct radio_limit_calls *calls;
	bool full;
	bool on;     /* it runs with the limits */
	bool failed; /* since failed_ms */
	bool stuck;  /* the stop after a failure failed also */
	uint32_t failed_ms;
};

/*
 * Before each scan, join and access point: starts the radio with the limits when it does not run.
 * 0: go on. -EIO: a limit failed now, and the radio is stopped. -EBUSY: wait for the next try.
 */
int radio_limit_begin(struct radio_limit *l, uint32_t now_ms);

/* After each of them, and from time to time: the driver can change the power. 0 or -EIO as above. */
int radio_limit_look(struct radio_limit *l, uint32_t now_ms);

/* The next begin does not wait. */
void radio_limit_try_now(struct radio_limit *l);

/* Stops the radio, in each mode. */
int radio_limit_stop(struct radio_limit *l);

#endif /* LUMNAL_RADIO_LIMIT_H */
