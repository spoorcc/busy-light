/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The sockets of the setup network (SW-026, SYS-012; plan 39 section 4.5): the setup page and the
 * name server. Zephyr accepts a packet for each own address on each interface, so the address alone
 * does not keep the network of the user away. These sockets have the interface of the access point.
 */
#ifndef LUMNAL_SETUP_NET_H
#define LUMNAL_SETUP_NET_H

#include <stdbool.h>
#include <stdint.h>

#include <zephyr/net/net_if.h>
#include <zephyr/net/net_ip.h>

/* The address of the device in the setup network, network order. */
uint32_t setup_net_address(void);

/* A bound socket, ZSOCK_SOCK_STREAM or ZSOCK_SOCK_DGRAM. iface NULL: only the simulation, which
 * has the sockets of the PC. The socket, or a negative errno. */
int setup_net_socket(int type, uint16_t port, struct net_if *iface);

/* The sender is in the setup network. */
bool setup_net_member(const struct net_sockaddr_in *from);

/* The name server, one thread. */
int setup_dns_open(struct net_if *iface); /* 0 or a negative errno */
void setup_dns_close(void);
/* Waits at most `ms` for a question and answers it. */
void setup_dns_wait(uint32_t ms);

#endif /* LUMNAL_SETUP_NET_H */
