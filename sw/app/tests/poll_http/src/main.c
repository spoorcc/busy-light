/* SPDX-License-Identifier: Apache-2.0 */
/* TC-387 (SYS-007, SW-014, SW-028; plan 38 M4): the request and the answer. Every answer goes in
 * three ways: whole, byte by byte, and in pieces of 7 bytes. */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "poll/jenkins_body.h"
#include "poll/poll_http.h"

#define CHANGED 10000U
#define BODY "{\"lastBuild\":null}" /* 18 bytes */
#define OK "HTTP/1.1 200 OK\r\n"
#define GOOD OK "Content-Length: 18\r\n\r\n" BODY
#define CHUNKED OK "Transfer-Encoding: chunked\r\n\r\n"

static struct poll_http p;
static struct connection c;
static char big[100000];

/* Pieces of `cut` bytes, each a copy of its exact size, so that ASan sees a read behind the end. */
static int feed(const char *text, size_t len, size_t cut)
{
	int rc = 0;

	poll_http_begin(&p);
	for (size_t at = 0U; (at < len) && (rc == 0); at += cut) {
		size_t n = MIN(cut, len - at);
		uint8_t *copy = malloc(n);

		zassert_not_null(copy);
		(void)memcpy(copy, &text[at], n);
		rc = poll_http_feed(&p, copy, n);
		free(copy);
	}
	return rc;
}

/* close: the server closes the connection after the text. */
static void answer(const char *text, size_t len, bool close, int expected)
{
	const size_t cuts[] = {len, 1U, 7U};

	for (size_t i = 0U; i < ARRAY_SIZE(cuts); i++) {
		int rc = feed(text, len, cuts[i]);

		if (close) {
			zassert_equal(rc, 0, "%d before the end: %.60s", rc, text);
			rc = poll_http_feed(&p, NULL, 0U);
		}
		zassert_equal(rc, expected, "%d, pieces of %zu: %.60s", rc, cuts[i], text);
		if (rc != 0) { /* the result stays */
			zassert_equal(poll_http_feed(&p, (const uint8_t *)"x", 1U), rc);
			zassert_equal(poll_http_feed(&p, NULL, 0U), rc);
		}
	}
}

static void good(const char *text, bool close)
{
	answer(text, strlen(text), close, 1);
	zassert_equal(p.status, 200U);
	zassert_equal(p.body_len, 18U);
	zassert_mem_equal(p.body, BODY, 18U);
}

static void fails(const char *text, enum poll_reason reason, uint16_t status)
{
	answer(text, strlen(text), false, -(int)reason);
	zassert_equal(p.status, status, "%.60s", text);
}

static void connection(const char *url, const char *user, const char *token)
{
	c = (struct connection){.time_server = "t", .cert_len = 1U};
	(void)snprintf(c.url, sizeof(c.url), "%s", url);
	(void)snprintf(c.user, sizeof(c.user), "%s", user);
	(void)snprintf(c.token, sizeof(c.token), "%s", token);
	zassert_ok(connection_check(&c));
}

static void request(const char *expected)
{
	char text[POLL_REQUEST_MAX];
	int n = poll_http_request(&c, text, sizeof(text));

	zassert_equal(n, (int)strlen(expected), "%d", n);
	zassert_mem_equal(text, expected, strlen(expected));
}

#define QUERY "/api/json?tree=lastBuild%5Bbuilding,result%5D HTTP/1.1\r\n"
#define REST "Accept: application/json\r\nUser-Agent: lumnal\r\nConnection: close\r\n\r\n"

ZTEST(poll_http, test_request)
{
	connection("https://CI.example.com/job/a%252Fb/", "robot", "11aa");
	request("GET /job/a%252Fb" QUERY "Host: ci.example.com\r\n"
		"Authorization: Basic cm9ib3Q6MTFhYQ==\r\n" REST);
	connection("https://ci.example.com:8443/x", "robot", "11aa2");
	request("GET /x" QUERY "Host: ci.example.com:8443\r\n"
		"Authorization: Basic cm9ib3Q6MTFhYTI=\r\n" REST);
	connection("https://ci.example.com:80/x", "robot", "11aa22");
	request("GET /x" QUERY "Host: ci.example.com:80\r\n"
		"Authorization: Basic cm9ib3Q6MTFhYTIy\r\n" REST);
	connection("https://ci.example.com:65535/x", "", "");
	request("GET /x" QUERY "Host: ci.example.com:65535\r\n" REST);
	connection("https://h/x", "~~~", "?>~"); /* the characters + and / */
	request("GET /x" QUERY "Host: h\r\nAuthorization: Basic fn5+Oj8+fg==\r\n" REST);
}

ZTEST(poll_http, test_longest_request)
{
	char url[CONNECTION_URL_MAX + 1U];
	char login[CONNECTION_TEXT_MAX + 1U];
	char text[POLL_REQUEST_MAX];
	int len;

	(void)memset(url, 'a', sizeof(url));
	/* a host of 64 characters: labels of 31, 31 and 0 with the points */
	(void)memcpy(url, "https://", 8U);
	url[8 + 31] = '.';
	url[8 + 63 - 1] = 'b';
	url[8 + 64] = ':';
	(void)memcpy(&url[8 + 65], "65535/", 6U);
	url[CONNECTION_URL_MAX] = '\0';
	(void)memset(login, '~', sizeof(login));
	login[CONNECTION_TEXT_MAX] = '\0';
	connection(url, login, login);
	zassert_equal(strlen(c.host), 64U);
	len = poll_http_request(&c, text, sizeof(text));
	zassert_true(len > 0, "%d", len);
	TC_PRINT("the longest request has %d bytes\n", len);
	zassert_equal(poll_http_request(&c, text, (size_t)len), len);
	(void)memset(text, 'x', sizeof(text));
	zassert_equal(poll_http_request(&c, text, (size_t)len - 1U), -ENOSPC);
	for (size_t i = 0U; i < ((size_t)len - 1U); i++) {
		zassert_equal(text[i], '\0', "a part of the login stays");
	}
	zassert_equal(text[len - 1], 'x', "a write behind the end");
}

ZTEST(poll_http, test_three_kinds_of_length)
{
	good(GOOD, false);
	good(CHUNKED "5\r\n{\"las\r\nd\r\ntBuild\":null}\r\n0\r\n\r\n", false);
	good(CHUNKED "5;x=y\r\n{\"las\r\nd\r\ntBuild\":null}\r\n0\r\nA: b\r\n\r\n", false);
	good(OK "\r\n" BODY, true);
	good("HTTP/1.0 200 OK\r\n\r\n" BODY, true);
	good(OK "Connection: close\r\n\r\n" BODY, true);
	/* a proxy that offers another protocol */
	good(OK "Upgrade: h2\r\nConnection: Upgrade, close\r\n\r\n" BODY, true);
	good("HTTP/1.1 200\r\nContent-Length: 18\r\n\r\n" BODY, false);
	good(GOOD "HTTP/1.1 401 Unauthorized\r\n\r\n", false); /* bytes behind the answer */
}

ZTEST(poll_http, test_interim_answers)
{
	good("HTTP/1.1 100 Continue\r\n\r\n" GOOD, false);
	good("HTTP/1.1 103 Early Hints\r\nLink: </a>\r\n\r\n"
	     "HTTP/1.1 102 Processing\r\n\r\n" GOOD,
	     false);
	fails("HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 401 No\r\n\r\n", POLL_LOGIN, 401U);
	fails("HTTP/1.1 101 Switching Protocols\r\nUpgrade: x\r\nConnection: upgrade\r\n\r\n",
	      POLL_HTTP, 101U);
}

ZTEST(poll_http, test_codes)
{
	static const struct {
		uint16_t code;
		enum poll_reason reason;
	} rows[] = {{201U, POLL_HTTP},	     {204U, POLL_HTTP},	     {299U, POLL_HTTP},
		    {300U, POLL_REDIRECT},   {301U, POLL_REDIRECT},  {302U, POLL_REDIRECT},
		    {307U, POLL_REDIRECT},   {308U, POLL_REDIRECT},  {399U, POLL_REDIRECT},
		    {400U, POLL_HTTP},	     {401U, POLL_LOGIN},     {402U, POLL_HTTP},
		    {403U, POLL_PERMISSION}, {404U, POLL_NOT_FOUND}, {405U, POLL_HTTP},
		    {500U, POLL_HTTP},	     {503U, POLL_HTTP}};
	char text[160];

	for (size_t i = 0U; i < ARRAY_SIZE(rows); i++) {
		(void)snprintf(text, sizeof(text),
			       "HTTP/1.1 %u X\r\nLocation: https://evil.example.com/\r\n"
			       "Content-Length: 18\r\n\r\n" BODY,
			       rows[i].code);
		fails(text, rows[i].reason, rows[i].code);
		zassert_equal(p.body_len, 0U);
	}
}

/* J5: the error page of Jenkins. The headers decide, so the page is not read. */
ZTEST(poll_http, test_large_error_page)
{
	int n =
	    snprintf(big, sizeof(big), "HTTP/1.1 404 Not Found\r\nContent-Length: 85000\r\n\r\n");

	(void)memset(&big[n], '<', 85000U);
	answer(big, (size_t)n + 85000U, false, -POLL_NOT_FOUND);
	answer(big, (size_t)n, false, -POLL_NOT_FOUND);
	zassert_equal(p.body_len, 0U);
}

static size_t body_of(const char *head, size_t len)
{
	int n = snprintf(big, sizeof(big), "%s", head);

	(void)memset(&big[n], 'a', len);
	return (size_t)n + len;
}

ZTEST(poll_http, test_body_limit)
{
	size_t n = body_of(OK "Content-Length: 1024\r\n\r\n", 1024U);

	answer(big, n, false, 1);
	zassert_equal(p.body_len, POLL_BODY_MAX);
	n = body_of(OK "Content-Length: 1025\r\n\r\n", 0U);
	answer(big, n, false, -POLL_ANSWER);
	n = body_of(OK "\r\n", 1024U);
	answer(big, n, true, 1);
	n = body_of(OK "\r\n", 1025U);
	answer(big, n, false, -POLL_ANSWER);
	n = body_of(CHUNKED "401\r\n", 1025U);
	answer(big, n, false, -POLL_ANSWER);
}

/* Headers with `len` bytes in total. */
static size_t headers_of(const char *first, size_t len)
{
	int n = snprintf(big, sizeof(big), "%sX: ", first);

	(void)memset(&big[n], 'a', len - (size_t)n - 4U);
	(void)memcpy(&big[len - 4U], "\r\n\r\n", 4U);
	return len;
}

ZTEST(poll_http, test_header_limit)
{
	size_t n = headers_of(OK "Content-Length: 0\r\n", POLL_HEAD_MAX);

	answer(big, n, false, 1);
	n = headers_of(OK "Content-Length: 0\r\n", POLL_HEAD_MAX + 1U);
	answer(big, n, false, -POLL_ANSWER);
	/* the interim answers count too: they cannot go on without an end */
	for (n = 0U; n < (POLL_HEAD_MAX + 100U); n += 25U) {
		(void)memcpy(&big[n], "HTTP/1.1 100 Continue\r\n\r\n", 25U);
	}
	answer(big, n, false, -POLL_ANSWER);
}

/* Everything that is not body counts, also after the headers (RV-052 finding 3). */
ZTEST(poll_http, test_limit_of_chunk_extensions_and_trailers)
{
	size_t n = headers_of(CHUNKED "0\r\n", 60000U);

	answer(big, n, false, -POLL_ANSWER);
	n = headers_of(CHUNKED "0\r\n", POLL_HEAD_MAX - 300U);
	answer(big, n, false, 1);
	n = body_of(CHUNKED "1;", 60000U);
	answer(big, n, false, -POLL_ANSWER);
}

/* 1024 chunks of one byte: the largest number for a body that fits. */
ZTEST(poll_http, test_many_small_chunks)
{
	size_t n = (size_t)snprintf(big, sizeof(big), "%s", CHUNKED);

	for (size_t i = 0U; i < POLL_BODY_MAX; i++, n += 6U) {
		(void)memcpy(&big[n], "1\r\na\r\n", 6U);
	}
	(void)memcpy(&big[n], "0\r\n\r\n", 5U);
	answer(big, n + 5U, false, 1);
	zassert_equal(p.body_len, POLL_BODY_MAX);
}

ZTEST(poll_http, test_wrong_answers)
{
	static const char *const bad[] = {
	    "GET / HTTP/1.1\r\n\r\n", "<html>", "\r\n\r\nx",
	    "HTTP/2.0 200 OK\r\nContent-Length: 0\r\n\r\n", "HTTP/1.1 abc OK\r\n\r\n",
	    OK "Content-Length: x\r\n\r\n", OK "Content-Length: 1\r\nContent-Length: 2\r\n\r\n",
	    CHUNKED "zz\r\n",
	    /* the body of a 1xx answer is not the answer */
	    "HTTP/1.1 100 X\r\nContent-Length: 18\r\n\r\n" BODY OK "Content-Length: 0\r\n\r\n"};

	for (size_t i = 0U; i < ARRAY_SIZE(bad); i++) {
		answer(bad[i], strlen(bad[i]), false, -POLL_ANSWER);
	}
}

/* The connection closes at each place of an answer. */
ZTEST(poll_http, test_each_cut)
{
	static const char *const texts[] = {GOOD, CHUNKED
					    "5\r\n{\"las\r\nd\r\ntBuild\":null}\r\n0\r\n\r\n"};

	for (size_t i = 0U; i < ARRAY_SIZE(texts); i++) {
		for (size_t n = 0U; n < strlen(texts[i]); n++) {
			answer(texts[i], n, true, -POLL_ANSWER);
		}
	}
}

ZTEST(poll_http, test_body_with_jenkins_body)
{
	const char *state = NULL;

	zassert_equal(feed(GOOD, strlen(GOOD), 7U), 1);
	zassert_ok(jenkins_body_state(p.body, p.body_len, &state));
	zassert_str_equal(state, "unknown");
}

ZTEST(poll_http, test_changed_answers)
{
	static const char *const valid[] = {
	    GOOD, CHUNKED "5\r\n{\"las\r\nd\r\ntBuild\":null}\r\n0\r\n\r\n", OK "\r\n" BODY,
	    "HTTP/1.1 100 Continue\r\n\r\n" GOOD};
	uint32_t seed = 38U;
	uint32_t accepted = 0U;

	for (uint32_t i = 0U; i < CHANGED; i++) {
		char text[128];
		size_t len = strlen(valid[i % ARRAY_SIZE(valid)]);
		int rc;

		(void)memcpy(text, valid[i % ARRAY_SIZE(valid)], len);
		for (uint32_t k = 0U; k <= (i % 3U); k++) {
			seed = (seed * 1664525U) + 1013904223U;
			text[(seed >> 8) % len] = (char)(seed >> 24);
		}
		rc = feed(text, len, 1U + (i % 40U));
		if (rc == 0) {
			rc = poll_http_feed(&p, NULL, 0U);
		}
		zassert_true((rc == 1) || ((rc <= -POLL_LOGIN) && (rc >= -POLL_ANSWER)), "%d", rc);
		zassert_true(p.body_len <= POLL_BODY_MAX);
		accepted += (rc == 1) ? 1U : 0U;
	}
	TC_PRINT("%u of %u changed answers are still correct\n", accepted, CHANGED);
	zassert_between_inclusive(accepted, 1U, CHANGED - 1U);
}

ZTEST_SUITE(poll_http, NULL, NULL, NULL, NULL, NULL);
