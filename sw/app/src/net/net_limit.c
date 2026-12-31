/* SPDX-License-Identifier: Apache-2.0 */
/* See net_limit.h. */
#include "net_limit.h"

#include <errno.h>

#include <zephyr/kernel.h>
#include <zephyr/net/socket.h>

#define READ_US 90U /* measured on an ESP32-C3, 2026-12-31: 89 to 145 us in a flood of alerts */

#define PLACES (IS_ENABLED(CONFIG_LUMNAL_POLL) ? 2 : 1)

/* An entry is written and read only by its own thread; thread is set once. */
static struct limit {
	k_tid_t thread;
	bool on;
	bool started;
	bool waits; /* the limit is for zsock_poll too */
	uint32_t start_ms;
	uint32_t ms;
	uint32_t connect_ms; /* 0: no limit for the next connect */
	uint8_t connects;    /* calls of connect that run: the second is the TCP part */
	bool connected;
} limits[PLACES];

/* NULL when this thread has no place. */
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

void net_limit_join(size_t index) { limits[index] = (struct limit){.thread = k_current_get()}; }

static void set(uint32_t ms, bool handshake)
{
	struct limit *l = mine();

	if (l != NULL) {
		l->ms = ms;
		l->started = !handshake;
		l->waits = handshake;
		l->start_ms = k_uptime_get_32();
		l->on = true;
	}
}

void net_limit_from_next_read(uint32_t ms) { set(ms, true); }

void net_limit_from_now(uint32_t ms) { set(ms, false); }

void net_limit_off(void)
{
	struct limit *l = mine();

	if (l != NULL) {
		l->on = false;
	}
}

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

int __real_z_impl_zvfs_poll(struct zvfs_pollfd *fds, int nfds, int poll_timeout);
int __wrap_z_impl_zvfs_poll(struct zvfs_pollfd *fds, int nfds, int poll_timeout);

/* In a handshake, Zephyr waits here for the client; then it reads, and that read fails. */
int __wrap_z_impl_zvfs_poll(struct zvfs_pollfd *fds, int nfds, int poll_timeout)
{
	const struct limit *l = mine();
	int timeout = poll_timeout;

	if ((l != NULL) && l->on && l->waits) {
		uint32_t used = l->started ? (k_uptime_get_32() - l->start_ms) : 0U;
		int rest = (used < l->ms) ? (int)(l->ms - used) : 0;

		timeout = ((timeout < 0) || (timeout > rest)) ? rest : timeout;
	}
	return __real_z_impl_zvfs_poll(fds, nfds, timeout);
}

#if defined(CONFIG_LUMNAL_POLL)

void net_limit_connect(uint32_t ms)
{
	struct limit *l = mine();

	if (l != NULL) {
		l->connect_ms = ms;
		l->connected = false;
	}
}

bool net_limit_connected(void)
{
	const struct limit *l = mine();

	return (l != NULL) && l->connected;
}

int __real_z_impl_zsock_connect(int sock, const struct net_sockaddr *addr, net_socklen_t addrlen);
int __wrap_z_impl_zsock_connect(int sock, const struct net_sockaddr *addr, net_socklen_t addrlen);

/* With the time limit. The sockets of the PC report success when the limit ends the wait, so the
 * time decides (plan 38, trial T12). */
static int connect_tcp(struct limit *l, int sock, const struct net_sockaddr *addr,
		       net_socklen_t addrlen)
{
	uint32_t ms = l->connect_ms;
	struct zsock_timeval t = {.tv_sec = (int32_t)(ms / 1000U),
				  .tv_usec = (int32_t)((ms % 1000U) * 1000U)};
	uint32_t begin = k_uptime_get_32();
	int rc;

	l->connect_ms = 0U;
	if (zsock_setsockopt(sock, ZSOCK_SOL_SOCKET, ZSOCK_SO_SNDTIMEO, &t, sizeof(t)) != 0) {
		return -1;
	}
	rc = __real_z_impl_zsock_connect(sock, addr, addrlen);
	if ((k_uptime_get_32() - begin) >= ms) {
		errno = ETIMEDOUT;
		rc = -1;
	}
	l->connected = (rc == 0);
	return rc;
}

int __wrap_z_impl_zsock_connect(int sock, const struct net_sockaddr *addr, net_socklen_t addrlen)
{
	struct limit *l = mine();
	int rc;

	if ((l == NULL) || (l->connect_ms == 0U)) {
		return __real_z_impl_zsock_connect(sock, addr, addrlen);
	}
	l->connects++;
	rc = (l->connects == 2U) ? connect_tcp(l, sock, addr, addrlen)
				 : __real_z_impl_zsock_connect(sock, addr, addrlen);
	l->connects--;
	return rc;
}

#endif /* CONFIG_LUMNAL_POLL */
