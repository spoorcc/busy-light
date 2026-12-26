/* SPDX-License-Identifier: Apache-2.0 */
/* See poll_http.h. */
#include "poll_http.h"

#include <errno.h>
#include <string.h>

#include "flow/flow_types.h"

#define PORT_HTTPS 443U
#define BASE64_PAD 64U /* place of '=' behind the digits */
#define QUERY "/api/json?tree=lastBuild%5Bbuilding,result%5D"

/* ---- the request ---- */

struct out {
	char *to;
	size_t cap;
	size_t len; /* above cap: it did not fit */
};

static void add_char(struct out *o, char c)
{
	if (o->len < o->cap) {
		o->to[o->len] = c;
	}
	o->len++;
}

static void add(struct out *o, const char *text)
{
	for (size_t i = 0U; text[i] != '\0'; i++) {
		add_char(o, text[i]);
	}
}

static void add_port(struct out *o, uint16_t port)
{
	uint32_t rest = port;
	bool started = false;

	for (uint32_t unit = 10000U; unit > 0U; unit /= 10U) {
		started = started || (rest >= unit);
		if (started) {
			add_char(o, "0123456789"[rest / unit]);
		}
		rest %= unit;
	}
}

/* "user:token" as base64, without a copy of the login. */
static uint8_t login_char(const struct connection *c, size_t user_len, size_t i)
{
	if (i < user_len) {
		return (uint8_t)c->user[i];
	}
	if (i == user_len) {
		return (uint8_t)':';
	}
	return (uint8_t)c->token[i - user_len - 1U];
}

static void add_login(struct out *o, const struct connection *c)
{
	static const char digits[] =
	    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=";
	size_t user_len = strlen(c->user);
	size_t len = user_len + 1U + strlen(c->token);

	for (size_t at = 0U; at < len; at += 3U) {
		uint32_t bits = 0U;

		for (size_t i = at; i < (at + 3U); i++) {
			bits <<= 8;
			bits |= (i < len) ? (uint32_t)login_char(c, user_len, i) : 0U;
		}
		add_char(o, digits[bits >> 18]);
		add_char(o, digits[(bits >> 12) & 63U]);
		add_char(o, digits[((at + 1U) < len) ? ((bits >> 6) & 63U) : BASE64_PAD]);
		add_char(o, digits[((at + 2U) < len) ? (bits & 63U) : BASE64_PAD]);
	}
}

int poll_http_request(const struct connection *c, char *to, size_t cap)
{
	struct out o = {to, cap, 0U};

	add(&o, "GET ");
	add(&o, &c->url[c->path]);
	add(&o, QUERY " HTTP/1.1\r\nHost: ");
	add(&o, c->host);
	if (c->port != PORT_HTTPS) {
		add_char(&o, ':');
		add_port(&o, c->port);
	}
	if (c->user[0] != '\0') {
		add(&o, "\r\nAuthorization: Basic ");
		add_login(&o, c);
	}
	add(&o, "\r\nAccept: application/json\r\nUser-Agent: lumnal\r\nConnection: close\r\n\r\n");
	if (o.len > cap) {
		flow_clear(to, cap); /* it can have a part of the login */
		return -ENOSPC;
	}
	return (int)o.len;
}

/* ---- the answer ---- */

static bool is_interim(const struct http_parser *p)
{
	return (p->status_code >= 100U) && (p->status_code < 200U) && (p->status_code != 101U);
}

static enum poll_reason reason_of(const struct http_parser *p)
{
	switch (p->status_code) {
	case 401:
		return POLL_LOGIN;
	case 403:
		return POLL_PERMISSION;
	case 404:
		return POLL_NOT_FOUND;
	default:
		return ((p->status_code >= 300U) && (p->status_code < 400U)) ? POLL_REDIRECT
									     : POLL_HTTP;
	}
}

/* The code decides before the body: an error page is never read. */
static int on_head(struct http_parser *parser)
{
	struct poll_http *p = parser->data;

	p->status = (uint16_t)parser->status_code;
	if (is_interim(parser)) {
		return 0;
	}
	p->head_done = true;
	parser->upgrade = 0U; /* an offer of another protocol: the body follows as always */
	if ((parser->http_major == 1U) && (parser->status_code != 200U)) {
		p->failed = reason_of(parser);
	} else if ((parser->http_major != 1U) ||
		   (((parser->flags & (unsigned int)F_CONTENTLENGTH) != 0U) &&
		    (parser->content_length > POLL_BODY_MAX))) {
		p->failed = POLL_ANSWER;
	} else {
		/* read the body */
	}
	return (p->failed == POLL_NEVER) ? 0 : -1;
}

static int on_body(struct http_parser *parser, const char *at, size_t len)
{
	struct poll_http *p = parser->data;

	if (!p->head_done || (len > (POLL_BODY_MAX - p->body_len))) { /* or a 1xx with a body */
		p->failed = POLL_ANSWER;
		return -1;
	}
	flow_copy(&p->body[p->body_len], len, at);
	p->body_len = (uint16_t)(p->body_len + len);
	return 0;
}

static int on_end(struct http_parser *parser)
{
	struct poll_http *p = parser->data;

	p->complete = p->head_done; /* else a 1xx answer: the real one follows */
	return p->complete ? -1 : 0;
}

static const struct http_parser_settings callbacks = {
    .on_headers_complete = on_head, .on_body = on_body, .on_message_complete = on_end};

void poll_http_begin(struct poll_http *p)
{
	flow_clear(p, sizeof(*p));
	http_parser_init(&p->parser, HTTP_RESPONSE);
	p->parser.data = p;
}

static bool open(const struct poll_http *p) { return !p->complete && (p->failed == POLL_NEVER); }

static void give(struct poll_http *p, const uint8_t *data, size_t len)
{
	(void)http_parser_execute(&p->parser, &callbacks, (const char *)data, len);
	if (open(p) && (HTTP_PARSER_ERRNO(&p->parser) != HPE_OK)) {
		p->failed = POLL_ANSWER;
	}
}

int poll_http_feed(struct poll_http *p, const uint8_t *data, size_t len)
{
	if ((len == 0U) && open(p)) {
		give(p, data, 0U); /* ends a body without a length */
		p->failed = open(p) ? POLL_ANSWER : p->failed;
	}
	/* Byte by byte, so that the limit is exact. */
	for (size_t at = 0U; (at < len) && open(p); at++) {
		uint16_t body_len = p->body_len;

		give(p, &data[at], 1U);
		if (p->body_len == body_len) {
			p->other_len++;
			p->failed = (p->other_len > POLL_HEAD_MAX) ? POLL_ANSWER : p->failed;
		}
	}
	if (p->complete && (p->failed == POLL_NEVER)) {
		return 1;
	}
	return -(int)p->failed;
}
