/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Port of the poll application (ADR-0040): the core asks for one answer of a status source. The adapter (plan 31
 * step 3) implements it with HTTPS; the tests use a fake. The core owns the port; no Zephyr header here.
 */
#ifndef LUMNAL_PORTS_STATUS_FETCH_H
#define LUMNAL_PORTS_STATUS_FETCH_H

#include <stddef.h>

struct status_fetch_port {
	/*
	 * Fetches the answer into buf (cap bytes) and sets *len. Returns 0, or a negative errno: a timeout, a
	 * connection error, an HTTP status other than 2xx (SYS-010), or -EMSGSIZE when the answer is larger than cap.
	 */
	int (*fetch)(void *user, char *buf, size_t cap, size_t *len);
	void *user;
};

#endif /* LUMNAL_PORTS_STATUS_FETCH_H */
