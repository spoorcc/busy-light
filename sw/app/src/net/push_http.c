/* SPDX-License-Identifier: Apache-2.0 */
/* See push_http.h. The rows are those of the table in plan 36 section 4.1. */
#include "push_http.h"

#include <errno.h>
#include <string.h>

#include "flow/flow_types.h"
#include "push_config.h"

#define WINDOW_MS 1000U
#define SCHEME_LEN 7U
#define AUTH_NAME "authorization"

/* Adds text to a buffer that is full at cap: the length then stays at cap, which no correct text
 * has. */
static void add(char *to, uint8_t *used, size_t cap, const char *from, size_t len)
{
	for (size_t i = 0U; (i < len) && (*used < cap); i++) {
		to[*used] = from[i];
		(*used)++;
	}
}

/* The word is lower case and has the same length as the text. */
static bool same_word(const char *text, size_t len, const char *word)
{
	for (size_t i = 0U; i < len; i++) {
		uint8_t c = (uint8_t)text[i];

		if ((c >= (uint8_t)'A') && (c <= (uint8_t)'Z')) {
			c |= 0x20U;
		}
		if (c != (uint8_t)word[i]) {
			return false;
		}
	}
	return true;
}

static bool is_authorization(const struct push_http *r)
{
	size_t len = strlen(AUTH_NAME);

	return (r->name_len == len) && same_word(r->name, len, AUTH_NAME);
}

/* Reads all characters in each case, so the time does not tell how much of a wrong token is
 * correct. */
static bool token_ok(const struct push_http *r)
{
	uint32_t wrong = (r->auth_count == 1U) ? 0U : 1U;

	wrong |= (r->auth_len == (SCHEME_LEN + PUSH_TOKEN_LEN)) ? 0U : 1U;
	wrong |= same_word(r->auth, SCHEME_LEN, "bearer ") ? 0U : 1U;
	for (size_t i = 0U; i < PUSH_TOKEN_LEN; i++) {
		wrong |= (uint32_t)(uint8_t)r->auth[SCHEME_LEN + i] ^ (uint8_t)r->gate->token[i];
	}
	return wrong == 0U;
}

/* Row 6. Each request with a valid token counts, also when a later row refuses it. */
static bool rate_ok(const struct push_http *r)
{
	const struct push_http_port *port = r->port;
	struct push_gate *g = r->gate;
	uint32_t now;
	bool ok;

	if (port->lock != NULL) {
		port->lock(port->user);
	}
	now = port->now_ms(port->user); /* in the lock: else it can be older than window_ms */
	if ((g->count == 0U) || ((now - g->window_ms) >= WINDOW_MS)) {
		g->window_ms = now;
		g->count = 0U;
	}
	ok = g->count < (uint32_t)CONFIG_LUMNAL_PUSH_RATE;
	g->count += ok ? 1U : 0U;
	if (port->unlock != NULL) {
		port->unlock(port->user);
	}
	return ok;
}

/* Rows 2 to 7, when the headers are complete. 0: read the body. */
static uint16_t check_head(const struct push_http *r)
{
	const struct http_parser *p = &r->parser;
	size_t path_len = strlen(PUSH_PATH);

	if ((p->http_major != 1U) || (p->http_minor > 1U)) {
		return 400U;
	}
	if ((r->path_len != path_len) || (memcmp(r->path, PUSH_PATH, path_len) != 0)) {
		return 404U;
	}
	if (p->method != (unsigned int)HTTP_POST) {
		return 405U;
	}
	if (!token_ok(r)) {
		return 401U;
	}
	if (!rate_ok(r)) {
		return 429U;
	}
	if (((p->flags & (unsigned int)F_CONTENTLENGTH) != 0U) &&
	    (p->content_length > PUSH_BODY_MAX)) {
		return 413U;
	}
	return 0U;
}

/* Rows 8 to 12, when the body is complete. */
static uint16_t give_event(const struct push_http *r)
{
	struct push_event event;
	int rc = push_body_parse(r->body, r->body_len, &event);

	if (rc != 0) {
		return 400U;
	}
	rc = r->port->push(r->port->user, &event);
	if (rc == 0) {
		return 200U;
	}
	if (rc == -EAGAIN) {
		return 503U;
	}
	return (rc == -ENOENT) ? 409U : 400U;
}

/* ---- callbacks of the parser; not 0 stops it ---- */

static int on_url(struct http_parser *p, const char *at, size_t len)
{
	struct push_http *r = p->data;

	add(r->path, &r->path_len, sizeof(r->path), at, len);
	return 0;
}

static int on_name(struct http_parser *p, const char *at, size_t len)
{
	struct push_http *r = p->data;

	if (r->in_value) {
		r->in_value = false;
		r->name_len = 0U;
	}
	add(r->name, &r->name_len, sizeof(r->name), at, len);
	return 0;
}

/* The parser calls it one time or more for each header, also for an empty value. */
static int on_value(struct http_parser *p, const char *at, size_t len)
{
	struct push_http *r = p->data;

	if (r->head_done || !is_authorization(r)) { /* also not a header behind a chunked body */
		r->in_value = true;
		return 0;
	}
	if (!r->in_value) {
		r->in_value = true;
		r->auth_count = (r->auth_count == 0U) ? 1U : 2U;
	}
	add(r->auth, &r->auth_len, sizeof(r->auth), at, len);
	return 0;
}

static int on_head(struct http_parser *p)
{
	struct push_http *r = p->data;

	r->head_done = true;
	r->code = check_head(r);
	return (r->code == 0U) ? 0 : -1;
}

static int on_body(struct http_parser *p, const char *at, size_t len)
{
	struct push_http *r = p->data;

	if (len > (PUSH_BODY_MAX - r->body_len)) {
		r->code = 413U;
		return -1;
	}
	flow_copy(&r->body[r->body_len], len, at);
	r->body_len = (uint16_t)(r->body_len + len);
	return 0;
}

static int on_end(struct http_parser *p)
{
	struct push_http *r = p->data;

	r->code = give_event(r);
	return -1; /* one request for each connection */
}

static const struct http_parser_settings callbacks = {.on_url = on_url,
						      .on_header_field = on_name,
						      .on_header_value = on_value,
						      .on_headers_complete = on_head,
						      .on_body = on_body,
						      .on_message_complete = on_end};

/* ---- */

void push_gate_init(struct push_gate *g, const char token[PUSH_TOKEN_LEN + 1U])
{
	*g = (struct push_gate){0};
	flow_copy(g->token, PUSH_TOKEN_LEN, token);
}

void push_http_begin(struct push_http *r, struct push_gate *g, const struct push_http_port *port)
{
	*r = (struct push_http){.gate = g, .port = port};
	http_parser_init(&r->parser, HTTP_REQUEST);
	r->parser.data = r;
	r->begin_ms = port->now_ms(port->user);
}

int push_http_feed(struct push_http *r, const uint8_t *data, size_t len)
{
	size_t at = 0U;

	while ((at < len) && (r->code == 0U)) {
		/* The headers go in byte by byte: so the limit is exact, and the answer does not
		 * depend on how the network cuts the request. */
		size_t n = r->head_done ? (len - at) : 1U;

		if (!r->head_done) {
			if (r->head_len == PUSH_HEAD_MAX) {
				r->code = 400U;
				break;
			}
			r->head_len++;
		}
		(void)http_parser_execute(&r->parser, &callbacks, (const char *)&data[at], n);
		if ((r->code == 0U) && (HTTP_PARSER_ERRNO(&r->parser) != HPE_OK)) {
			r->code = 400U;
		}
		at += n;
	}
	return (int)r->code;
}

uint32_t push_http_left(const struct push_http *r)
{
	uint32_t used = r->port->now_ms(r->port->user) - r->begin_ms;

	return (used < (uint32_t)CONFIG_LUMNAL_PUSH_REQUEST_MS)
		   ? ((uint32_t)CONFIG_LUMNAL_PUSH_REQUEST_MS - used)
		   : 0U;
}

#define ANSWER(status, more)                                                                       \
	"HTTP/1.1 " status "\r\n" more "Content-Length: 0\r\nConnection: close\r\n\r\n"

const char *push_http_answer(int code)
{
	switch (code) {
	case 200:
		return ANSWER("200 OK", "");
	case 401:
		return ANSWER("401 Unauthorized", "WWW-Authenticate: Bearer\r\n");
	case 404:
		return ANSWER("404 Not Found", "");
	case 405:
		return ANSWER("405 Method Not Allowed", "Allow: POST\r\n");
	case 409:
		return ANSWER("409 Conflict", "");
	case 413:
		return ANSWER("413 Payload Too Large", "");
	case 429:
		return ANSWER("429 Too Many Requests", "Retry-After: 1\r\n");
	case 503:
		return ANSWER("503 Service Unavailable", "Retry-After: 1\r\n");
	default:
		return ANSWER("400 Bad Request", "");
	}
}
