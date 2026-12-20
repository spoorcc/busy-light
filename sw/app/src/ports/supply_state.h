/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Supply state port (ADR-0041, plan 30): outbound. The core reads the supply state and asks the
 * platform to arm and disarm the supply edge events. The Zephyr adapter implements it with the GPIO
 * pins CC_OK_1A5, GATE_OK_RB and FAULT_N (SW-009). Pure C.
 *
 * Deviation from ADR-0041, to confirm: arm and disarm are part of this port, not a separate port. They
 * belong to the same pins, and a separate port would hold one function. See plan 30, section 7.
 */
#ifndef LUMNAL_PORTS_SUPPLY_STATE_H
#define LUMNAL_PORTS_SUPPLY_STATE_H

#include <stdbool.h>

#include "ports/supply_events.h"

struct supply_state_port {
	void *user;
	/* Configures the inputs (SW-009). Returns 0 or -errno. */
	int (*prepare)(void *user);
	/* CC_OK_1A5: advertised current is 1.5 A or more. A failed read is false. */
	bool (*advertised_high)(void *user);
	/* GATE_OK_RB and FAULT_N both high (ADR-0036). A failed read is false. */
	bool (*supply_good)(void *user);
	/* Installs the edge interrupts; each edge calls sink->on_edge. The adapter keeps the sink pointer
	 * until disarm. Returns 0 or -errno. */
	int (*arm)(void *user, const struct supply_event_sink *sink);
	/* Removes the edge interrupts of an earlier arm. */
	void (*disarm)(void *user);
};

#endif /* LUMNAL_PORTS_SUPPLY_STATE_H */
