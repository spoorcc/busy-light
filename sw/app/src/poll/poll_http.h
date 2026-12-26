/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The request to Jenkins and its answer (SYS-007, SW-028; plan 38 section 4.3). No sockets and no
 * threads. It needs only http_parser of Zephyr. The answer is untrusted.
 */
#ifndef LUMNAL_POLL_HTTP_H
#define LUMNAL_POLL_HTTP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include <zephyr/net/http/parser.h>

#include "connection.h"
#include "poll_reason.h"

#define POLL_HEAD_MAX 8192U /* the headers, and the lengths and trailers of the pieces */
#define POLL_BODY_MAX 1024U
#define POLL_REQUEST_MAX 768U /* the longest request fits */

struct poll_http {
	struct http_parser parser;
	uint16_t other_len; /* bytes up to now that are not body, also those of a 1xx answer */
	uint16_t body_len;
	uint16_t status; /* of the last status line; 0: none */
	bool head_done;
	bool complete;
	enum poll_reason failed; /* POLL_NEVER: not failed */
	uint8_t body[POLL_BODY_MAX];
};

/* The length, or -ENOSPC. The text has the login: erase it after use. */
int poll_http_request(const struct connection *c, char *to, size_t cap);

void poll_http_begin(struct poll_http *p);

/* Gives received bytes; len 0: the server closed the connection. 0: more is needed. 1: the answer
 * has the code 200, and body is complete. Else a negative enum poll_reason. */
int poll_http_feed(struct poll_http *p, const uint8_t *data, size_t len);

#endif /* LUMNAL_POLL_HTTP_H */
