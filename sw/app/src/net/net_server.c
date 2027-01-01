/* SPDX-License-Identifier: Apache-2.0 */
/* See net_server.h. */
#include "net_server.h"

#include <errno.h>

#include <mbedtls/platform_util.h>
#include <mbedtls/ssl_ciphersuites.h>
#include <zephyr/logging/log.h>
#include <zephyr/net/socket.h>
#include <zephyr/net/tls_credentials.h>

#include "flow_thread.h"
#include "identity.h"
#include "net_limit.h"
#include "net_port.h"
#include "push_http.h"
#include "setup_net.h"
#include "supervision.h"
#include "update/update_job.h"

LOG_MODULE_REGISTER(net_server, LOG_LEVEL_INF);

#define BACKLOG 4
#define PIECE 256U
#define DRAIN_MS 200U	     /* so that the client reads the answer before the connection ends */
#define THEN_WAIT_MS 500     /* the radio sends the answer before the network stops */
#define ANSWER_HEAD_MAX 768U /* the page has a long security policy */
#define FAULT_WAIT_MS 100
#if defined(CONFIG_LUMNAL_WIFI)
#define BODY_MAX 4096U /* the certificate of a Jenkins server (SW-032) */
#else
#define BODY_MAX PUSH_BODY_MAX
#endif
#define OPEN_AGAIN_MS 1000
#define MODE_LOOK_MS 200 /* a change of the mode while nobody connects */
#define LOG_EVERY_MS 10000U

BUILD_ASSERT((CONFIG_LUMNAL_PUSH_HANDSHAKE_MS + CONFIG_LUMNAL_PUSH_REQUEST_MS) <= 5000,
	     "SW-026: a connection ends within 5 s");
/* Zephyr has one limit for the server and the poll, so the shorter one is that of net_limit. */
BUILD_ASSERT(CONFIG_LUMNAL_PUSH_HANDSHAKE_MS <= CONFIG_NET_SOCKETS_TLS_CONNECT_TIMEOUT);

/* One connection at a time (ADR-0047, owner decision D120). */
static struct connection {
	int fd;
	uint32_t begin_ms; /* the end of the handshake */
	uint8_t piece[PIECE];
	size_t len; /* bytes in piece */
	size_t at;  /* the first one that no request has */
} conn;

static K_THREAD_STACK_DEFINE(stack, CONFIG_LUMNAL_PUSH_STACK);
static struct k_thread thread;
static struct http_request request;
static uint8_t body[BODY_MAX];
static struct net_routes routes;
static int listener = -1;

struct mode {
	enum net_mode mode;
	struct net_if *iface;
	uint32_t address;
	uint32_t number; /* a new one for each change */
};
static struct k_spinlock mode_lock;
static struct mode wanted;	    /* under the lock */
static struct mode now;		    /* only the worker */
static atomic_t opened;		    /* the number of the mode that has a port; 0: none */
static K_SEM_DEFINE(changed, 0, 1); /* a new mode, when there is no listener */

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
static const struct push_http_port port = {port_now, port_push, NULL};

/* At most one line in 10 s, without anything that the client sent. */
static void note_refusal(int code)
{
	uint32_t now = k_uptime_get_32();

	refusals.count++;
	if (!refusals.logged || ((now - refusals.logged_ms) >= LOG_EVERY_MS)) {
		LOG_WRN("%u requests refused, the last with %d", refusals.count, code);
		refusals.count = 0U;
		refusals.logged = true;
		refusals.logged_ms = now;
	}
}

/* ---- one connection ---- */

/* Milliseconds to the end of the connection, 0 when it is over. */
static uint32_t time_left(void)
{
	uint32_t used = k_uptime_get_32() - conn.begin_ms;

	return (used < (uint32_t)CONFIG_LUMNAL_PUSH_REQUEST_MS)
		   ? ((uint32_t)CONFIG_LUMNAL_PUSH_REQUEST_MS - used)
		   : 0U;
}

/*
 * The next call on the socket ends at this time. Without the socket options, Zephyr waits for ever
 * for a silent client; net_limit is for a client that does not stop.
 */
static bool set_limit(uint32_t ms)
{
	struct zsock_timeval t = {.tv_sec = (int32_t)(ms / 1000U),
				  .tv_usec = (int32_t)((ms % 1000U) * 1000U)};

	net_limit_from_now(ms);
	return (ms > 0U) &&
	       (zsock_setsockopt(conn.fd, ZSOCK_SOL_SOCKET, ZSOCK_SO_RCVTIMEO, &t, sizeof(t)) ==
		0) &&
	       (zsock_setsockopt(conn.fd, ZSOCK_SOL_SOCKET, ZSOCK_SO_SNDTIMEO, &t, sizeof(t)) == 0);
}

/* The code of the answer, or 0: the time is over or the client is gone. The first byte must come
 * in first_ms. */
static int read_request(uint32_t first_ms)
{
	uint32_t limit = first_ms;

	for (;;) {
		size_t used = 0U;
		ssize_t n;
		int code =
		    http_request_feed(&request, &conn.piece[conn.at], conn.len - conn.at, &used);

		conn.at += used;
		if (code != 0) {
			return code;
		}
		if (used > 0U) {
			limit = UINT32_MAX; /* the request has begun */
		}
		if (!set_limit(MIN(limit, time_left()))) {
			return 0;
		}
		n = zsock_recv(conn.fd, conn.piece, sizeof(conn.piece), 0);
		if (n <= 0) {
			return 0;
		}
		conn.len = (size_t)n;
		conn.at = 0U;
	}
}

static bool send_all(const uint8_t *from, size_t len)
{
	while ((len > 0U) && set_limit(time_left())) {
		ssize_t n = zsock_send(conn.fd, from, len, 0);

		if (n <= 0) {
			return false;
		}
		from = &from[n];
		len -= (size_t)n;
	}
	return len == 0U;
}

static bool send_answer(void)
{
	static char head[ANSWER_HEAD_MAX];
	size_t len = http_answer_head(&request, head, sizeof(head));

	return (len > 0U) && send_all((const uint8_t *)head, len) &&
	       ((request.answer.type == NULL) || send_all(request.answer.body, request.answer.len));
}

/* Reads and drops what the client still sends. */
static void drain(void)
{
	uint32_t end = k_uptime_get_32() + DRAIN_MS;
	int32_t left = (int32_t)DRAIN_MS;

	while ((left > 0) && set_limit(MIN((uint32_t)left, time_left()))) {
		if (zsock_recv(conn.fd, conn.piece, sizeof(conn.piece), 0) <= 0) {
			break;
		}
		left = (int32_t)(end - k_uptime_get_32());
	}
}

static void (*then)(void); /* of the last answer, for the end of the connection */

/* One request and its answer. True: the connection can have one more. */
static bool serve_one(uint32_t first_ms)
{
	int code;

	http_request_begin(&request, (now.mode == NET_LAN) ? routes.lan : routes.setup, body,
			   sizeof(body));
	code = read_request(first_ms);
	if (code == 0) {
		return false;
	}
	if (code >= 400) {
		note_refusal(code);
	}
	then = request.answer.then;
	if (!send_answer()) {
		return false;
	}
	if (request.answer.keep) {
		return true;
	}
	if (code >= 400) {
		drain();
	}
	return false;
}

static void serve(int fd)
{
	uint32_t first_ms = CONFIG_LUMNAL_NET_FIRST_MS;

	conn.fd = fd;
	conn.begin_ms = k_uptime_get_32();
	conn.len = 0U;
	conn.at = 0U;
	then = NULL;
	while (serve_one(first_ms)) {
		first_ms = CONFIG_LUMNAL_NET_NEXT_MS;
	}
	(void)set_limit(MAX(time_left(), 1U)); /* the close sends a last record */
	(void)zsock_close(fd);
	/* they can have the token */
	mbedtls_platform_zeroize(&conn, sizeof(conn));
	mbedtls_platform_zeroize(&request, sizeof(request));
	mbedtls_platform_zeroize(body, sizeof(body));
	if (then != NULL) {
		k_msleep(THEN_WAIT_MS);
		then();
	}
}

/* ---- the worker ---- */

static bool is_fault(int error)
{
	return (error == EBADF) || (error == ENOMEM) || (error == ENOBUFS) || (error == ENFILE) ||
	       (error == EMFILE);
}

/* TLS, for the network of the user. */
static int open_tls(uint32_t address)
{
	static const sec_tag_t tags[] = {CONFIG_LUMNAL_PUSH_SEC_TAG};
	/* SW-038. TLS 1.3 takes the first suite of the client that is in this list. Many browsers
	 * put AES-128 first, so the list has only AES-256 for TLS 1.3. */
	static const int suites[] = {MBEDTLS_TLS1_3_AES_256_GCM_SHA384,
				     MBEDTLS_TLS_ECDHE_ECDSA_WITH_AES_256_GCM_SHA384,
				     MBEDTLS_TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256};
	struct net_sockaddr_in addr = {.sin_family = NET_AF_INET,
				       .sin_port = net_htons(CONFIG_LUMNAL_PUSH_PORT)};
	int one = 1;
	int fd = zsock_socket(NET_AF_INET, NET_SOCK_STREAM, NET_IPPROTO_TLS_1_2);
	int rc;

	if (fd < 0) {
		return -errno;
	}
	addr.sin_addr.s_addr = address;
	if ((zsock_setsockopt(fd, ZSOCK_SOL_TLS, ZSOCK_TLS_SEC_TAG_LIST, tags, sizeof(tags)) !=
	     0) ||
	    (zsock_setsockopt(fd, ZSOCK_SOL_TLS, ZSOCK_TLS_CIPHERSUITE_LIST, suites,
			      sizeof(suites)) != 0) ||
	    (zsock_setsockopt(fd, ZSOCK_SOL_SOCKET, ZSOCK_SO_REUSEADDR, &one, sizeof(one)) != 0) ||
	    (zsock_bind(fd, (struct net_sockaddr *)&addr, sizeof(addr)) != 0)) {
		rc = -errno;
		(void)zsock_close(fd);
		return rc;
	}
	return fd;
}

/* The socket, or a negative errno. */
static int open_listener(const struct mode *m)
{
	int fd = (m->mode == NET_LAN)
		     ? open_tls(m->address)
		     : setup_net_socket(NET_SOCK_STREAM, CONFIG_LUMNAL_SETUP_PORT, m->iface);
	int rc;

	if (fd < 0) {
		return fd;
	}
	if ((zsock_listen(fd, BACKLOG) != 0) ||
	    (zsock_fcntl(fd, ZVFS_F_SETFL, ZVFS_O_NONBLOCK) != 0)) {
		rc = -errno;
		(void)zsock_close(fd);
		return rc;
	}
	return fd;
}

static void note_open(int rc)
{
	static int before;
	int port_of = (now.mode == NET_LAN) ? CONFIG_LUMNAL_PUSH_PORT : CONFIG_LUMNAL_SETUP_PORT;

	if (rc >= 0) {
		LOG_INF("port %d is open", port_of);
	} else if (rc != before) {
		LOG_ERR("port %d does not open: %d", port_of, rc);
	} else {
		/* the same error as before */
	}
	before = rc;
}

/*
 * The listener becomes that of the wanted mode. A connection that has not ended can keep the port
 * in use for a while, also with SO_REUSEADDR (tests/setup_net): so the worker tries it again.
 */
static void follow_mode(void)
{
	k_spinlock_key_t key = k_spin_lock(&mode_lock);
	struct mode m = wanted;

	k_spin_unlock(&mode_lock, key);
	if (m.number != now.number) {
		if (listener >= 0) {
			(void)zsock_close(listener);
		}
		listener = -1;
		now = m;
	}
	if ((listener < 0) && (now.mode != NET_OFF)) {
		listener = open_listener(&now);
		note_open(listener);
	}
	(void)atomic_set(&opened, (listener >= 0) ? (atomic_val_t)now.number : 0);
}

/* A client in the setup network, or any client that made the TLS connection. */
static void take_client(void)
{
	struct net_sockaddr_in from = {0};
	net_socklen_t len = sizeof(from);
	int fd;

	if (now.mode == NET_LAN) {
		net_limit_from_next_read(CONFIG_LUMNAL_PUSH_HANDSHAKE_MS);
	}
	fd = zsock_accept(listener, (struct net_sockaddr *)&from, &len); /* with the handshake */
	net_limit_off(); /* the wait for the next client has no limit */
	if (fd < 0) {
		if (is_fault(errno)) {
			k_msleep(FAULT_WAIT_MS);
		}
		return; /* else a failed handshake */
	}
	if ((now.mode == NET_SETUP) && !setup_net_member(&from)) {
		(void)zsock_close(fd);
		return;
	}
	serve(fd);
}

static void run(void *a, void *b, void *c)
{
	ARG_UNUSED(a);
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	net_limit_join(NET_LIMIT_SERVER);
	for (;;) {
		struct zsock_pollfd wait = {.events = ZSOCK_POLLIN};
		bool more; /* the check of a firmware file goes on */
		int ready;

		supervision_alive(SV_SERVER);
		more = update_job_server_pass();
		follow_mode();
		if (listener < 0) {
			(void)k_sem_take(&changed, more ? K_NO_WAIT : K_MSEC(OPEN_AGAIN_MS));
			continue;
		}
		wait.fd = listener;
		ready = zsock_poll(&wait, 1, more ? 0 : MODE_LOOK_MS);
		if ((ready > 0) && ((wait.revents & ZSOCK_POLLIN) != 0)) {
			take_client();
		} else if (ready != 0) {
			/* The port has an error, for example the radio stopped. The next poll would
			 * not wait, and no other thread would run. A new socket, after a wait. */
			(void)zsock_close(listener);
			listener = -1;
			k_msleep(FAULT_WAIT_MS);
		} else {
			/* nobody connects */
		}
	}
}

/* ---- any thread ---- */

void net_server_mode(enum net_mode mode, struct net_if *iface, uint32_t address)
{
	k_spinlock_key_t key = k_spin_lock(&mode_lock);

	/* the same again: the listener stays */
	if ((mode != wanted.mode) || (iface != wanted.iface) || (address != wanted.address)) {
		wanted = (struct mode){mode, iface, address, wanted.number + 1U};
	}
	k_spin_unlock(&mode_lock, key);
	k_sem_give(&changed);
}

enum net_port net_server_port(void)
{
	k_spinlock_key_t key = k_spin_lock(&mode_lock);
	bool lan = wanted.mode == NET_LAN;
	bool open = atomic_get(&opened) == (atomic_val_t)wanted.number;

	k_spin_unlock(&mode_lock, key);
	if (!lan) {
		return NET_PORT_NONE;
	}
	return open ? NET_PORT_OPEN : NET_PORT_CLOSED;
}

k_thread_stack_t *net_server_stack(size_t *size)
{
	*size = K_THREAD_STACK_SIZEOF(stack);
	return stack;
}

void net_server_start(const struct net_routes *all)
{
	routes = *all;
	push_http_init(identity_get()->token, &port);
	(void)k_thread_create(&thread, stack, K_THREAD_STACK_SIZEOF(stack), run, NULL, NULL, NULL,
			      CONFIG_LUMNAL_PUSH_PRIORITY, 0U, K_NO_WAIT);
	(void)k_thread_name_set(&thread, "net");
	LOG_INF("push receiver: port %d, " PUSH_PATH ", fingerprint sha256//%s",
		CONFIG_LUMNAL_PUSH_PORT, identity_get()->pin);
}
