/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-387, TC-358 (SYS-007, SYS-030, SW-014, SW-028; plan 38 M7c): one poll with sockets of the
 * test, which can fail and can be slow. As in Zephyr, an error of the time limit below TLS becomes
 * EIO.
 */
#include <errno.h>
#include <string.h>

#include <mbedtls/x509_crt.h>
#include <zephyr/net/socket.h>
#include <zephyr/net/tls_credentials.h>
#include <zephyr/ztest.h>

#include "net/net_limit.h"
#include "poll/poll_client.h"
#include "poll/poll_clock.h"
#include "poll/poll_http.h"
#include "poll/poll_lookup.h"

#define FD 7
#define BODY "{\"lastBuild\":{\"building\":false,\"result\":\"SUCCESS\"}}"
#define OK_UNTIL_CLOSE "HTTP/1.1 200 OK\r\n\r\n" BODY
#define LOGIN "Authorization: Basic cm9ib3Q6MTFhYTIy\r\n"

static struct connection c;
static struct poll_answer answer;

/* The server, the network, and what the client did. */
static struct {
	int clock_rc;
	uint32_t clock_ms;
	bool clock_again;
	enum poll_reason lookup;
	uint32_t lookup_ms;
	int add_rc;
	int socket_error;
	int fail_option; /* the name of the option that fails */
	bool tcp_fails;
	uint32_t flags[2];    /* of the certificates in the chain */
	uint32_t rsa_bits[2]; /* 0: another kind of key */
	bool no_ems;
	bool tls_fails;
	uint32_t connect_ms;
	bool changed; /* the connection changes during the handshake */
	int send_error;
	size_t takes; /* bytes for each send, 0: all */
	uint32_t send_ms;
	const char *text;
	size_t piece;
	uint32_t gap_ms; /* before each piece */
	bool silent;	 /* after the text; else it closes */
	int recv_error;	 /* after the text */
} server;

static struct {
	const uint8_t *cert;
	size_t cert_len;
	uint32_t adds;
	uint32_t deletes;
	uint32_t sockets;
	uint32_t closes;
	uint32_t options;
	char host[FLOW_HOST_MAX + 1U];
	int verify;
	bool permit_old;
	int depth; /* of the certificate that the client looks at */
	int (*flag_note)(void *ctx, mbedtls_x509_crt *crt, int depth, uint32_t *flags);
	void *flag_ctx;
	uint32_t tcp_limit;
	uint32_t limit_ms; /* the limits now */
	uint32_t recv_ms;
	uint32_t send_ms;
	uint32_t handshake_ms;
	char got[POLL_REQUEST_MAX];
	size_t got_len;
	const void *request; /* the buffers of the client */
	size_t at;
} seen;

/* ---- the other modules ---- */

const struct flow_host_ctx poll_self = {0};

int poll_clock_ready(const char *name, bool again, uint32_t limit_ms)
{
	zassert_str_equal(name, "time.example.com");
	zassert_equal(limit_ms, 7000U);
	zassert_equal(seen.limit_ms, POLL_TOTAL_MS, "the limit of the last poll is gone");
	server.clock_again = again;
	k_msleep((int32_t)server.clock_ms);
	return server.clock_rc;
}
enum poll_reason poll_lookup(const char *host, uint16_t port, const struct flow_host_ctx *self,
			     struct net_sockaddr_in *to)
{
	zassert_str_equal(host, "ci.example.com");
	zassert_equal(self, &poll_self);
	k_msleep((int32_t)server.lookup_ms);
	*to = (struct net_sockaddr_in){.sin_family = NET_AF_INET, .sin_port = net_htons(port)};
	to->sin_addr.s_addr = 0x01020304U;
	return server.lookup;
}
void net_limit_from_now(uint32_t ms) { seen.limit_ms = ms; }
void net_limit_from_next_read(uint32_t ms)
{
	zassert_true(ms > 0U);
	seen.handshake_ms = ms;
}
void net_limit_connect(uint32_t ms) { seen.tcp_limit = ms; }
bool net_limit_connected(void) { return !server.tcp_fails; }

int __wrap_tls_credential_add(sec_tag_t tag, enum tls_credential_type type, const void *cred,
			      size_t len)
{
	zassert_equal(tag, CONFIG_LUMNAL_POLL_SEC_TAG);
	zassert_equal(type, TLS_CREDENTIAL_CA_CERTIFICATE);
	if (server.add_rc == 0) {
		seen.adds++;
	}
	seen.cert = cred;
	seen.cert_len = len;
	return server.add_rc;
}
int __wrap_tls_credential_delete(sec_tag_t tag, enum tls_credential_type type)
{
	zassert_equal(tag, CONFIG_LUMNAL_POLL_SEC_TAG);
	zassert_equal(type, TLS_CREDENTIAL_CA_CERTIFICATE);
	zassert_equal(seen.closes, seen.sockets, "the socket uses the credential");
	seen.deletes++;
	return 0;
}

/* ---- the sockets ---- */

int __wrap_z_impl_zsock_socket(int family, int type, int proto)
{
	zassert_equal(family, NET_AF_INET);
	zassert_equal(type, NET_SOCK_STREAM);
	zassert_equal(proto, NET_IPPROTO_TLS_1_2);
	if (server.socket_error != 0) {
		errno = server.socket_error;
		return -1;
	}
	seen.sockets++;
	return FD;
}
int __wrap_z_impl_zsock_close(int fd)
{
	zassert_equal(fd, FD);
	zassert_true(seen.limit_ms > 0U);
	seen.closes++;
	return 0;
}
int __wrap_z_impl_zsock_setsockopt(int fd, int level, int name, const void *value,
				   net_socklen_t len)
{
	zassert_equal(fd, FD);
	if (level == ZSOCK_SOL_SOCKET) {
		const struct zsock_timeval *t = value;
		uint32_t ms = (uint32_t)((t->tv_sec * 1000) + (t->tv_usec / 1000));

		zassert_true(ms > 0U, "0 means: wait for ever");
		zassert_equal(ms, seen.limit_ms);
		if (name == ZSOCK_SO_RCVTIMEO) {
			seen.recv_ms = ms;
		} else {
			seen.send_ms = ms;
		}
		return 0;
	}
	zassert_equal(level, ZSOCK_SOL_TLS);
	if (name == server.fail_option) {
		errno = ENOMEM;
		return -1;
	}
	seen.options++;
	if (name == ZSOCK_TLS_HOSTNAME) {
		zassert_equal(len, strlen(value) + 1U);
		(void)memcpy(seen.host, value, len);
	} else if (name == ZSOCK_TLS_PEER_VERIFY) {
		seen.verify = *(const int *)value;
	} else if (name == ZSOCK_TLS_SEC_TAG_LIST) {
		zassert_equal(*(const sec_tag_t *)value, CONFIG_LUMNAL_POLL_SEC_TAG);
	} else if (name == ZSOCK_TLS_CIPHERSUITE_LIST) {
		zassert_equal(*(const int *)value, 0x1302, "TLS_AES_256_GCM_SHA384 is first");
	} else {
		const struct zsock_tls_cert_verify_cb *cb = value;

		zassert_equal(name, ZSOCK_TLS_CERT_VERIFY_CALLBACK);
		seen.flag_note = (int (*)(void *, mbedtls_x509_crt *, int, uint32_t *))cb->cb;
		seen.flag_ctx = cb->ctx;
	}
	return 0;
}
/* The handshake is not real here: sw/app/sim_tests has the real one. */
uint32_t __wrap_poll_cert_rsa_bits(const mbedtls_x509_crt *crt);
uint32_t __wrap_poll_cert_rsa_bits(const mbedtls_x509_crt *crt)
{
	ARG_UNUSED(crt);
	return server.rsa_bits[seen.depth];
}
void tls_policy_client(bool permit_old) { seen.permit_old = permit_old; }
bool tls_policy_client_refused(void) { return server.no_ems && !seen.permit_old; }
int __wrap_z_impl_zsock_connect(int fd, const struct net_sockaddr *addr, net_socklen_t len)
{
	const struct net_sockaddr_in *in = (const struct net_sockaddr_in *)addr;
	bool bad = false;

	zassert_equal(fd, FD);
	zassert_equal(len, sizeof(*in));
	zassert_equal(in->sin_addr.s_addr, 0x01020304U, "exactly the address that was checked");
	zassert_equal(net_ntohs(in->sin_port), 8443U);
	zassert_equal(seen.options, 5U);
	zassert_equal(seen.verify, ZSOCK_TLS_PEER_VERIFY_REQUIRED);
	zassert_true(seen.handshake_ms <= CONFIG_NET_SOCKETS_TLS_CONNECT_TIMEOUT);
	k_msleep((int32_t)server.connect_ms);
	if (server.tcp_fails) {
		errno = ETIMEDOUT;
		return -1;
	}
	for (int depth = 1; depth >= 0; depth--) {
		uint32_t flags = server.flags[depth];

		seen.depth = depth;
		zassert_ok(seen.flag_note(seen.flag_ctx, NULL, depth, &flags));
		bad = bad || (flags != 0U); /* Mbed TLS refuses the chain */
	}
	if (server.tls_fails || bad || (server.no_ems && !seen.permit_old)) {
		errno = ECONNABORTED;
		return -1;
	}
	return 0;
}
/* Waits like a TLS socket. false: the limit comes first. */
static bool wait(uint32_t ms, uint32_t limit)
{
	k_msleep((int32_t)MIN(ms, limit));
	if (ms >= limit) {
		errno = EIO;
		return false;
	}
	return true;
}
ssize_t __wrap_z_impl_zsock_sendto(int fd, const void *from, size_t n, int flags,
				   const struct net_sockaddr *addr, net_socklen_t len)
{
	zassert_equal(fd, FD);
	ARG_UNUSED(flags);
	ARG_UNUSED(addr);
	ARG_UNUSED(len);
	if (seen.request == NULL) {
		seen.request = from;
	}
	if (server.send_error != 0) {
		errno = server.send_error;
		return -1;
	}
	if (!wait(server.send_ms, seen.send_ms)) {
		return -1;
	}
	n = (server.takes > 0U) ? MIN(n, server.takes) : n;
	zassert_true((seen.got_len + n) < sizeof(seen.got));
	(void)memcpy(&seen.got[seen.got_len], from, n);
	seen.got_len += n;
	return (ssize_t)n;
}
ssize_t __wrap_z_impl_zsock_recvfrom(int fd, void *to, size_t max, int flags,
				     struct net_sockaddr *addr, net_socklen_t *len)
{
	size_t n = strlen(server.text) - seen.at;

	zassert_equal(fd, FD);
	ARG_UNUSED(flags);
	ARG_UNUSED(addr);
	ARG_UNUSED(len);
	if (n == 0U) {
		if (server.silent) {
			(void)wait(UINT32_MAX, seen.recv_ms);
			return -1;
		}
		errno = server.recv_error;
		return (server.recv_error != 0) ? -1 : 0;
	}
	if (!wait(server.gap_ms, seen.recv_ms)) {
		return -1;
	}
	n = MIN(n, (server.piece > 0U) ? MIN(server.piece, max) : max);
	(void)memcpy(to, &server.text[seen.at], n);
	seen.at += n;
	return (ssize_t)n;
}

/* ---- */

static bool same(void)
{
	zassert_equal(seen.got_len, 0U, "asked before the login goes out");
	return !server.changed;
}

/* One poll, and what must be true after each. */
static uint32_t poll(enum poll_reason expected, uint16_t http)
{
	uint32_t from = k_uptime_get_32();
	uint32_t ms;

	(void)memset(&seen, 0, sizeof(seen));
	zassert_equal(poll_client_run(&c, false, same, &answer), expected);
	ms = k_uptime_get_32() - from;
	zassert_equal(answer.http, http, "%u", answer.http);
	zassert_equal(answer.state != NULL, expected == POLL_OK);
	zassert_equal(seen.closes, seen.sockets);
	zassert_equal(seen.deletes, seen.adds);
	zassert_true(ms <= (POLL_TOTAL_MS + 50U), "%u ms", ms);
	zassert_equal(answer.login, seen.request != NULL);
	if (seen.request != NULL) {
		const uint8_t *p = seen.request;

		for (size_t i = 0U; i < POLL_REQUEST_MAX; i++) {
			zassert_equal(p[i], 0U, "the login stays in RAM");
		}
	}
	return ms;
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	(void)memset(&server, 0, sizeof(server));
	server.lookup = POLL_OK;
	server.text = OK_UNTIL_CLOSE;
	c = (struct connection){.url = "https://CI.example.com:8443/job/lamp",
				.user = "robot",
				.token = "11aa22",
				.time_server = "time.example.com",
				.cert_len = 900U,
				.cert = {0x30U}};
	zassert_ok(connection_check(&c));
}

ZTEST(poll_client, test_good)
{
	poll(POLL_OK, 200U);
	zassert_str_equal(answer.state, "success");
	zassert_str_equal(seen.host, "ci.example.com");
	zassert_equal(seen.tcp_limit, 3000U);
	zassert_not_null(strstr(seen.got, LOGIN));
	zassert_not_null(strstr(seen.got, "\r\nHost: ci.example.com:8443\r\n"));
	server.piece = 1U;
	server.takes = 1U;
	poll(POLL_OK, 200U);
}

/* Zephyr keeps a pointer to the certificate, so each poll adds and deletes its own. */
ZTEST(poll_client, test_two_certificates)
{
	poll(POLL_OK, 200U);
	zassert_equal(seen.cert, c.cert);
	zassert_equal(seen.cert_len, 900U);
	zassert_equal(seen.adds, 1U);
	c.cert_len = 1400U;
	poll(POLL_OK, 200U);
	zassert_equal(seen.cert_len, 1400U);
}

ZTEST(poll_client, test_time)
{
	server.clock_rc = -POLL_TIME;
	poll(POLL_TIME, 0U);
	zassert_equal(seen.sockets, 0U);
	server.clock_rc = 0;
	(void)memset(&seen, 0, sizeof(seen));
	zassert_equal(poll_client_run(&c, true, same, &answer), POLL_OK);
	zassert_true(server.clock_again);
}

ZTEST(poll_client, test_lookup)
{
	server.lookup = POLL_NAME;
	poll(POLL_NAME, 0U);
	server.lookup = POLL_ADDRESS;
	poll(POLL_ADDRESS, 0U);
	zassert_equal(seen.sockets, 0U, "no connection to a refused address");
}

/* The handshake gets what is left (RV-052 finding 6). */
ZTEST(poll_client, test_a_slow_lookup_and_the_handshake)
{
	poll(POLL_OK, 200U);
	zassert_equal(seen.handshake_ms, 4500U, "a busy board needs up to 3.5 s and more");
	server.lookup_ms = 16000U;
	poll(POLL_OK, 200U);
	zassert_equal(seen.tcp_limit, 3000U);
	zassert_within(seen.handshake_ms, 1000U, 30U);
	server.lookup_ms = 19000U;
	poll(POLL_OK, 200U);
	zassert_true((seen.tcp_limit + seen.handshake_ms) <= 1001U);
}

ZTEST(poll_client, test_no_connection)
{
	server.tcp_fails = true;
	poll(POLL_CONNECT, 0U);
	server.tcp_fails = false;
	server.tls_fails = true;
	poll(POLL_TLS, 0U);
	server.tls_fails = false;
	server.socket_error = ENOMEM;
	poll(POLL_TLS, 0U);
	server.socket_error = 0;
	server.add_rc = -ENOMEM;
	poll(POLL_TLS, 0U);
	zassert_equal(seen.sockets, 0U);
	server.add_rc = 0;
	for (int name = ZSOCK_TLS_SEC_TAG_LIST; name <= ZSOCK_TLS_CERT_VERIFY_CALLBACK; name++) {
		if ((name == ZSOCK_TLS_SEC_TAG_LIST) || (name == ZSOCK_TLS_HOSTNAME) ||
		    (name == ZSOCK_TLS_PEER_VERIFY) || (name == ZSOCK_TLS_CIPHERSUITE_LIST) ||
		    (name == ZSOCK_TLS_CERT_VERIFY_CALLBACK)) {
			server.fail_option = name;
			poll(POLL_TLS, 0U);
			zassert_equal(seen.got_len, 0U);
		}
	}
}

ZTEST(poll_client, test_certificate)
{
	server.flags[1] = MBEDTLS_X509_BADCERT_EXPIRED; /* the authority */
	poll(POLL_CERT_DATE, 0U);
	server.flags[0] = MBEDTLS_X509_BADCERT_CN_MISMATCH;
	poll(POLL_CERT_NAME, 0U);
	server.flags[1] = MBEDTLS_X509_BADCERT_NOT_TRUSTED;
	poll(POLL_AUTHORITY, 0U);
	zassert_equal(seen.got_len, 0U, "no login");
	server.flags[0] = 0U;
	server.flags[1] = 0U;
	server.tls_fails = true;
	poll(POLL_TLS, 0U); /* no flag of the poll before */
}

/* TC-400 */
ZTEST(poll_client, test_rsa_keys)
{
	static const struct {
		uint32_t bits;
		enum poll_reason strict;
		enum poll_reason permitted;
	} keys[] = {{3000U, POLL_OK, POLL_OK},
		    {2999U, POLL_OLD, POLL_OK},
		    {2048U, POLL_OLD, POLL_OK},
		    {2047U, POLL_WEAK, POLL_WEAK},
		    {1024U, POLL_WEAK, POLL_WEAK}};

	for (size_t i = 0U; i < ARRAY_SIZE(keys); i++) {
		for (int depth = 0; depth < 2; depth++) {
			server.rsa_bits[0] = 4096U;
			server.rsa_bits[1] = 4096U;
			server.rsa_bits[depth] = keys[i].bits;
			c.old = false;
			poll(keys[i].strict, (keys[i].strict == POLL_OK) ? 200U : 0U);
			zassert_equal(seen.got_len != 0U, keys[i].strict == POLL_OK, "the login");
			c.old = true;
			poll(keys[i].permitted, (keys[i].permitted == POLL_OK) ? 200U : 0U);
			zassert_equal(seen.got_len != 0U, keys[i].permitted == POLL_OK);
		}
	}
	server.flags[0] = MBEDTLS_X509_BADCERT_CN_MISMATCH;
	poll(POLL_CERT_NAME, 0U); /* a permission does not help */
}

ZTEST(poll_client, test_without_extended_master_secret)
{
	server.no_ems = true;
	poll(POLL_OLD, 0U);
	zassert_equal(seen.got_len, 0U, "no login");
	c.old = true;
	poll(POLL_OK, 200U);
}

ZTEST(poll_client, test_change_during_the_handshake)
{
	server.changed = true;
	poll(POLL_ABANDONED, 0U);
	zassert_equal(seen.sockets, 1U);
	zassert_equal(seen.got_len, 0U, "no byte of the login goes out");
}

ZTEST(poll_client, test_answers)
{
	static const struct {
		const char *text;
		enum poll_reason reason;
		uint16_t http;
	} rows[] = {{"HTTP/1.1 401 X\r\n\r\n", POLL_LOGIN, 401U},
		    {"HTTP/1.1 403 X\r\n\r\n", POLL_PERMISSION, 403U},
		    {"HTTP/1.1 404 X\r\n\r\n", POLL_NOT_FOUND, 404U},
		    {"HTTP/1.1 302 X\r\nLocation: https://evil/\r\n\r\n", POLL_REDIRECT, 302U},
		    {"HTTP/1.1 503 X\r\n\r\n", POLL_HTTP, 503U},
		    {"HTTP/1.1 200 X\r\n\r\n{}", POLL_NOT_A_JOB, 200U},
		    {"HTTP/1.1 200 X\r\n\r\n<html>", POLL_ANSWER, 200U},
		    {"HTTP/1.1 200 X\r\nContent-Length: 99\r\n\r\n{}", POLL_ANSWER, 200U},
		    {"", POLL_ANSWER, 0U}};

	for (size_t i = 0U; i < ARRAY_SIZE(rows); i++) {
		server.text = rows[i].text;
		poll(rows[i].reason, rows[i].http);
		zassert_equal(seen.sockets, 1U, "one connection, also after a redirect");
	}
}

ZTEST(poll_client, test_broken_connection)
{
	server.text = "HTTP/1.1 200 X\r\n\r\n" BODY;
	server.recv_error = ECONNRESET;
	poll(POLL_ANSWER, 200U); /* not the end of the body */
	server.send_error = ECONNRESET;
	poll(POLL_ANSWER, 0U);
	server.send_error = EAGAIN;
	poll(POLL_TIMEOUT, 0U);
}

ZTEST(poll_client, test_slow_servers)
{
	server.text = "";
	server.silent = true;
	zassert_within(poll(POLL_TIMEOUT, 0U), 5000U, 50U);
	server.text = "HTTP/1.1 200 X\r\n\r\n" BODY;
	zassert_within(poll(POLL_TIMEOUT, 200U), 5000U, 50U);
	server.piece = 1U;
	server.gap_ms = 400U;
	zassert_within(poll(POLL_TIMEOUT, 0U), 5000U, 50U);
	server.gap_ms = 0U;
	server.takes = 1U;
	server.send_ms = 100U;
	zassert_within(poll(POLL_TIMEOUT, 0U), 5000U, 50U);
}

/* Each step uses all its time: the poll still ends within 20 s. */
ZTEST(poll_client, test_the_limit_of_all_steps)
{
	server.clock_ms = 7000U;
	server.lookup_ms = 5000U;
	server.connect_ms = 5000U;
	server.silent = true;
	server.text = "";
	zassert_within(poll(POLL_TIMEOUT, 0U), POLL_TOTAL_MS, 50U);
	server.lookup_ms = 11000U;
	server.connect_ms = 0U;
	server.tcp_fails = true;
	poll(POLL_CONNECT, 0U);
	zassert_within(seen.tcp_limit, 2000U, 50U, "the smaller of the limit and the rest");
	server.lookup_ms = 13000U; /* the lookup of the PC has no limit */
	poll(POLL_CONNECT, 0U);
	zassert_equal(seen.tcp_limit, 0U);
}

ZTEST_SUITE(poll_client, NULL, NULL, before, NULL, NULL);
