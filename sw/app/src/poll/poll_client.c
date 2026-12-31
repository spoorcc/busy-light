/* SPDX-License-Identifier: Apache-2.0 */
/* See poll_client.h. */
#include "poll_client.h"

#include <errno.h>
#include <string.h>

#include <mbedtls/platform_util.h>
#include <mbedtls/ssl_ciphersuites.h>
#include <mbedtls/x509_crt.h>
#include <zephyr/kernel.h>
#include <zephyr/net/socket.h>
#include <zephyr/net/tls_credentials.h>

#include "jenkins_body.h"
#include "net/net_limit.h"
#include "net/tls/tls_policy.h"
#include "poll_cert.h"
#include "poll_clock.h"
#include "poll_http.h"
#include "poll_lookup.h"

#define TIME_MS 7000U
#define TCP_MS 3000U
#define ANSWER_MS 5000U
#define PIECE 256U

/* The TCP of Zephyr has only this limit; the sockets of the PC have the one of net_limit_connect.
 */
BUILD_ASSERT(CONFIG_NET_SOCKETS_CONNECT_TIMEOUT <= TCP_MS);
BUILD_ASSERT((TIME_MS + 5000U + TCP_MS + CONFIG_NET_SOCKETS_TLS_CONNECT_TIMEOUT) < POLL_TOTAL_MS,
	     "SW-028: time is left for the answer");

/* Buffers of the only thread that polls; zero between two polls. */
static struct poll_http http;
static char request[POLL_REQUEST_MAX];
/* Of the last handshake; the TLS context keeps a pointer to it. */
static struct {
	uint32_t flags;
	uint32_t rsa_bits; /* the shortest RSA key of the chain; UINT32_MAX: none */
	uint32_t rsa_min;
} chain;

/* Milliseconds to the end, 0 when it is over. */
static uint32_t left(int64_t end)
{
	int64_t ms = end - k_uptime_get();

	return (ms > 0) ? (uint32_t)ms : 0U;
}

/* The next call on the socket ends at this time (see set_limit in net_server.c). */
static bool set_limit(int fd, uint32_t ms)
{
	struct zsock_timeval t = {.tv_sec = (int32_t)(ms / 1000U),
				  .tv_usec = (int32_t)((ms % 1000U) * 1000U)};

	net_limit_from_now(ms);
	return (ms > 0U) &&
	       (zsock_setsockopt(fd, ZSOCK_SOL_SOCKET, ZSOCK_SO_RCVTIMEO, &t, sizeof(t)) == 0) &&
	       (zsock_setsockopt(fd, ZSOCK_SOL_SOCKET, ZSOCK_SO_SNDTIMEO, &t, sizeof(t)) == 0);
}

/* Mbed TLS calls it for each certificate of the chain, and refuses the chain when a flag stays. */
static int note_flags(void *context, mbedtls_x509_crt *crt, int depth, uint32_t *of_this)
{
	uint32_t bits = poll_cert_rsa_bits(crt);

	ARG_UNUSED(context);
	ARG_UNUSED(depth);
	if (bits != 0U) {
		chain.rsa_bits = MIN(chain.rsa_bits, bits);
		if (bits < chain.rsa_min) {
			*of_this |= (uint32_t)MBEDTLS_X509_BADCERT_BAD_KEY;
		}
	}
	chain.flags |= *of_this;
	return 0;
}

/* Why a handshake failed. */
static enum poll_reason tls_reason(void)
{
	enum poll_reason reason = poll_cert_reason(chain.flags);

	if (reason != POLL_TLS) {
		return reason;
	}
	if (chain.rsa_bits < TLS_POLICY_RSA_OLD_BITS) {
		return POLL_WEAK;
	}
	return ((chain.rsa_bits < chain.rsa_min) || tls_policy_client_refused()) ? POLL_OLD
										 : POLL_TLS;
}

static bool set_options(int fd, const struct connection *c)
{
	static const sec_tag_t tags[] = {CONFIG_LUMNAL_POLL_SEC_TAG};
	const int required = ZSOCK_TLS_PEER_VERIFY_REQUIRED;
	const struct zsock_tls_cert_verify_cb verify = {.cb = (void *)note_flags, .ctx = &chain};
	/* SW-038. A server can choose AES-128 also when it has AES-256, so TLS 1.3 has only
	 * AES-256. */
	static const int suites[] = {MBEDTLS_TLS1_3_AES_256_GCM_SHA384,
				     MBEDTLS_TLS_ECDHE_ECDSA_WITH_AES_256_GCM_SHA384,
				     MBEDTLS_TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384,
				     MBEDTLS_TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256,
				     MBEDTLS_TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256};

	return (zsock_setsockopt(fd, ZSOCK_SOL_TLS, ZSOCK_TLS_SEC_TAG_LIST, tags, sizeof(tags)) ==
		0) &&
	       (zsock_setsockopt(fd, ZSOCK_SOL_TLS, ZSOCK_TLS_HOSTNAME, c->host,
				 strlen(c->host) + 1U) == 0) &&
	       (zsock_setsockopt(fd, ZSOCK_SOL_TLS, ZSOCK_TLS_PEER_VERIFY, &required,
				 sizeof(required)) == 0) &&
	       (zsock_setsockopt(fd, ZSOCK_SOL_TLS, ZSOCK_TLS_CERT_VERIFY_CALLBACK, &verify,
				 sizeof(verify)) == 0) &&
	       (zsock_setsockopt(fd, ZSOCK_SOL_TLS, ZSOCK_TLS_CIPHERSUITE_LIST, suites,
				 sizeof(suites)) == 0);
}

/* TCP and TLS. */
static enum poll_reason open_tls(int fd, const struct connection *c,
				 const struct net_sockaddr_in *to, int64_t end)
{
	uint32_t all = left(end);
	uint32_t ms = MIN(TCP_MS, all);

	if (ms == 0U) {
		return POLL_CONNECT;
	}
	if (!set_options(fd, c)) {
		return POLL_TLS;
	}
	chain.flags = 0U;
	chain.rsa_bits = UINT32_MAX;
	chain.rsa_min = c->old ? TLS_POLICY_RSA_OLD_BITS : TLS_POLICY_RSA_BITS;
	tls_policy_client(c->old);
	net_limit_connect(ms);
	/* what stays after TCP; at least 1 ms, because the handshake must have a limit */
	net_limit_from_next_read(MIN(CONFIG_NET_SOCKETS_TLS_CONNECT_TIMEOUT, MAX(all - ms, 1U)));
	if (zsock_connect(fd, (const struct net_sockaddr *)to, sizeof(*to)) == 0) {
		return POLL_OK;
	}
	return net_limit_connected() ? tls_reason() : POLL_CONNECT;
}

/* After a failed call. When our own limit below TLS ends a read, the TLS socket reports EIO, so the
 * time decides, not only errno. */
static bool is_timeout(int64_t end, int error)
{
	return (left(end) == 0U) || (error == EAGAIN) || (error == ETIMEDOUT);
}

static enum poll_reason send_request(int fd, size_t len, int64_t end)
{
	size_t at = 0U;

	while (at < len) {
		ssize_t n;

		if (!set_limit(fd, left(end))) {
			return POLL_TIMEOUT;
		}
		n = zsock_send(fd, &request[at], len - at, 0);
		if (n <= 0) {
			return is_timeout(end, (n < 0) ? errno : 0) ? POLL_TIMEOUT : POLL_ANSWER;
		}
		at += (size_t)n;
	}
	return POLL_OK;
}

static enum poll_reason read_answer(int fd, int64_t end)
{
	uint8_t piece[PIECE];
	int rc = 0;

	while (rc == 0) {
		ssize_t n;

		if (!set_limit(fd, left(end))) {
			return POLL_TIMEOUT;
		}
		n = zsock_recv(fd, piece, sizeof(piece), 0);
		if (n < 0) {
			return is_timeout(end, errno) ? POLL_TIMEOUT : POLL_ANSWER;
		}
		rc = poll_http_feed(&http, piece, (size_t)n);
	}
	return (rc > 0) ? POLL_OK : (enum poll_reason) - rc;
}

static enum poll_reason talk(int fd, const struct connection *c, bool (*same)(void), int64_t end,
			     struct poll_answer *to)
{
	int len = poll_http_request(c, request, sizeof(request));
	enum poll_reason reason;
	int rc;

	poll_http_begin(&http);
	if (len < 0) {
		return POLL_ANSWER;
	}
	if (!same()) { /* the last thing before the login goes out */
		return POLL_ABANDONED;
	}
	to->login = true;
	reason = send_request(fd, (size_t)len, end);
	if (reason == POLL_OK) {
		reason = read_answer(fd, end);
	}
	to->http = http.status;
	if (reason == POLL_OK) {
		rc = jenkins_body_state(http.body, http.body_len, &to->state);
		reason = (rc == 0) ? POLL_OK : (enum poll_reason) - rc;
	}
	return reason;
}

static enum poll_reason connect_and_talk(const struct connection *c,
					 const struct net_sockaddr_in *address, bool (*same)(void),
					 int64_t end, struct poll_answer *to)
{
	enum poll_reason reason;
	int fd = zsock_socket(NET_AF_INET, NET_SOCK_STREAM, NET_IPPROTO_TLS_1_2);

	if (fd < 0) {
		return POLL_TLS; /* no free socket or TLS context */
	}
	reason = open_tls(fd, c, address, end);
	if (reason == POLL_OK) {
		int64_t answer_end = MIN(end, k_uptime_get() + (int64_t)ANSWER_MS);

		reason = talk(fd, c, same, answer_end, to);
	}
	(void)set_limit(fd, MAX(left(end), 1U)); /* the close sends a last record */
	(void)zsock_close(fd);
	mbedtls_platform_zeroize(request, sizeof(request));
	mbedtls_platform_zeroize(&http, sizeof(http));
	return reason;
}

enum poll_reason poll_client_run(const struct connection *c, bool again, bool (*same)(void),
				 struct poll_answer *to)
{
	int64_t end = k_uptime_get() + (int64_t)POLL_TOTAL_MS;
	struct net_sockaddr_in address;
	enum poll_reason reason;

	*to = (struct poll_answer){0};
	net_limit_from_now(POLL_TOTAL_MS); /* the limit of the last poll is over */
	if (poll_clock_ready(c->time_server, again, TIME_MS) != 0) {
		return POLL_TIME;
	}
	reason = poll_lookup(c->host, c->port, &poll_self, &address);
	if (reason != POLL_OK) {
		return reason;
	}
	if (tls_credential_add(CONFIG_LUMNAL_POLL_SEC_TAG, TLS_CREDENTIAL_CA_CERTIFICATE, c->cert,
			       c->cert_len) != 0) {
		return POLL_TLS;
	}
	reason = connect_and_talk(c, &address, same, end, to);
	(void)tls_credential_delete(CONFIG_LUMNAL_POLL_SEC_TAG, TLS_CREDENTIAL_CA_CERTIFICATE);
	return reason;
}
