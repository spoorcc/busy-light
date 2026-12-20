/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Supply events port (ADR-0041, plan 30): inbound. The core owns this interface; a driving adapter
 * (the GPIO edge interrupts on the target) calls it when a supply edge happens. Pure C.
 *
 * Interrupt context: on_edge is called from an interrupt and only latches (SW-009, power_cap.h).
 */
#ifndef LUMNAL_PORTS_SUPPLY_EVENTS_H
#define LUMNAL_PORTS_SUPPLY_EVENTS_H

#include "power_cap.h"

struct supply_event_sink {
	void *ctx;
	void (*on_edge)(void *ctx, enum power_edge edge);
};

#endif /* LUMNAL_PORTS_SUPPLY_EVENTS_H */
