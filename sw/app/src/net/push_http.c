/* SPDX-License-Identifier: Apache-2.0 */
/* See push_http.h. The rows are those of the table in plan 36 section 4.1. */
#include "push_http.h"

#include <errno.h>
#include <string.h>

#include "flow/flow_types.h"
#include "push_config.h"

#define WINDOW_MS 1000U
#define SCHEME "bearer "
#define SCHEME_LEN 7U

static struct {
	const struct push_http_port *port;
	char token[PUSH_TOKEN_LEN + 1U];
	uint32_t window_ms; /* start of the window */
	uint32_t count;	    /* requests with a valid token in it */
	struct push_last last;
} gate;

/* Reads all characters in each case, so the time does not tell how much of a wrong token is
 * correct. The field is longer than a correct text, and it is zero behind its text. */
static bool token_ok(const struct http_head *h)
{
	uint32_t wrong = (strlen(h->auth) == (SCHEME_LEN + PUSH_TOKEN_LEN)) ? 0U : 1U;

	for (size_t i = 0U; i < SCHEME_LEN; i++) {
		uint8_t c = (uint8_t)h->auth[i];

		c |= ((c >= (uint8_t)'A') && (c <= (uint8_t)'Z')) ? 0x20U : 0U;
		wrong |= (uint32_t)c ^ (uint8_t)SCHEME[i];
	}
	for (size_t i = 0U; i < PUSH_TOKEN_LEN; i++) {
		wrong |= (uint32_t)(uint8_t)h->auth[SCHEME_LEN + i] ^ (uint8_t)gate.token[i];
	}
	return wrong == 0U;
}

/* Row 6. Each request with a valid token counts, also when a later row refuses it. */
static bool rate_ok(void)
{
	uint32_t now = gate.port->now_ms(gate.port->user);
	bool ok;

	if ((gate.count == 0U) || ((now - gate.window_ms) >= WINDOW_MS)) {
		gate.window_ms = now;
		gate.count = 0U;
	}
	ok = gate.count < (uint32_t)CONFIG_LUMNAL_PUSH_RATE;
	gate.count += ok ? 1U : 0U;
	return ok;
}

/* Rows 4 to 6. */
static int check_head(void *user, const struct http_head *h, struct http_answer *to)
{
	(void)user;
	if (h->way != HTTP_WAY_POST) {
		to->lines = "Allow: POST\r\n";
		return 405;
	}
	if (!token_ok(h)) {
		to->lines = "WWW-Authenticate: Bearer\r\n";
		return 401;
	}
	if (!rate_ok()) {
		to->lines = "Retry-After: 1\r\n";
		return 429;
	}
	return 0;
}

/* Rows 8 to 12. */
static int give_event(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		      struct http_answer *to)
{
	struct push_event event;
	int rc = push_body_parse(body, len, &event);

	(void)user;
	(void)h;
	if (rc != 0) {
		return 400;
	}
	rc = gate.port->push(gate.port->user, &event);
	if (rc == 0) {
		if (event.kind != PUSH_HEARTBEAT) {
			gate.last =
			    (struct push_last){event, gate.port->now_ms(gate.port->user), true};
		}
		return 200;
	}
	if (rc == -EAGAIN) {
		to->lines = "Retry-After: 1\r\n";
		return 503;
	}
	return (rc == -ENOENT) ? 409 : 400;
}

void push_http_init(const char token[PUSH_TOKEN_LEN + 1U], const struct push_http_port *port)
{
	gate.port = port;
	gate.window_ms = 0U;
	gate.count = 0U;
	gate.last = (struct push_last){0};
	push_http_token(token);
}

void push_http_token(const char token[PUSH_TOKEN_LEN + 1U])
{
	flow_copy(gate.token, PUSH_TOKEN_LEN, token);
}

const struct push_last *push_http_last(void) { return &gate.last; }

const struct http_handler *push_http_route(const struct http_head *h)
{
	static const struct http_handler handler = {
	    .head = check_head, .body = give_event, .body_max = PUSH_BODY_MAX, .user = NULL};

	return ((strcmp(h->path, PUSH_PATH) == 0) && (h->query[0] == '\0')) ? &handler : NULL;
}
