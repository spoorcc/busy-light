/* SPDX-License-Identifier: Apache-2.0 */
/* The time of day for the check of a certificate (SYS-031; plan 38 section 4.4). Only the poll
 * thread uses it. */
#ifndef LUMNAL_POLL_CLOCK_H
#define LUMNAL_POLL_CLOCK_H

#include <stdbool.h>
#include <stdint.h>

/*
 * Asks the time server (host or host:port, as connection_check permits it) when that is necessary.
 * again: the last poll failed with POLL_CERT_DATE. 0 when there is a time, also an old one;
 * -POLL_TIME when there is none. It starts no question after limit_ms.
 */
int poll_clock_ready(const char *server, bool again, uint32_t limit_ms);

/* The user saved the connection: the next poll asks for the time, also when there is one. */
void poll_clock_forget(void);

#endif /* LUMNAL_POLL_CLOCK_H */
