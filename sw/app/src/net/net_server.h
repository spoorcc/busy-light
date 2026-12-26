/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The sockets and the thread for all requests to the device (SYS-003, SYS-034, SW-026; ADR-0044,
 * ADR-0047; plan 39 section 4.5). One connection at a time. It never touches the LEDs or the
 * watchdog.
 */
#ifndef LUMNAL_NET_SERVER_H
#define LUMNAL_NET_SERVER_H

#include <stddef.h>

#include <zephyr/kernel.h>

#include <zephyr/net/net_if.h>

#include "http_request.h"

/* NET_SETUP: HTTP in the setup network. NET_LAN: HTTPS in the network of the user. Never the two
 * at the same time, and never HTTP in the network of the user. */
enum net_mode { NET_OFF, NET_SETUP, NET_LAN };

struct net_routes {
	http_route lan;
	http_route setup; /* may be NULL without Wi-Fi */
};

/* The stack of the thread, for identity_load. Only before net_server_start. */
k_thread_stack_t *net_server_stack(size_t *size);

/* After identity_load gave 0. The mode is NET_OFF, or the one that net_server_mode gave before. */
void net_server_start(const struct net_routes *all);

/*
 * Any thread. The worker changes its port soon, after the connection that it has: within 5 s. While
 * the port cannot be opened, it tries again each second.
 * NET_SETUP: `iface` is the interface of the access point (setup_net.h). NET_LAN: `address` is the
 * address of the device, network order.
 */
void net_server_mode(enum net_mode mode, struct net_if *iface, uint32_t address);

#endif /* LUMNAL_NET_SERVER_H */
