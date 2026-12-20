/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Port of the poll application (ADR-0041): the core asks for one answer of a status source, already in domain
 * terms. The adapter (adapters/status_source.c) fetches the bytes, decodes them and implements this port; the tests
 * use a fake. The core owns the port; no Zephyr header and no wire format here.
 */
#ifndef LUMNAL_PORTS_STATUS_FETCH_H
#define LUMNAL_PORTS_STATUS_FETCH_H

#include "core/status_state.h"

struct status_fetch_port {
	/*
	 * Fetches one answer into *out. Returns 0, or a negative errno: a timeout, a connection error, an HTTP status
	 * other than 2xx (SYS-010), an answer too large for the adapter, or an answer the adapter cannot map. Any
	 * non-zero result is a failed poll; *out is then not used.
	 */
	int (*fetch)(void *user, struct status_answer *out);
	void *user;
};

#endif /* LUMNAL_PORTS_STATUS_FETCH_H */
