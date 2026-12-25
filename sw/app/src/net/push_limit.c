/* SPDX-License-Identifier: Apache-2.0 */
/* See push_limit.h. */
#include "push_limit.h"

#include <errno.h>
#include <stdbool.h>

#include <zephyr/kernel.h>
#include <zephyr/net/socket.h>

#define READ_US 20U /* a guess for the ESP32-C3, not measured */

/* An entry is written and read only by its own worker; thread is set once. */
static struct limit {
	k_tid_t thread;
	bool on;
	bool started;
	uint32_t start_ms;
	uint32_t ms;
} limits[CONFIG_LUMNAL_PUSH_WORKERS];

/* NULL when this thread is not a worker. */
static struct limit *mine(void)
{
	k_tid_t self = k_current_get();

	for (size_t i = 0U; i < ARRAY_SIZE(limits); i++) {
		if (limits[i].thread == self) {
			return &limits[i];
		}
	}
	return NULL;
}

void push_limit_join(size_t index) { limits[index] = (struct limit){.thread = k_current_get()}; }

static void set(uint32_t ms, bool started)
{
	struct limit *l = mine();

	if (l != NULL) {
		l->ms = ms;
		l->started = started;
		l->start_ms = k_uptime_get_32();
		l->on = true;
	}
}

void push_limit_from_next_read(uint32_t ms) { set(ms, false); }

void push_limit_from_now(uint32_t ms) { set(ms, true); }

static bool is_over(void)
{
	struct limit *l = mine();
	uint32_t now = k_uptime_get_32();

	if ((l == NULL) || !l->on) {
		return false;
	}
	if (!l->started) {
		l->started = true;
		l->start_ms = now;
	}
	return (now - l->start_ms) >= l->ms;
}

/* The linker gives these names. */
ssize_t __real_z_impl_zsock_recvfrom(int sock, void *buf, size_t max_len, int flags,
				     struct net_sockaddr *src_addr, net_socklen_t *addrlen);
ssize_t __wrap_z_impl_zsock_recvfrom(int sock, void *buf, size_t max_len, int flags,
				     struct net_sockaddr *src_addr, net_socklen_t *addrlen);

ssize_t __wrap_z_impl_zsock_recvfrom(int sock, void *buf, size_t max_len, int flags,
				     struct net_sockaddr *src_addr, net_socklen_t *addrlen)
{
#if defined(CONFIG_ARCH_POSIX)
	/* The clock of the PC simulation stands still while code runs; a read takes time here. */
	if (mine() != NULL) {
		k_busy_wait(READ_US);
	}
#endif
	if (is_over()) {
		errno = ETIMEDOUT;
		return -1;
	}
	return __real_z_impl_zsock_recvfrom(sock, buf, max_len, flags, src_addr, addrlen);
}
