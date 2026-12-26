/* SPDX-License-Identifier: Apache-2.0 */
/* See push_server.h. */
#include "push_server.h"

#include <errno.h>
#include <string.h>

#include <mbedtls/platform_util.h>
#include <mbedtls/ssl_ciphersuites.h>
#include <zephyr/logging/log.h>
#include <zephyr/net/socket.h>
#include <zephyr/net/tls_credentials.h>

#include "flow_thread.h"
#include "identity.h"
#include "net_limit.h"
#include "push_http.h"

LOG_MODULE_REGISTER(push, LOG_LEVEL_INF);

#define BACKLOG 4
#define PIECE 256U
#define DRAIN_MS 200U /* so that the client reads the answer before the connection ends */
#define FAULT_WAIT_MS 100
#define LOG_EVERY_MS 10000U

BUILD_ASSERT((CONFIG_NET_SOCKETS_TLS_CONNECT_TIMEOUT + CONFIG_LUMNAL_PUSH_REQUEST_MS) <= 5000,
	     "SW-026: a connection ends within 5 s");

static K_THREAD_STACK_ARRAY_DEFINE(stacks, CONFIG_LUMNAL_PUSH_WORKERS, CONFIG_LUMNAL_PUSH_STACK);
static struct k_thread threads[CONFIG_LUMNAL_PUSH_WORKERS];
static struct push_http requests[CONFIG_LUMNAL_PUSH_WORKERS];

static int listener = -1;
static K_MUTEX_DEFINE(turn); /* only one worker waits for a connection */

static K_MUTEX_DEFINE(shared); /* gate.window_ms, gate.count and refusals */
static struct push_gate gate;
static struct {
	uint32_t count;
	uint32_t logged_ms;
	bool logged;
} refusals;

/* ---- the port of push_http ---- */

static uint32_t port_now(void *user)
{
	ARG_UNUSED(user);
	return k_uptime_get_32();
}
static int port_push(void *user, const struct push_event *event)
{
	ARG_UNUSED(user);
	return flow_thread_push(event);
}
static void port_lock(void *user)
{
	ARG_UNUSED(user);
	(void)k_mutex_lock(&shared, K_FOREVER);
}
static void port_unlock(void *user)
{
	ARG_UNUSED(user);
	(void)k_mutex_unlock(&shared);
}
static const struct push_http_port port = {port_now, port_push, port_lock, port_unlock, NULL};

/* At most one line in 10 s, without anything that the client sent. */
static void note_refusal(int code)
{
	uint32_t count = 0U;
	uint32_t now;

	port_lock(NULL);
	now =
	    k_uptime_get_32(); /* in the lock: a time from before it can be older than logged_ms */
	refusals.count++;
	if (!refusals.logged || ((now - refusals.logged_ms) >= LOG_EVERY_MS)) {
		count = refusals.count;
		refusals.count = 0U;
		refusals.logged = true;
		refusals.logged_ms = now;
	}
	port_unlock(NULL);
	if (count > 0U) {
		LOG_WRN("%u requests refused, the last with %d", count, code);
	}
}

/* ---- one connection ---- */

/*
 * The next call on the socket ends at this time. Without the socket options, Zephyr waits for ever
 * for a silent client; net_limit is for a client that does not stop.
 */
static bool set_limit(int fd, uint32_t left_ms)
{
	struct zsock_timeval t = {.tv_sec = (int32_t)(left_ms / 1000U),
				  .tv_usec = (int32_t)((left_ms % 1000U) * 1000U)};

	net_limit_from_now(left_ms);
	return (left_ms > 0U) &&
	       (zsock_setsockopt(fd, ZSOCK_SOL_SOCKET, ZSOCK_SO_RCVTIMEO, &t, sizeof(t)) == 0) &&
	       (zsock_setsockopt(fd, ZSOCK_SOL_SOCKET, ZSOCK_SO_SNDTIMEO, &t, sizeof(t)) == 0);
}

/* The code of the answer, or 0: the time is over or the client is gone. */
static int read_request(int fd, struct push_http *r)
{
	uint8_t piece[PIECE];
	int code = 0;

	while ((code == 0) && set_limit(fd, push_http_left(r))) {
		ssize_t n = zsock_recv(fd, piece, sizeof(piece), 0);

		if (n <= 0) {
			break;
		}
		code = push_http_feed(r, piece, (size_t)n);
	}
	mbedtls_platform_zeroize(piece, sizeof(piece)); /* it can have the token */
	return code;
}

static bool send_answer(int fd, const struct push_http *r, int code)
{
	const char *text = push_http_answer(code);
	size_t rest = strlen(text);

	while ((rest > 0U) && set_limit(fd, push_http_left(r))) {
		ssize_t n = zsock_send(fd, text, rest, 0);

		if (n <= 0) {
			return false;
		}
		text = &text[n];
		rest -= (size_t)n;
	}
	return rest == 0U;
}

/* Reads and drops what the client still sends. */
static void drain(int fd, const struct push_http *r)
{
	uint8_t piece[PIECE];
	uint32_t end = k_uptime_get_32() + DRAIN_MS;
	int32_t left = (int32_t)DRAIN_MS;

	while ((left > 0) && set_limit(fd, MIN((uint32_t)left, push_http_left(r)))) {
		if (zsock_recv(fd, piece, sizeof(piece), 0) <= 0) {
			break;
		}
		left = (int32_t)(end - k_uptime_get_32());
	}
	mbedtls_platform_zeroize(piece, sizeof(piece)); /* a second request can have the token */
}

static void serve(int fd, struct push_http *r)
{
	int code;

	push_http_begin(r, &gate, &port);
	code = read_request(fd, r);
	if (code > 0) {
		if (code != 200) {
			note_refusal(code);
		}
		if (send_answer(fd, r, code) && (code != 200)) {
			drain(fd, r);
		}
	}
	(void)set_limit(fd, MAX(push_http_left(r), 1U)); /* the close sends a last record */
	(void)zsock_close(fd);
	mbedtls_platform_zeroize(r, sizeof(*r));
}

/* ---- the workers ---- */

static bool is_fault(int error)
{
	return (error == EBADF) || (error == ENOMEM) || (error == ENOBUFS) || (error == ENFILE) ||
	       (error == EMFILE);
}

static void run(void *request, void *index, void *c)
{
	ARG_UNUSED(c);
	net_limit_join(POINTER_TO_UINT(index));
	for (;;) {
		struct zsock_pollfd wait = {.fd = listener, .events = ZSOCK_POLLIN};
		int fd;

		/* Two workers in accept at the same time lose connections in Zephyr v4.5.0. */
		(void)k_mutex_lock(&turn, K_FOREVER);
		(void)zsock_poll(&wait, 1, -1);
		(void)k_mutex_unlock(&turn);
		net_limit_from_next_read(CONFIG_NET_SOCKETS_TLS_CONNECT_TIMEOUT);
		fd = zsock_accept(listener, NULL, NULL); /* with the handshake */
		if (fd >= 0) {
			serve(fd, request);
		} else if (is_fault(errno)) {
			k_msleep(FAULT_WAIT_MS);
		} else {
			/* a failed handshake, or the other worker has the connection */
		}
	}
}

k_thread_stack_t *push_server_stack(size_t *size)
{
	*size = K_THREAD_STACK_SIZEOF(stacks[0]);
	return stacks[0];
}

static int open_listener(void)
{
	static const sec_tag_t tags[] = {CONFIG_LUMNAL_PUSH_SEC_TAG};
	/* only this one, also when the poll of Jenkins brings more suites (plan 38 section 5.2) */
	static const int suites[] = {MBEDTLS_TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256};
	struct net_sockaddr_in addr = {.sin_family = NET_AF_INET,
				       .sin_port = net_htons(CONFIG_LUMNAL_PUSH_PORT)};
	int one = 1;
	int fd = zsock_socket(NET_AF_INET, NET_SOCK_STREAM, NET_IPPROTO_TLS_1_2);
	int rc = 0;

	if (fd < 0) {
		return -errno;
	}
	errno = EINVAL; /* zsock_inet_pton does not set it */
	if ((zsock_inet_pton(NET_AF_INET, CONFIG_LUMNAL_PUSH_ADDRESS, &addr.sin_addr) != 1) ||
	    (zsock_setsockopt(fd, ZSOCK_SOL_TLS, ZSOCK_TLS_SEC_TAG_LIST, tags, sizeof(tags)) !=
	     0) ||
	    (zsock_setsockopt(fd, ZSOCK_SOL_TLS, ZSOCK_TLS_CIPHERSUITE_LIST, suites,
			      sizeof(suites)) != 0) ||
	    (zsock_setsockopt(fd, ZSOCK_SOL_SOCKET, ZSOCK_SO_REUSEADDR, &one, sizeof(one)) != 0) ||
	    (zsock_bind(fd, (struct net_sockaddr *)&addr, sizeof(addr)) != 0) ||
	    (zsock_listen(fd, BACKLOG) != 0) ||
	    (zsock_fcntl(fd, ZVFS_F_SETFL, ZVFS_O_NONBLOCK) != 0)) {
		rc = -errno;
		(void)zsock_close(fd);
		return rc;
	}
	listener = fd;
	return 0;
}

int push_server_start(void)
{
	int rc = open_listener();

	if (rc != 0) {
		LOG_ERR("port %d of the push receiver: %d", CONFIG_LUMNAL_PUSH_PORT, rc);
		return rc;
	}
	push_gate_init(&gate, identity_get()->token);
	for (size_t i = 0U; i < ARRAY_SIZE(threads); i++) {
		(void)k_thread_create(&threads[i], stacks[i], K_THREAD_STACK_SIZEOF(stacks[i]), run,
				      &requests[i], UINT_TO_POINTER(i), NULL,
				      CONFIG_LUMNAL_PUSH_PRIORITY, 0U, K_NO_WAIT);
		(void)k_thread_name_set(&threads[i], "push");
	}
	LOG_INF("push receiver: https://%s:%d" PUSH_PATH ", fingerprint sha256//%s",
		CONFIG_LUMNAL_PUSH_ADDRESS, CONFIG_LUMNAL_PUSH_PORT, identity_get()->pin);
	return 0;
}
