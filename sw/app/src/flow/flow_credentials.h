/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Credential slot matching (plan 30 sections 4.4 and 5.2; SW-014, SYS-041).
 * A flow names a slot; the slot holds the one host and port that may receive the credential.
 * Storage of slots is increment 1b. Pure C, no Zephyr include.
 */
#ifndef LUMNAL_FLOW_CREDENTIALS_H
#define LUMNAL_FLOW_CREDENTIALS_H

#include <stdint.h>

#include "flow_hosts.h"

/* The scheme of a slot is always https. host is stored normalised (lower case, no trailing dot). */
struct flow_cred_slot {
	char name[17];
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port;
};

/*
 * Returns 0 only when scheme is exactly "https", the authority normalises (userinfo is refused),
 * its host is not refused by the fixed set, and its port and host equal the slot's. Every other
 * case returns -EACCES, so the credential is not sent.
 */
int flow_cred_match(const struct flow_cred_slot *slot, const char *scheme, const char *authority);

#endif /* LUMNAL_FLOW_CREDENTIALS_H */
