/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The path of the push messages (SYS-004, SYS-005, SYS-040; plan 36 section 4.1): the token, the
 * rate and the answers. http_request reads the request. No sockets and no threads; one thread uses
 * it (ADR-0047).
 */
#ifndef LUMNAL_PUSH_HTTP_H
#define LUMNAL_PUSH_HTTP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "http_request.h"
#include "push_body.h"

#define PUSH_PATH "/api/v1/push"
#define PUSH_BODY_MAX 1024U
#define PUSH_TOKEN_LEN 32U

struct push_http_port {
	uint32_t (*now_ms)(void *user);
	/* 0; -EINVAL unknown state; -ENOENT no push input; -EAGAIN a flow loads */
	int (*push)(void *user, const struct push_event *event);
	void *user;
};

/* The token and a new count of the rate. The port must stay. */
void push_http_init(const char token[PUSH_TOKEN_LEN + 1U], const struct push_http_port *port);

/* The token from now on. */
void push_http_token(const char token[PUSH_TOKEN_LEN + 1U]);

/* The last state or level that the flow took, for the web interface. Without any: any is false. */
struct push_last {
	struct push_event event;
	uint32_t at_ms;
	bool any;
};
const struct push_last *push_http_last(void);

/* An http_route: the handler for PUSH_PATH, NULL for another address. */
const struct http_handler *push_http_route(const struct http_head *h);

#endif /* LUMNAL_PUSH_HTTP_H */
