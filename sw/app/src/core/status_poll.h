/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Poll interval and due check (SYS-006: the interval is set between 5 s and 300 s, default 30 s). The failed-poll
 * counter (SYS-010) is not here yet. Pure C, no OS calls; time is given by the caller in seconds.
 */
#ifndef LUMNAL_CORE_STATUS_POLL_H
#define LUMNAL_CORE_STATUS_POLL_H

#include <stdbool.h>
#include <stdint.h>

#define STATUS_POLL_MIN_S 5U
#define STATUS_POLL_MAX_S 300U
#define STATUS_POLL_DEFAULT_S 30U
/* SYS-010: this many successive failed polls show the connection-error indication ([3] in the requirement) */
#define STATUS_POLL_FAIL_LIMIT 3U

struct status_poll {
	uint32_t interval_s;
	uint32_t last_s;
	bool started;
	uint32_t failures; /* successive failed polls, saturates at STATUS_POLL_FAIL_LIMIT */
};

/* 0, or -EINVAL when interval_s is outside 5 to 300 */
int status_poll_init(struct status_poll *p, uint32_t interval_s);

/* True before the first poll, and once the interval has passed since the last one */
bool status_poll_due(const struct status_poll *p, uint32_t now_s);

void status_poll_started(struct status_poll *p, uint32_t now_s);

/*
 * Records the result of a poll: ok is false for a timeout, a connection error, an HTTP status other than 2xx, an
 * answer that cannot be parsed, or a value the mapping cannot use (SYS-010). A success clears the count.
 */
void status_poll_finished(struct status_poll *p, bool ok);

/* True after STATUS_POLL_FAIL_LIMIT successive failures, until the next success. Polling goes on meanwhile. */
bool status_poll_in_error(const struct status_poll *p);

#endif /* LUMNAL_CORE_STATUS_POLL_H */
