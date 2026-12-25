/* SPDX-License-Identifier: Apache-2.0 */
/* The address of a host, by the rules of SW-014 (plan 38 section 4.2). */
#ifndef LUMNAL_POLL_LOOKUP_H
#define LUMNAL_POLL_LOOKUP_H

#include <stdint.h>

#include <zephyr/net/socket.h>

#include "flow/flow_hosts.h"
#include "poll_reason.h"

/* What the device calls itself. In the simulation it is not known: all zero. */
extern const struct flow_host_ctx poll_self;

/* host: as flow_host_normalise writes it. POLL_OK and *to: the first IPv4 address, checked. The
 * caller must connect to exactly this address. Else POLL_NAME or POLL_ADDRESS. */
enum poll_reason poll_lookup(const char *host, uint16_t port, const struct flow_host_ctx *self,
			     struct net_sockaddr_in *to);

#endif /* LUMNAL_POLL_LOOKUP_H */
