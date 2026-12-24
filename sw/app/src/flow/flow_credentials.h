/* SPDX-License-Identifier: Apache-2.0 */
/* The binding of a credential slot to one server (SW-014). The secret itself is not here. */
#ifndef LUMNAL_FLOW_CREDENTIALS_H
#define LUMNAL_FLOW_CREDENTIALS_H

#include "flow_hosts.h"
#include "flow_types.h"

struct flow_cred_slot {
	char name[FLOW_ID_MAX + 1U];
	char host[FLOW_HOST_MAX + 1U]; /* as flow_host_normalise writes it; the scheme is https */
	uint16_t port;
};

/* 0 only for https and exactly the host and port of the slot, else -EACCES. */
int flow_cred_match(const struct flow_cred_slot *slot, const char *scheme, const char *authority);
/* The slot with this name, or NULL. */
const struct flow_cred_slot *flow_cred_find(const struct flow_cred_slot *slots, size_t n,
					    const char *name);

#endif /* LUMNAL_FLOW_CREDENTIALS_H */
