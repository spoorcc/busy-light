/* SPDX-License-Identifier: Apache-2.0 */
/* See poll_lookup.h. */
#include "poll_lookup.h"

#include <stdbool.h>
#include <string.h>

#include <zephyr/kernel.h>

#define LOOPBACK 0x7F000001U /* 127.0.0.1 */

const struct flow_host_ctx poll_self = {0};

static bool name_refused(const char *host, const struct flow_host_ctx *self)
{
	if (IS_ENABLED(CONFIG_LUMNAL_POLL_LOOPBACK) && (strcmp(host, "localhost") == 0)) {
		return false;
	}
	return flow_host_refused(host, self);
}

static bool address_refused(uint32_t addr, const struct flow_host_ctx *self)
{
	if (IS_ENABLED(CONFIG_LUMNAL_POLL_LOOPBACK) && (addr == LOOPBACK)) {
		return false;
	}
	return flow_ipv4_refused(addr, self);
}

static bool ask(const char *host, uint32_t *addr)
{
	const struct zsock_addrinfo hints = {.ai_family = NET_AF_INET,
					     .ai_socktype = NET_SOCK_STREAM};
	struct zsock_addrinfo *list = NULL;
	bool found = false;

	if (zsock_getaddrinfo(host, NULL, &hints, &list) != 0) {
		return false;
	}
	for (const struct zsock_addrinfo *a = list; (a != NULL) && !found; a = a->ai_next) {
		if (a->ai_family == NET_AF_INET) {
			*addr = net_ntohl(net_sin(a->ai_addr)->sin_addr.s_addr);
			found = true;
		}
	}
	zsock_freeaddrinfo(list);
	return found;
}

enum poll_reason poll_lookup(const char *host, uint16_t port, const struct flow_host_ctx *self,
			     struct net_sockaddr_in *to)
{
	uint32_t addr = 0U;

	if (!flow_host_ipv4(host, &addr)) {
		if (name_refused(host, self)) {
			return POLL_ADDRESS;
		}
		if (!ask(host, &addr)) {
			return POLL_NAME;
		}
	}
	if (address_refused(addr, self)) {
		return POLL_ADDRESS;
	}
	*to = (struct net_sockaddr_in){.sin_family = NET_AF_INET, .sin_port = net_htons(port)};
	to->sin_addr.s_addr = net_htonl(addr);
	return POLL_OK;
}
