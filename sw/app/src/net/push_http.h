/* SPDX-License-Identifier: Apache-2.0 */
/*
 * One request to the push receiver (SYS-004, SYS-005, SYS-040, SW-026; plan 36 section 4.1): the
 * token, the limits, the body and the answer. No sockets and no threads. It needs only http_parser
 * of Zephyr. The input is untrusted.
 */
#ifndef LUMNAL_PUSH_HTTP_H
#define LUMNAL_PUSH_HTTP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include <zephyr/net/http/parser.h>

#include "push_body.h"

#define PUSH_PATH "/api/v1/push"
#define PUSH_BODY_MAX 1024U
#define PUSH_HEAD_MAX 2048U
#define PUSH_TOKEN_LEN 32U

struct push_http_port {
	uint32_t (*now_ms)(void *user);
	/* 0; -EINVAL unknown state; -ENOENT no push input; -EAGAIN a flow loads */
	int (*push)(void *user, const struct push_event *event);
	/* Held only around the rate counter of the gate, never during push. NULL in a test. */
	void (*lock)(void *user);
	void (*unlock)(void *user);
	void *user;
};

/* Shared by the workers. */
struct push_gate {
	char token[PUSH_TOKEN_LEN + 1U];
	uint32_t window_ms; /* start of the window */
	uint32_t count;	    /* requests with a valid token in it */
};

struct push_http {
	struct http_parser parser;
	struct push_gate *gate;
	const struct push_http_port *port;
	uint32_t begin_ms;
	uint16_t head_len; /* bytes of the headers up to now */
	uint16_t body_len;
	uint16_t code; /* 0: not complete */
	uint8_t auth_count;
	bool head_done;
	bool in_value; /* the parser reads the value of a header, not its name */
	char path[24]; /* longer: 404 */
	uint8_t path_len;
	char name[16]; /* of the present header; longer: not interesting */
	uint8_t name_len;
	char auth[48]; /* longer: 401 */
	uint8_t auth_len;
	uint8_t body[PUSH_BODY_MAX];
};

void push_gate_init(struct push_gate *g, const char token[PUSH_TOKEN_LEN + 1U]);

/* The time limit of the request starts here. */
void push_http_begin(struct push_http *r, struct push_gate *g, const struct push_http_port *port);

/* Gives received bytes. 0: more is needed. Else the HTTP code of the answer, and *r is complete. */
int push_http_feed(struct push_http *r, const uint8_t *data, size_t len);

/* Milliseconds to the deadline, 0 when it is over. */
uint32_t push_http_left(const struct push_http *r);

/* The text of the answer for a code of section 4.1, a constant. */
const char *push_http_answer(int code);

#endif /* LUMNAL_PUSH_HTTP_H */
