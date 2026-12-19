/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Power-state port (ADR-0040, plan 30): outbound. The state that survives a reset (SW-007) and the
 * reset cause the platform reports at boot. The Zephyr adapter keeps the record in .rtc_noinit
 * (power_cap_hw.c). Pure C.
 *
 * reset_cause is placed here because boot reads it together with the stored record (plan 30, section
 * 3). ADR-0040 does not name it; confirm with the owner.
 */
#ifndef LUMNAL_PORTS_POWER_STATE_H
#define LUMNAL_PORTS_POWER_STATE_H

#include "power_cap.h"

struct power_state_port {
	void *user;
	enum power_reset_cause (*reset_cause)(void *user);
	/* Copies the stored record. The content may be invalid (power_cap_store_valid). */
	void (*load)(void *user, struct power_cap_store *out);
	/* Stores the record. The adapter writes it so that a reset during the write leaves it invalid. */
	void (*save)(void *user, const struct power_cap_store *s);
};

#endif /* LUMNAL_PORTS_POWER_STATE_H */
