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

#include "http_request.h"

/* The stack of the thread, for identity_load. Only before net_server_start. */
k_thread_stack_t *net_server_stack(size_t *size);

/* After identity_load gave 0. Opens the port and starts the thread. 0 or a negative errno. */
int net_server_start(http_route route);

#endif /* LUMNAL_NET_SERVER_H */
