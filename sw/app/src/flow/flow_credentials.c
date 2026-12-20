/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Credential slot matching (plan 30 section 4.4; SW-014). A credential is sent only when the
 * scheme, the normalised host and the port of the request equal those of the slot. Every other
 * case gives -EACCES. Pure C, no Zephyr include.
 */
#include <errno.h>
#include <string.h>

#include "flow_credentials.h"

int flow_cred_match(const struct flow_cred_slot *slot, const char *scheme, const char *authority)
{
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port;

	if ((slot == NULL) || (scheme == NULL) || (authority == NULL)) {
		return -EACCES;
	}
	if (strcmp(scheme, "https") != 0) {
		return -EACCES;
	}
	/* Userinfo, IPv6 literals and other malformed authorities fail normalisation. */
	if (flow_host_normalise(authority, FLOW_HTTPS_PORT, host, sizeof(host), &port) != 0) {
		return -EACCES;
	}
	if (flow_host_refused_fixed(host)) {
		return -EACCES;
	}
	if (port != slot->port) {
		return -EACCES;
	}
	if (strcmp(host, slot->host) != 0) {
		return -EACCES;
	}
	return 0;
}
