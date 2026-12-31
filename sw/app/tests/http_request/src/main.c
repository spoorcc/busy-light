/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-392 (SW-032; plan 39 N4): the reader of all requests, with handlers of the test. The rows of
 * the push messages are in tests/push_http. Every request goes in whole, byte by byte, and in
 * pieces of 7 bytes, and all must give the same.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "net/http_request.h"

#define BODY_CAP 64U
#define EDGE 16U /* bytes behind the body that must stay */
#define MUTANTS 20000U

static struct http_request r;
static uint8_t body[BODY_CAP + EDGE];
static struct {
	int head_code;
	int body_code;
	uint32_t routes;
	uint32_t heads;
	uint32_t bodies;
	size_t used;
	size_t len;
	struct http_head head;
	uint8_t body[BODY_CAP + EDGE];
} fake;

static int on_head(void *user, const struct http_head *h, struct http_answer *to)
{
	zassert_equal(user, &fake);
	ARG_UNUSED(h);
	ARG_UNUSED(to);
	fake.heads++;
	return fake.head_code;
}
static int on_body(void *user, const struct http_head *h, const uint8_t *from, size_t len,
		   struct http_answer *to)
{
	static const uint8_t text[] = "hello";

	zassert_equal(user, &fake);
	zassert_equal(from, body);
	fake.bodies++;
	fake.head = *h;
	fake.len = len;
	(void)memcpy(fake.body, from, len);
	*to = (struct http_answer){
	    .lines = "X-A: b\r\n", .type = "text/plain", .body = text, .len = 5U, .keep = true};
	return fake.body_code;
}
static const struct http_handler small = {on_head, on_body, 8U, &fake};
static const struct http_handler large = {on_head, on_body, 1000U, &fake};

static const struct http_handler *route(const struct http_head *h)
{
	fake.routes++;
	fake.head = *h;
	if (strcmp(h->path, "/small") == 0) {
		return &small;
	}
	return (strcmp(h->path, "/large") == 0) ? &large : NULL;
}

/* The pieces are copies of their exact size, so that ASan sees a read behind the end. */
static int feed(const char *text, size_t len, size_t piece)
{
	int code = 0;

	fake.used = 0U;
	(void)memset(body, 0xA5, sizeof(body));
	http_request_begin(&r, route, body, BODY_CAP);
	for (size_t at = 0U; (at < len) && (code == 0); at += piece) {
		size_t n = MIN(piece, len - at);
		size_t used = 0U;
		uint8_t *copy = malloc(n);

		zassert_not_null(copy);
		(void)memcpy(copy, &text[at], n);
		code = http_request_feed(&r, copy, n, &used);
		free(copy);
		zassert_true((code != 0) || (used == n));
		fake.used += used;
	}
	for (size_t i = 0U; i < EDGE; i++) {
		zassert_equal(body[BODY_CAP + i], 0xA5);
	}
	return code;
}

static void answers(const char *text, int code)
{
	static const size_t pieces[] = {100000U, 1U, 7U};
	size_t used = 0U;

	for (size_t i = 0U; i < ARRAY_SIZE(pieces); i++) {
		zassert_equal(feed(text, strlen(text), pieces[i]), code, "pieces of %zu: %u for %s",
			      pieces[i], r.code, text);
		zassert_true((i == 0U) || (used == fake.used), "%s", text);
		used = fake.used;
	}
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	(void)memset(&fake, 0, sizeof(fake));
	fake.body_code = 200;
}

ZTEST(http_request, test_the_way_and_the_address)
{
	static const struct {
		const char *line;
		enum http_way way;
		const char *path;
		const char *query;
	} good[] = {{"GET /small", HTTP_WAY_GET, "/small", ""},
		    {"POST /small?", HTTP_WAY_POST, "/small", ""},
		    {"HEAD /large?again=1", HTTP_WAY_OTHER, "/large", "again=1"},
		    {"PUT /large?a?b", HTTP_WAY_OTHER, "/large", "a?b"},
		    {"GET /large?123456789012345", HTTP_WAY_GET, "/large", "123456789012345"}};
	static const char *const none[] = {
	    "GET /",
	    "GET /smalL",
	    "GET /small/",
	    "GET /large?1234567890123456",
	    "GET http://x/small",
	    "GET /small/2345678901234567890123456789012345678901234567890"};
	char text[128];

	for (size_t i = 0U; i < ARRAY_SIZE(good); i++) {
		(void)snprintf(text, sizeof(text), "%s HTTP/1.1\r\n\r\n", good[i].line);
		answers(text, 200);
		zassert_equal(fake.head.way, good[i].way);
		zassert_str_equal(fake.head.path, good[i].path);
		zassert_str_equal(fake.head.query, good[i].query);
	}
	for (size_t i = 0U; i < ARRAY_SIZE(none); i++) {
		(void)snprintf(text, sizeof(text), "%s HTTP/1.1\r\n\r\n", none[i]);
		answers(text, 404);
	}
	/* 39 characters fit, 40 do not: the route then gets an empty text */
	answers("GET /23456789012345678901234567890123456789 HTTP/1.1\r\n\r\n", 404);
	zassert_equal(strlen(fake.head.path), 39U);
	answers("GET /234567890123456789012345678901234567890 HTTP/1.1\r\n\r\n", 404);
	zassert_equal(strlen(fake.head.path), 0U);
}

/* The field with this number has this text. */
static const char *field(size_t i)
{
	const struct http_head *h = &fake.head;
	const char *const all[] = {h->host, h->origin,	  h->type,  h->auth,
				   h->csrf, h->automatic, h->cookie};

	return all[i];
}

/* The cookies have their own test. */
ZTEST(http_request, test_each_header)
{
	static const struct {
		const char *name;
		size_t cap;
	} all[] = {{"Host", 64U},	   {"ORIGIN", 72U},	   {"content-type", 32U},
		   {"Authorization", 48U}, {"X-Lumnal-Csrf", 33U}, {"x-lumnal-auto", 2U}};
	char text[400];
	char value[200];

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		/* the longest one, and one more */
		(void)memset(value, 0, sizeof(value));
		(void)memset(value, 'v', all[i].cap - 1U);
		(void)snprintf(text, sizeof(text), "GET /small HTTP/1.1\r\n%s: %s\r\n\r\n",
			       all[i].name, value);
		answers(text, 200);
		for (size_t k = 0U; k < ARRAY_SIZE(all); k++) {
			zassert_str_equal(field(k), (k == i) ? value : "", "%s", all[i].name);
		}
		value[all[i].cap - 1U] = 'v';
		(void)snprintf(text, sizeof(text), "GET /small HTTP/1.1\r\n%s: %s\r\n\r\n",
			       all[i].name, value);
		answers(text, 200);
		zassert_str_equal(field(i), "", "too long: %s", all[i].name);
		/* two times, also with the same or an empty value */
		(void)snprintf(text, sizeof(text), "GET /small HTTP/1.1\r\n%s: 1\r\n%s: 1\r\n\r\n",
			       all[i].name, all[i].name);
		answers(text, 200);
		zassert_str_equal(field(i), "", "two: %s", all[i].name);
		(void)snprintf(text, sizeof(text),
			       "GET /small HTTP/1.1\r\n%s:\r\nA: b\r\n%s: 1\r\n\r\n", all[i].name,
			       all[i].name);
		answers(text, 200);
		zassert_str_equal(field(i), "", "empty first: %s", all[i].name);
		/* another name */
		(void)snprintf(text, sizeof(text),
			       "GET /small HTTP/1.1\r\n%sx: 1\r\nx%s: 1\r\n\r\n", all[i].name,
			       all[i].name);
		answers(text, 200);
		zassert_str_equal(field(i), "", "other: %s", all[i].name);
	}
	answers("GET /small HTTP/1.1\r\nHos: 1\r\nHosu: 2\r\nHost: 3\r\n\r\n", 200);
	zassert_str_equal(fake.head.host, "3");
	/* behind the body it is too late */
	answers("POST /small HTTP/1.1\r\nTransfer-Encoding: chunked\r\n\r\n0\r\nHost: x\r\n\r\n",
		200);
	zassert_str_equal(fake.head.host, "");
}

static void cookies(const char *sent, const char *want)
{
	char text[1200];

	(void)snprintf(text, sizeof(text), "GET /small HTTP/1.1\r\nCookie: %s\r\n\r\n", sent);
	answers(text, 200);
	zassert_str_equal(fake.head.cookie, want, "%s", sent);
}

/* Cookies of another device that had this address before stay in the browser. */
ZTEST(http_request, test_cookies)
{
	char other[300];
	char text[1100];
	char ours[128];
	char all[200];

	(void)memset(other, 'v', sizeof(other));
	(void)memcpy(other, "id=", 3U);
	other[sizeof(other) - 1U] = '\0';
	(void)snprintf(ours, sizeof(ours), "__Host-s=%032d;", 5);
	(void)snprintf(all, sizeof(all), "%s__Host-m=%048d;", ours, 7);
	(void)snprintf(text, sizeof(text), "%s; __Host-s=%032d; %s; __Host-m=%048d; %s", other, 5,
		       other, 7, other);
	cookies(text, all);
	(void)snprintf(text, sizeof(text), "__Host-s=%032d; __Host-m=%048d; a=1", 5, 7);
	(void)strcat(all, "a=1"); /* the last one can stay when it is short */
	cookies(text, all);
	(void)snprintf(text, sizeof(text), "a=1; b=2;;  c=3; __Host-s=%032d; ", 5);
	cookies(text, ours);
	cookies("__Host-x=1; __Host-s", "__Host-s");
	/* one of ours that is too long: none */
	(void)snprintf(text, sizeof(text), "__Host-s=%0200d", 5);
	cookies(text, "");
	answers("GET /small HTTP/1.1\r\nCookie: __Host-s=1\r\nCookie: __Host-m=1\r\n\r\n", 200);
	zassert_str_equal(fake.head.cookie, "", "two headers");
}

/* A zero byte must not cut a value, so that the rest is not seen. */
ZTEST(http_request, test_a_zero_byte)
{
	static const char value[] = "GET /small HTTP/1.1\r\nCookie: a\0b\r\n\r\n";
	static const char address[] = "GET /small\0x HTTP/1.1\r\n\r\n";

	if (feed(value, sizeof(value) - 1U, 1U) == 200) {
		zassert_str_equal(fake.head.cookie, "");
	} else {
		zassert_equal(r.code, 400U);
	}
	zassert_true(feed(address, sizeof(address) - 1U, 1U) >= 400);
	zassert_equal(fake.heads, fake.bodies);
}

ZTEST(http_request, test_the_handler_decides_before_the_body)
{
	static const char post[] = "POST /small HTTP/1.1\r\nContent-Length: 5000\r\n\r\n";

	answers(post, 413);
	zassert_equal(fake.heads, 3U);
	fake.head_code = 401;
	answers(post, 401);
	zassert_equal(fake.used, sizeof(post) - 1U);
	zassert_equal(fake.bodies, 0U);
	answers("GET /small HTTP/2.0\r\n\r\n", 400);
	zassert_equal(fake.routes, 6U, "no route for another version");
	answers("GET /small HTTP/1.2\r\n\r\n", 400);
	answers("GET /small HTTP/1.0\r\n\r\n", 401);
}

/* A handler gives a code of HTTP. Something else is a fault of the firmware. */
ZTEST(http_request, test_a_wrong_code)
{
	static const int wrong[] = {0, -1, 199, 600};

	for (size_t i = 0U; i < ARRAY_SIZE(wrong); i++) {
		fake.body_code = wrong[i];
		answers("GET /small HTTP/1.1\r\n\r\n", 500);
		if (wrong[i] != 0) {
			fake.head_code = wrong[i];
			answers("GET /small HTTP/1.1\r\n\r\n", 500);
			fake.head_code = 0;
		}
	}
	fake.body_code = 599;
	answers("GET /small HTTP/1.1\r\n\r\n", 599);
}

static void body_of(const char *path, size_t len, int code)
{
	char text[300];
	int n = snprintf(text, sizeof(text), "POST %s HTTP/1.1\r\nContent-Length: %zu\r\n\r\n",
			 path, len);

	for (size_t i = 0U; i < len; i++) {
		text[(size_t)n + i] = (char)('a' + (char)(i % 26U));
	}
	text[(size_t)n + len] = '\0';
	answers(text, code);
	if (code == 200) {
		zassert_equal(fake.len, len);
		zassert_mem_equal(fake.body, &text[n], len);
	}
	n = snprintf(text, sizeof(text),
		     "POST %s HTTP/1.1\r\nTransfer-Encoding: chunked\r\n\r\n%zx\r\n", path, len);
	(void)memset(&text[n], 'c', len);
	(void)strcpy(&text[(size_t)n + len], "\r\n0\r\n\r\n");
	answers(text, code);
}

ZTEST(http_request, test_the_size_of_the_body)
{
	body_of("/small", 1U, 200);
	body_of("/small", 8U, 200); /* the limit of the handler */
	body_of("/small", 9U, 413);
	body_of("/large", BODY_CAP, 200); /* the memory */
	body_of("/large", BODY_CAP + 1U, 413);
}

ZTEST(http_request, test_the_size_of_the_headers)
{
	static char big[HTTP_REQUEST_HEAD_MAX + 8U];

	for (size_t extra = 0U; extra < 2U; extra++) {
		int n = snprintf(big, sizeof(big), "GET /small HTTP/1.1\r\nX: ");
		size_t rest = HTTP_REQUEST_HEAD_MAX + extra - (size_t)n - 4U;

		(void)memset(&big[n], 'a', rest);
		(void)strcpy(&big[(size_t)n + rest], "\r\n\r\n");
		answers(big, (extra == 0U) ? 200 : 400);
	}
}

/* Plan 39 section 4.5: more requests in one connection, also in one packet. */
ZTEST(http_request, test_two_requests_in_one_packet)
{
	static const char one[] = "POST /small HTTP/1.1\r\nContent-Length: 3\r\n\r\nabc";
	static const char two[] =
	    "POST /small HTTP/1.1\r\nTransfer-Encoding: chunked\r\n\r\n2\r\nde\r\n0\r\n\r\n";
	static const char three[] = "GET /small HTTP/1.1\r\n\r\n";
	static const char *const all[] = {one, two, three};
	static const char *const bodies[] = {"abc", "de", ""};
	char text[300];
	size_t at = 0U;

	(void)snprintf(text, sizeof(text), "%s%s%s", one, two, three);
	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		zassert_equal(feed(&text[at], strlen(text) - at, 1000U), 200);
		zassert_equal(fake.used, strlen(all[i]));
		zassert_equal(fake.len, strlen(bodies[i]));
		zassert_mem_equal(fake.body, bodies[i], fake.len);
		at += fake.used;
	}
	zassert_equal(at, strlen(text));
}

ZTEST(http_request, test_not_http)
{
	answers("\x16\x03\x01\x02", 400);
	answers("GET /small\r\n\r\n", 400);
	answers("GET /small HTTP/1.1\r\nContent-Length: x\r\n\r\n", 400);
	answers("GET /small HTTP/1.1\r\nContent-Length: 5\r\nContent-Length: 6\r\n\r\n", 400);
	answers("GET /small HTTP/1.1\r\nContent-Length: 5\r\nTransfer-Encoding: chunked\r\n\r\n",
		400);
	answers("GET /small HTTP/1.1\r\nTransfer-Encoding: chunked\r\n\r\nx\r\n", 400);
	zassert_equal(fake.bodies, 0U);
}

/* A Content-Length behind a chunked body must not change how the reader cuts the request (SW-032).
 * Found with random input, 2026-12-31. */
ZTEST(http_request, test_a_length_behind_a_chunked_body)
{
	static const char text[] = "POST /small HTTP/1.1\r\nTransfer-Encoding: chunked\r\n\r\n"
				   "0\r\nContent-Length: 4\r\nH: /-\x1c\\";

	answers(text, 400);
	answers("POST /small HTTP/1.1\r\nTransfer-Encoding: chunked\r\n\r\n"
		"0\r\nContent-Length: 9\r\n\r\nGET /small HTTP/1.1\r\n\r\n",
		200); /* the next request is not its body */
}

ZTEST(http_request, test_the_head_of_the_answer)
{
	static const struct {
		int code;
		const char *text;
	} all[] = {{200, "OK"},
		   {202, "Accepted"},
		   {302, "Found"},
		   {400, "Bad Request"},
		   {401, "Unauthorized"},
		   {403, "Forbidden"},
		   {404, "Not Found"},
		   {405, "Method Not Allowed"},
		   {409, "Conflict"},
		   {413, "Payload Too Large"},
		   {415, "Unsupported Media Type"},
		   {429, "Too Many Requests"},
		   {500, "Internal Server Error"},
		   {503, "Service Unavailable"}};
	char want[200];
	char got[200];
	size_t len;

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		fake.body_code = all[i].code;
		answers("GET /small HTTP/1.1\r\n\r\n", all[i].code);
		(void)snprintf(want, sizeof(want),
			       "HTTP/1.1 %d %s\r\nX-A: b\r\nContent-Type: text/plain\r\n"
			       "Content-Length: 5\r\nConnection: keep-alive\r\n\r\n",
			       all[i].code, all[i].text);
		len = http_answer_head(&r, got, sizeof(got));
		zassert_equal(len, strlen(want));
		zassert_str_equal(got, want);
	}
	/* the exact size with its zero, and one less */
	zassert_equal(http_answer_head(&r, got, len + 1U), strlen(want));
	zassert_equal(http_answer_head(&r, got, strlen(want)), 0U);
	answers("GET / HTTP/1.1\r\n\r\n", 404);
	(void)http_answer_head(&r, got, sizeof(got));
	zassert_str_equal(got, "HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n"
			       "Connection: close\r\n\r\n");
}

ZTEST(http_request, test_changed_requests)
{
	static const char *const valid[] = {
	    "POST /small HTTP/1.1\r\nHost: x\r\nCookie: a=b\r\nContent-Length: 3\r\n\r\nabc",
	    "POST /large?a=1 HTTP/1.1\r\nTransfer-Encoding: chunked\r\n\r\n2\r\nde\r\n0\r\n\r\n",
	    "GET /small HTTP/1.1\r\nOrigin: x\r\nX-Lumnal-Csrf: 0123\r\n\r\n"};
	uint32_t seed = 39U;
	uint32_t good = 0U;

	for (uint32_t i = 0U; i < MUTANTS; i++) {
		char text[200];
		size_t len = strlen(valid[i % ARRAY_SIZE(valid)]);
		size_t used;
		int code;

		(void)memcpy(text, valid[i % ARRAY_SIZE(valid)], len);
		for (uint32_t k = 0U; k <= (i % 4U); k++) {
			seed = (seed * 1664525U) + 1013904223U;
			text[(seed >> 8) % len] = (char)(seed >> 24);
		}
		code = feed(text, len, len);
		used = fake.used;
		good += (code == 200) ? 1U : 0U;
		zassert_equal(feed(text, len, 1U + ((seed >> 4) % 40U)), code,
			      "another cut, another answer");
		zassert_equal(used, fake.used);
	}
	TC_PRINT("%u changed requests: %u good\n", MUTANTS, good);
	zassert_true(good > 0U);
}

ZTEST_SUITE(http_request, NULL, NULL, before, NULL, NULL);
