/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The sockets and threads of the push receiver (SYS-003, SYS-034, SW-026; ADR-0044; plan 36 section
 * 4.4). It gives values to the flow engine only: it never touches the LEDs or the watchdog.
 */
#ifndef LUMNAL_PUSH_SERVER_H
#define LUMNAL_PUSH_SERVER_H

#include <stddef.h>

#include <zephyr/kernel.h>

/* The stack of the first worker, for identity_load. Only before push_server_start. */
k_thread_stack_t *push_server_stack(size_t *size);

/* After identity_load gave 0. Opens the port and starts the workers. 0 or a negative errno. */
int push_server_start(void);

#endif /* LUMNAL_PUSH_SERVER_H */
