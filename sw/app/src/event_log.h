/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The last events that matter for the safety of the device (SW-036; plan 39 section 4.11): in RAM,
 * a restart clears them. No text from outside and no secret. Any thread.
 */
#ifndef LUMNAL_EVENT_LOG_H
#define LUMNAL_EVENT_LOG_H

#include <stddef.h>
#include <stdint.h>

#define EVENT_LOG_MAX 32U

/* The web interface gets the numbers: a number keeps its meaning. */
enum event_kind {
	EV_LOGIN = 0,
	EV_LOGIN_WRONG = 1,
	EV_LOGIN_WAIT = 2, /* too many wrong passwords: refused for a time */
	EV_PASSWORD = 3,
	EV_TOKEN = 4,
	EV_NETWORK = 5,
	EV_JENKINS = 6,
	EV_RESET = 7,
	EV_JOINED = 8,
	EV_LOST = 9,
	EV_OLD_ON = 10, /* old encryption for the Jenkins connection (SW-038) */
	EV_OLD_OFF = 11,
	EV_UPDATE_STARTED = 12, /* a firmware update (SYS-029) */
	EV_UPDATE_OK = 13,	/* the new firmware stays */
	EV_UPDATE_BACK = 14,	/* the old firmware runs again */
	EV_UPDATE_REFUSED = 15,
	EV_UPDATE_CANCELLED = 16,
	EV_RADIO = 17, /* the limit of the radio failed; Wi-Fi was off for a time (SW-045) */
	EV_COUNT
};

struct event {
	uint32_t at_s; /* since the start; the last time when count is above 1 */
	uint16_t count;
	uint8_t kind; /* enum event_kind */
};

/* The same event again is no new entry. For the events that a stranger can cause (wrong passwords,
 * a lost network) this is also so when only such events are between them. So nobody without the
 * password can push the others out. */
void event_log_add(enum event_kind kind);
/* The newest first. The number of them. */
size_t event_log_read(struct event *to, size_t cap);

#endif /* LUMNAL_EVENT_LOG_H */
