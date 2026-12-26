/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The time limits of a network thread below TLS (SW-026, SW-028, RV-050): a worker of the push
 * receiver, or the poll thread.
 *
 * The limits of a Zephyr socket are not enough: Mbed TLS reads warning alerts in a loop of its own,
 * and Zephyr looks at the time only when that loop ends. A client that sends without a pause
 * holds the worker for ever. TLS reads through zsock_recvfrom in the thread of the worker, so the
 * linker puts __wrap_z_impl_zsock_recvfrom of net_limit.c in its place (sw/app/CMakeLists.txt).
 * Other threads are not limited.
 *
 * zsock_connect of a TLS socket has no limit for the TCP part, and does not tell if TCP or TLS
 * failed. It calls zsock_connect again for the socket below it, and there a second wrapper sets the
 * limit and keeps the result.
 */
#ifndef LUMNAL_NET_LIMIT_H
#define LUMNAL_NET_LIMIT_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* The place of the poll thread, behind the workers of the push receiver. */
#define NET_LIMIT_POLL ((size_t)CONFIG_LUMNAL_PUSH_WORKERS)

/* The calling thread takes this place: a worker, or NET_LIMIT_POLL. It has no limit yet. */
void net_limit_join(size_t index);
/* Reads of this thread fail with ETIMEDOUT from ms after its next read. For the handshake. */
void net_limit_from_next_read(uint32_t ms);
/* Reads of this thread fail with ETIMEDOUT from ms after this call. */
void net_limit_from_now(uint32_t ms);

/* The next TLS connect of this thread has ms for its TCP part. Then it fails with ETIMEDOUT. */
void net_limit_connect(uint32_t ms);
/* The TCP part of that connect succeeded. */
bool net_limit_connected(void);

#endif /* LUMNAL_NET_LIMIT_H */
