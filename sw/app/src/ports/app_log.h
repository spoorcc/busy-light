/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Logging of the application (ADR-0041, plan 30): a utility, not a port. The application calls one
 * plain function that the composition root supplies; the core names no logging API. Pure C.
 */
#ifndef LUMNAL_PORTS_APP_LOG_H
#define LUMNAL_PORTS_APP_LOG_H

#include <stdint.h>

enum app_event {
	APP_EVENT_STARTED = 0,      /* a = reset cause, b = 1 when the cap is locked */
	APP_EVENT_CAP_CHANGED,      /* a = cap level, b = LED budget in microamps */
	APP_EVENT_LOCKED,           /* SW-007 lock in force; sent once per start */
	APP_EVENT_WDT_START_FAILED  /* a = error code (as uint32_t) */
};

typedef void (*app_log_fn)(enum app_event ev, uint32_t a, uint32_t b);

#endif /* LUMNAL_PORTS_APP_LOG_H */
