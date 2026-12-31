/* SPDX-License-Identifier: Apache-2.0 */
/* See http_request.h. The order of the checks is that of the table in plan 36 section 4.1. */
#include "http_request.h"

#include <string.h>

#include "flow/flow_types.h"
#include "text_out.h"

#define NONE 0xFFU
#define COOKIE 4U      /* its place in `known` */
#define COOKIE_NAME 9U /* the length of "__Host-s=" */

/* The names are in lower case. The order gives the bit in `seen` and `bad`. */
static const struct {
	const char *name;
	size_t at;
	size_t cap;
} known[] = {
    {"host", offsetof(struct http_head, host), sizeof(((struct http_head *)0)->host)},
    {"origin", offsetof(struct http_head, origin), sizeof(((struct http_head *)0)->origin)},
    {"content-type", offsetof(struct http_head, type), sizeof(((struct http_head *)0)->type)},
    {"authorization", offsetof(struct http_head, auth), sizeof(((struct http_head *)0)->auth)},
    {"cookie", offsetof(struct http_head, cookie), sizeof(((struct http_head *)0)->cookie)},
    {"x-lumnal-csrf", offsetof(struct http_head, csrf), sizeof(((struct http_head *)0)->csrf)},
    {"x-lumnal-auto", offsetof(struct http_head, automatic),
     sizeof(((struct http_head *)0)->automatic)}};
#define KNOWN (sizeof(known) / sizeof(known[0]))

static uint8_t bit(size_t i) { return (uint8_t)(1U << i); }

static char *field(struct http_request *r, size_t i) { return &((char *)&r->head)[known[i].at]; }

/* Adds text behind the text in `to`. False: it does not fit, or it has a zero byte. */
static bool add(char *to, size_t cap, const char *from, size_t len)
{
	size_t used = strlen(to);

	for (size_t i = 0U; i < len; i++) {
		if ((from[i] == '\0') || ((used + 1U) >= cap)) {
			return false;
		}
		to[used] = from[i];
		used++;
	}
	return true;
}

/* The text begins with the name of a cookie of the device. */
static bool is_ours(const char *text)
{
	return (strncmp(text, "__Host-s=", COOKIE_NAME) == 0) ||
	       (strncmp(text, "__Host-m=", COOKIE_NAME) == 0);
}

/* One byte of the cookies. A cookie that is not ours leaves the field again. */
static bool add_cookie(struct http_request *r, char c)
{
	char *to = r->head.cookie;
	char *now = &to[r->cookie_at];
	size_t len = strlen(now);
	bool fits = true;

	if (c == ';') {
		if (is_ours(now)) {
			fits = add(to, sizeof(r->head.cookie), &c, 1U);
			r->cookie_at = (uint8_t)strlen(to);
		} else {
			flow_clear(now, len);
		}
		r->cookie_skip = false;
	} else if (!r->cookie_skip && ((c != ' ') || (len > 0U))) {
		fits = add(to, sizeof(r->head.cookie), &c, 1U);
		if ((len == (COOKIE_NAME - 1U)) && !is_ours(now)) {
			flow_clear(now, COOKIE_NAME);
			r->cookie_skip = true;
		}
	} else {
		/* of another device */
	}
	return fits;
}

/* The word is in lower case and has the same length as the text. */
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

/* The number of the present header in `known`, or NONE. */
static uint8_t find(const struct http_request *r)
{
	for (size_t i = 0U; i < KNOWN; i++) {
		if ((strlen(known[i].name) == r->name_len) &&
		    same_word(r->name, r->name_len, known[i].name)) {
			return (uint8_t)i;
		}
	}
	return NONE;
}

static uint16_t code_of(int rc) { return ((rc >= 200) && (rc <= 599)) ? (uint16_t)rc : 500U; }

/* When the headers are complete. 0: read the body. */
static uint16_t check_head(struct http_request *r)
{
	const struct http_parser *p = &r->parser;
	int rc;

	for (size_t i = 0U; i < KNOWN; i++) {
		if ((r->bad & bit(i)) != 0U) {
			flow_clear(field(r, i), known[i].cap);
		}
	}
	if (r->bad_address) {
		flow_clear(r->head.path, sizeof(r->head.path));
	}
	r->head.way = (p->method == (unsigned int)HTTP_GET)    ? HTTP_WAY_GET
		      : (p->method == (unsigned int)HTTP_POST) ? HTTP_WAY_POST
							       : HTTP_WAY_OTHER;
	if ((p->http_major != 1U) || (p->http_minor > 1U)) {
		return 400U;
	}
	r->handler = r->route(&r->head);
	if (r->handler == NULL) {
		return 404U;
	}
	rc = r->handler->head(r->handler->user, &r->head, &r->answer);
	if (rc != 0) {
		return code_of(rc);
	}
	r->body_max = (r->handler->body_max < r->body_cap) ? r->handler->body_max : r->body_cap;
	if (((p->flags & (unsigned int)F_CONTENTLENGTH) != 0U) &&
	    (p->content_length > r->body_max)) {
		return 413U;
	}
	return 0U;
}

/* ---- callbacks of the parser; not 0 stops it ---- */

static int on_url(struct http_parser *p, const char *at, size_t len)
{
	struct http_request *r = p->data;

	for (size_t i = 0U; i < len; i++) {
		if (!r->in_query && (at[i] == '?')) {
			r->in_query = true;
		} else if (!add(r->in_query ? r->head.query : r->head.path,
				r->in_query ? sizeof(r->head.query) : sizeof(r->head.path), &at[i],
				1U)) {
			r->bad_address = true;
		} else {
			/* the byte is in the field */
		}
	}
	return 0;
}

static int on_name(struct http_parser *p, const char *at, size_t len)
{
	struct http_request *r = p->data;

	if (r->in_value) {
		r->in_value = false;
		r->name_len = 0U;
	}
	for (size_t i = 0U; (i < len) && (r->name_len < sizeof(r->name)); i++) {
		r->name[r->name_len] = at[i];
		r->name_len++;
	}
	return 0;
}

/* The parser calls it one time or more for each header, also for an empty value. */
static int on_value(struct http_parser *p, const char *at, size_t len)
{
	struct http_request *r = p->data;

	if (!r->in_value) {
		r->in_value = true;
		r->present = r->head_done ? NONE : find(r); /* not behind a chunked body */
		if (r->present != NONE) {
			r->bad |= r->seen & bit(r->present);
			r->seen |= bit(r->present);
		}
	}
	if (r->present == COOKIE) {
		for (size_t i = 0U; i < len; i++) {
			if (!add_cookie(r, at[i])) {
				r->bad |= bit(COOKIE);
			}
		}
	} else if ((r->present != NONE) &&
		   !add(field(r, r->present), known[r->present].cap, at, len)) {
		r->bad |= bit(r->present);
	} else {
		/* the value is in its field, or nobody needs it */
	}
	return 0;
}

static int on_head(struct http_parser *p)
{
	struct http_request *r = p->data;

	r->head_done = true;
	r->code = check_head(r);
	return (r->code == 0U) ? 0 : -1;
}

static int on_body(struct http_parser *p, const char *at, size_t len)
{
	struct http_request *r = p->data;

	if (len > (r->body_max - r->body_len)) {
		r->code = 413U;
		return -1;
	}
	flow_copy(&r->body[r->body_len], len, at);
	r->body_len += len;
	return 0;
}

static int on_end(struct http_parser *p)
{
	struct http_request *r = p->data;

	r->code =
	    code_of(r->handler->body(r->handler->user, &r->head, r->body, r->body_len, &r->answer));
	return -1; /* the next request gets a new parser */
}

static const struct http_parser_settings callbacks = {.on_url = on_url,
						      .on_header_field = on_name,
						      .on_header_value = on_value,
						      .on_headers_complete = on_head,
						      .on_body = on_body,
						      .on_message_complete = on_end};

/* ---- */

void http_request_begin(struct http_request *r, http_route route, uint8_t *body, size_t cap)
{
	*r = (struct http_request){.route = route, .body = body, .body_cap = cap};
	http_parser_init(&r->parser, HTTP_REQUEST);
	r->parser.data = r;
}

/* The next bytes for the parser: never behind the end of the request. Byte by byte, the limit of
 * the headers is exact, and the answer does not depend on how the network cuts the request. */
static size_t next_piece(const struct http_request *r, size_t rest)
{
	const struct http_parser *p = &r->parser;

	/* a chunked body can have a Content-Length behind it, which is not a length */
	if (!r->head_done || ((p->flags & (unsigned int)F_CONTENTLENGTH) == 0U) ||
	    ((p->flags & (unsigned int)F_CHUNKED) != 0U)) {
		return 1U;
	}
	return (p->content_length < rest) ? (size_t)p->content_length : rest;
}

int http_request_feed(struct http_request *r, const uint8_t *data, size_t len, size_t *used)
{
	size_t at = 0U;

	while ((at < len) && (r->code == 0U)) {
		size_t n = next_piece(r, len - at);

		if (!r->head_done) {
			if (r->head_len == HTTP_REQUEST_HEAD_MAX) {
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
	*used = at;
	return (int)r->code;
}

static const char *reason(uint16_t code)
{
	static const struct {
		uint16_t code;
		const char *text;
	} all[] = {{200U, "OK"},
		   {202U, "Accepted"},
		   {302U, "Found"},
		   {400U, "Bad Request"},
		   {401U, "Unauthorized"},
		   {403U, "Forbidden"},
		   {404U, "Not Found"},
		   {405U, "Method Not Allowed"},
		   {409U, "Conflict"},
		   {413U, "Payload Too Large"},
		   {415U, "Unsupported Media Type"},
		   {429U, "Too Many Requests"},
		   {503U, "Service Unavailable"}};

	for (size_t i = 0U; i < (sizeof(all) / sizeof(all[0])); i++) {
		if (all[i].code == code) {
			return all[i].text;
		}
	}
	return "Internal Server Error";
}

size_t http_answer_head(const struct http_request *r, char *to, size_t cap)
{
	const struct http_answer *a = &r->answer;
	struct text_out t = {.to = to, .cap = cap, .len = 0U};

	text_put(&t, "HTTP/1.1 ");
	text_number(&t, r->code);
	text_put(&t, " ");
	text_put(&t, reason(r->code));
	text_put(&t, "\r\n");
	if (a->lines != NULL) {
		text_put(&t, a->lines);
	}
	if (a->type != NULL) {
		text_put(&t, "Content-Type: ");
		text_put(&t, a->type);
		text_put(&t, "\r\n");
	}
	text_put(&t, "Content-Length: ");
	text_number(&t, (a->type != NULL) ? (uint32_t)a->len : 0U);
	text_put(&t,
		 a->keep ? "\r\nConnection: keep-alive\r\n\r\n" : "\r\nConnection: close\r\n\r\n");
	return (t.len < cap) ? t.len : 0U;
}
