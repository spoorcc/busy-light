/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The time limit of a worker, checked at each read below TLS (SW-026, RV-050).
 *
 * The limits of a Zephyr socket are not enough: Mbed TLS reads warning alerts in a loop of its own,
 * and Zephyr looks at the time only when that loop ends. A client that sends without a pause
 * holds the worker for ever. TLS reads through zsock_recvfrom in the thread of the worker, so the
 * linker puts __wrap_z_impl_zsock_recvfrom of push_limit.c in its place (sw/app/CMakeLists.txt).
 * Other threads are not limited.
 */
#ifndef LUMNAL_PUSH_LIMIT_H
#define LUMNAL_PUSH_LIMIT_H

#include <stddef.h>
#include <stdint.h>

/* The calling thread is worker index (less than CONFIG_LUMNAL_PUSH_WORKERS). It has no limit yet.
 */
void push_limit_join(size_t index);
/* Reads of this worker fail with ETIMEDOUT from ms after its next read. For the handshake. */
void push_limit_from_next_read(uint32_t ms);
/* Reads of this worker fail with ETIMEDOUT from ms after this call. */
void push_limit_from_now(uint32_t ms);

#endif /* LUMNAL_PUSH_LIMIT_H */
