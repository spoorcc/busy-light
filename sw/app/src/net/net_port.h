/* SPDX-License-Identifier: Apache-2.0 */
/* The state of the port in the network of the user, for a firmware on trial (plan 40 section 4.4).
 */
#ifndef LUMNAL_NET_PORT_H
#define LUMNAL_NET_PORT_H

enum net_port {
	NET_PORT_NONE, /* the device has not joined a network */
	NET_PORT_CLOSED,
	NET_PORT_OPEN
};

/* Any thread. */
enum net_port net_server_port(void);

#endif /* LUMNAL_NET_PORT_H */
