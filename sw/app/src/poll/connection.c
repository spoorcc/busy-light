/* SPDX-License-Identifier: Apache-2.0 */
/* See connection.h. */
#include "connection.h"

#include <errno.h>
#include <stdbool.h>
#include <string.h>

#include "flow/flow_types.h"

#define VERSION 1U
#define VERSION_OLD 2U /* the same record, with the permission for old encryption */
#define PORT_NTP 123U

/* All characters from `first` to '~', without the ones that need an escape in JSON and `not`. The
 * text must end in its buffer. */
static bool text_ok(const char *text, size_t cap, char first, const char *not)
{
	const char *end = memchr(text, '\0', cap);

	if (end == NULL) {
		return false;
	}
	for (const char *p = text; p != end; p++) {
		if ((*p < first) || (*p > '~') || (*p == '"') || (*p == '\\') ||
		    (strchr(not, *p) != NULL)) {
			return false;
		}
	}
	return true;
}

static int check_url(struct connection *c)
{
	bool https = false;
	size_t path = 0U;
	size_t len;

	if (!text_ok(c->url, sizeof(c->url), '!', "?#")) {
		return -CONNECTION_URL;
	}
	len = strlen(c->url);
	while ((len > 0U) && (c->url[len - 1U] == '/')) {
		len--;
		c->url[len] = '\0';
	}
	if ((flow_url_split(c->url, &https, c->host, sizeof(c->host), &c->port, &path) != 0) ||
	    !https || (path == len)) {
		return -CONNECTION_URL;
	}
	c->path = (uint16_t)path;
	return 0;
}

int connection_check(struct connection *c)
{
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port;
	int rc = check_url(c);

	if (rc != 0) {
		return rc;
	}
	if (!text_ok(c->user, sizeof(c->user), ' ', ":")) {
		return -CONNECTION_USER;
	}
	if (!text_ok(c->token, sizeof(c->token), '!', "") ||
	    ((c->user[0] != '\0') && (c->token[0] == '\0'))) {
		return -CONNECTION_TOKEN;
	}
	if ((c->user[0] == '\0') && (c->token[0] != '\0')) {
		return -CONNECTION_USER;
	}
	if ((c->cert_len == 0U) || (c->cert_len > CONNECTION_CERT_MAX)) {
		return -CONNECTION_CERT;
	}
	if (!text_ok(c->time_server, sizeof(c->time_server), '!', "") ||
	    ((c->time_server[0] != '\0') &&
	     (flow_host_normalise(c->time_server, PORT_NTP, host, sizeof(host), &port) != 0))) {
		return -CONNECTION_TIME;
	}
	return 0;
}

static bool same_address(const struct connection *a, const struct connection *b)
{
	return (a->port == b->port) && (strcmp(a->host, b->host) == 0);
}

static bool same_server(const struct connection *a, const struct connection *b)
{
	return same_address(a, b) && (strncmp(a->user, b->user, sizeof(a->user)) == 0) &&
	       (a->cert_len == b->cert_len) && (memcmp(a->cert, b->cert, a->cert_len) == 0);
}

int connection_keep(struct connection *c, const struct connection *old)
{
	int rc = check_url(c);

	if (rc != 0) {
		return rc;
	}
	c->old = c->old && same_address(c, old); /* the host of no connection is empty */
	if ((c->cert_len == 0U) && (old->url[0] != '\0')) {
		c->cert_len = old->cert_len;
		flow_copy(c->cert, old->cert_len, old->cert);
	}
	if ((c->user[0] == '\0') || (c->token[0] != '\0')) {
		return 0;
	}
	if ((old->url[0] == '\0') || (c->cert_len > CONNECTION_CERT_MAX) || !same_server(c, old)) {
		return -CONNECTION_TOKEN_AGAIN;
	}
	flow_copy(c->token, sizeof(c->token), old->token);
	return 0;
}

/* ---- the record: version, lengths of url, user, token and time server, length of the certificate
 * (low byte first), then the data in this order ---- */

struct writer {
	uint8_t *to;
	size_t at;
};

static void put(struct writer *w, const void *from, size_t n)
{
	flow_copy(&w->to[w->at], n, from);
	w->at += n;
}

size_t connection_encode(const struct connection *c, uint8_t *to, size_t cap)
{
	size_t url = strlen(c->url);
	size_t user = strlen(c->user);
	size_t token = strlen(c->token);
	size_t server = strlen(c->time_server);
	struct writer w = {to, CONNECTION_HEAD};

	if (cap < (CONNECTION_HEAD + url + user + token + server + c->cert_len)) {
		return 0U;
	}
	to[0] = c->old ? VERSION_OLD : VERSION;
	to[1] = (uint8_t)url;
	to[2] = (uint8_t)user;
	to[3] = (uint8_t)token;
	to[4] = (uint8_t)server;
	to[5] = (uint8_t)(c->cert_len & 0xFFU);
	to[6] = (uint8_t)(c->cert_len >> 8);
	put(&w, c->url, url);
	put(&w, c->user, user);
	put(&w, c->token, token);
	put(&w, c->time_server, server);
	put(&w, c->cert, c->cert_len);
	return w.at;
}

struct reader {
	const uint8_t *from;
	size_t left;
	bool ok;
};

static void get(struct reader *r, void *to, size_t n, size_t max)
{
	if (!r->ok || (n > r->left) || (n > max)) {
		r->ok = false;
		return;
	}
	flow_copy(to, n, r->from);
	r->from = &r->from[n];
	r->left -= n;
}

/* A zero byte in the text makes it shorter than its length says. */
static void get_text(struct reader *r, char *to, size_t n, size_t max)
{
	get(r, to, n, max);
	r->ok = r->ok && (strlen(to) == n);
}

int connection_decode(struct connection *c, const uint8_t *from, size_t len)
{
	struct reader r = {from, len, len >= CONNECTION_HEAD};

	flow_clear(c, sizeof(*c));
	if (!r.ok || ((from[0] != VERSION) && (from[0] != VERSION_OLD))) {
		return -EBADMSG;
	}
	c->old = from[0] == VERSION_OLD;
	r.from = &from[CONNECTION_HEAD];
	r.left -= CONNECTION_HEAD;
	get_text(&r, c->url, from[1], CONNECTION_URL_MAX);
	get_text(&r, c->user, from[2], CONNECTION_TEXT_MAX);
	get_text(&r, c->token, from[3], CONNECTION_TEXT_MAX);
	get_text(&r, c->time_server, from[4], CONNECTION_TEXT_MAX);
	c->cert_len = (uint16_t)(from[5] | ((uint32_t)from[6] << 8));
	get(&r, c->cert, c->cert_len, CONNECTION_CERT_MAX);
	if (!r.ok || (r.left != 0U) || (connection_check(c) != 0)) {
		flow_clear(c, sizeof(*c));
		return -EBADMSG;
	}
	return 0;
}
