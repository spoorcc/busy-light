/* SPDX-License-Identifier: Apache-2.0 */
/* The binding of a credential slot to one server, see flow_credentials.h (SW-014). */
#include "flow_credentials.h"

#include <errno.h>
#include <string.h>

#define PORT_HTTPS 443U

int flow_cred_match(const struct flow_cred_slot *slot, const char *scheme, const char *authority)
{
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port;

	if ((slot->host[0] == '\0') || (strcmp(scheme, "https") != 0) ||
	    (flow_host_normalise(authority, PORT_HTTPS, host, sizeof(host), &port) != 0) ||
	    (strcmp(host, slot->host) != 0) || (port != slot->port)) {
		return -EACCES;
	}
	return 0;
}

const struct flow_cred_slot *flow_cred_find(const struct flow_cred_slot *slots, size_t n,
					    const char *name)
{
	for (size_t i = 0U; i < n; i++) {
		if ((name[0] != '\0') && (strcmp(slots[i].name, name) == 0)) {
			return &slots[i];
		}
	}
	return NULL;
}
