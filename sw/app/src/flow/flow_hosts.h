/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Host names and addresses of a flow (plan 30 sections 4.4 and 5.2; SW-014, SYS-041, SYS-007).
 * Pure C, no Zephyr include, no network: the connect-time check of the address (DNS rebinding)
 * and the redirect rules belong to the network adapter of increment 1b.
 *
 * A host is normalised before any comparison: lower case, one trailing dot removed, default port
 * applied. Only dotted decimal IPv4 is accepted as an address; IPv6 literals, userinfo ('@') and
 * every other IPv4 spelling are rejected.
 */
#ifndef LUMNAL_FLOW_HOSTS_H
#define LUMNAL_FLOW_HOSTS_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define FLOW_HOST_MAX 64U /* host name without the trailing dot */
#define FLOW_HTTPS_PORT 443U
#define FLOW_OWN_NAMES_MAX 4U

/* What the device calls itself: its host names and its IPv4 address (0 when not set). */
struct flow_host_ctx {
	const char *own_names[FLOW_OWN_NAMES_MAX];
	uint32_t own_ipv4;
};

/* One approved host of the allow-list (normalised host and port). */
struct flow_host_entry {
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port;
};

/*
 * authority is "host[:port]" as in a URL without userinfo. Writes the normalised host (NUL
 * terminated) into host_out and the port into port_out. Returns 0, or -EINVAL when the host is
 * empty or longer than FLOW_HOST_MAX, when a character is not in [A-Za-z0-9.-], when a label is
 * empty or longer than 63, when an all-numeric name is not a canonical dotted quad, when the port
 * is not 1 to 65535 in decimal digits, or when cap is too small.
 */
int flow_host_normalise(const char *authority, uint16_t default_port, char *host_out, size_t cap,
			uint16_t *port_out);

/* True for loopback, link-local, multicast, "this network", broadcast and "localhost" names. */
bool flow_host_refused_fixed(const char *host_norm);

/* True when the normalised host is refused: the fixed set above, the device's own names and its
 * own address, or a NULL host. self may be NULL (then only the fixed set applies). */
bool flow_host_refused(const char *host_norm, const struct flow_host_ctx *self);

/* True when an entry of the list has this normalised host and this port. n == 0 gives false. */
bool flow_host_allowed(const struct flow_host_entry *list, size_t n, const char *host_norm,
		       uint16_t port);

#endif /* LUMNAL_FLOW_HOSTS_H */
