/* SPDX-License-Identifier: Apache-2.0 */
/*
 * One HTTP request, for all paths of the device (SYS-005, SW-026, SW-032; ADR-0047; plan 39 section
 * 4.5): the limits, the headers that a handler needs, the body, and the head of the answer. No
 * sockets, no threads and no clock. It needs only http_parser of Zephyr. The input is untrusted.
 */
#ifndef LUMNAL_HTTP_REQUEST_H
#define LUMNAL_HTTP_REQUEST_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include <zephyr/net/http/parser.h>

#define HTTP_REQUEST_HEAD_MAX 2048U

enum http_way { HTTP_WAY_GET, HTTP_WAY_POST, HTTP_WAY_OTHER };

/* A header that is longer than its field, occurs two times or has a zero byte gives an empty text.
 * cookie: only the cookies of the device, __Host-s and __Host-m. Another device that had this
 * address before, or an attacker, can leave others in the browser; they must not take the place of
 * ours. An address that is longer than path or query gives an empty path. */
struct http_head {
	enum http_way way;
	char path[40];
	char query[16]; /* behind the question mark */
	char host[64];
	char origin[72];
	char type[32];
	char auth[48];
	char cookie[160];
	char csrf[33];
	char automatic[2]; /* "1": the page sent it, not the user */
};

/* What a handler gives for its answer. The texts must stay until the answer is sent. */
struct http_answer {
	const char *lines; /* complete header lines, or NULL */
	const char *type;  /* NULL: no body */
	const uint8_t *body;
	size_t len;
	bool keep; /* the connection can stay open for the next request */
	/* not NULL: runs after the end of the connection; for a change that ends the network */
	void (*then)(void);
};

struct http_handler {
	/* The headers are complete. 0: read the body. Else the code of the answer. */
	int (*head)(void *user, const struct http_head *h, struct http_answer *to);
	/* The request is complete. The code of the answer. */
	int (*body)(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		    struct http_answer *to);
	size_t body_max;
	void *user;
};

/* The handler of a path; NULL: 404. */
typedef const struct http_handler *(*http_route)(const struct http_head *h);

struct http_request {
	struct http_parser parser;
	struct http_head head;
	struct http_answer answer;
	http_route route;
	const struct http_handler *handler;
	uint8_t *body;
	size_t body_cap;
	size_t body_max;
	size_t body_len;
	uint16_t head_len; /* bytes of the headers up to now */
	uint16_t code;	   /* 0: not complete */
	uint8_t seen;	   /* a bit for each known header */
	uint8_t bad;
	uint8_t present;   /* the header of the value that the parser reads */
	char name[16];	   /* of the present header; longer: not interesting */
	uint8_t name_len;  /* up to sizeof(name) */
	uint8_t cookie_at; /* where the cookie of now begins in its field */
	bool cookie_skip;  /* it is not ours */
	bool in_value;	   /* the parser reads the value of a header, not its name */
	bool in_query;
	bool bad_address;
	bool head_done;
};

/* The body goes to `body`, at most cap bytes and at most body_max of the handler. */
void http_request_begin(struct http_request *r, http_route route, uint8_t *body, size_t cap);

/* Gives received bytes. 0: more is needed. Else the code of the answer, and *r is complete. *used:
 * the bytes that belong to this request. */
int http_request_feed(struct http_request *r, const uint8_t *data, size_t len, size_t *used);

/* The head of the answer to a complete request. Its length, or 0: it does not fit. */
size_t http_answer_head(const struct http_request *r, char *to, size_t cap);

#endif /* LUMNAL_HTTP_REQUEST_H */
