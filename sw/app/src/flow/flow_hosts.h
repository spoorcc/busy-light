/* SPDX-License-Identifier: Apache-2.0 */
/* Host rules of a flow (plan 30 sections 4.4 and 5.2, SW-014): pure functions, no network. */
#ifndef LUMNAL_FLOW_HOSTS_H
#define LUMNAL_FLOW_HOSTS_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define FLOW_HOST_MAX 64U
#define FLOW_OWN_NAMES 4U

/* What the device calls itself. own_ipv4: a.b.c.d is 0xaabbccdd; 0 when it has no address. */
struct flow_host_ctx {
	const char *own_names[FLOW_OWN_NAMES]; /* lower case; NULL: not used */
	uint32_t own_ipv4;
};

struct flow_host_entry {
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port;
};

/*
 * authority is "host" or "host:port" as in a URL. Writes the host in lower case without a trailing
 * dot, and the port or default_port. Returns 0, or -EINVAL for user information, an IPv6 literal,
 * an IPv4 address that is not four decimal numbers, a wrong host name or a wrong port.
 */
int flow_host_normalise(const char *authority, uint16_t default_port, char *host_out, size_t cap,
			uint16_t *port_out);

/*
 * Splits an http or https URL and normalises its authority. *path is the position of the path in
 * url (the end of the text when there is none). Returns 0 or -EINVAL.
 */
int flow_url_split(const char *url, bool *https, char *host_out, size_t cap, uint16_t *port_out,
		   size_t *path);

/* The four parts of an IPv4 address in canonical form; false for any other host. */
bool flow_host_ipv4(const char *host_norm, uint32_t *addr);

/* Addresses that a flow must never contact; also for the address after the name lookup. */
bool flow_ipv4_refused(uint32_t addr, const struct flow_host_ctx *self);
bool flow_host_refused(const char *host_norm, const struct flow_host_ctx *self);

/* Default deny: true only for an entry with the same host and port. */
bool flow_host_allowed(const struct flow_host_entry *list, size_t n, const char *host_norm,
		       uint16_t port);

#endif /* LUMNAL_FLOW_HOSTS_H */
