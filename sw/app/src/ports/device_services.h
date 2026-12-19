/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Device services port (ADR-0040, plan 30): outbound. The watchdog (SW-010) and the time (SW-005).
 * The watchdog and the time are one port on purpose: two small functions do not justify two ports
 * yet (ADR-0040, consequences). The Zephyr adapter implements it with power_cap_hw.c and the kernel
 * clock. Pure C.
 */
#ifndef LUMNAL_PORTS_DEVICE_SERVICES_H
#define LUMNAL_PORTS_DEVICE_SERVICES_H

#include <stdint.h>

struct device_services_port {
	void *user;
	/* Starts the watchdog (SW-010). Returns 0 or -errno. */
	int (*wdt_start)(void *user);
	/* Feeds the watchdog. Called only from the loop pass. */
	void (*wdt_feed)(void *user);
	/* Milliseconds since boot. */
	uint32_t (*now_ms)(void *user);
};

#endif /* LUMNAL_PORTS_DEVICE_SERVICES_H */
