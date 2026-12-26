/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-381, TC-382 (SYS-004, SYS-005, SYS-040, SW-026; plan 36 N2, N13): each row of the table of
 * answers. Every request goes in three ways: whole, byte by byte, and in pieces of 7 bytes.
 */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "net/push_config.h"
#include "net/push_http.h"

#define TOKEN "00112233445566778899aabbccddeeff"
#define LINE "POST /api/v1/push HTTP/1.1\r\n"
#define AUTH "Authorization: Bearer " TOKEN "\r\n"
#define STATE "{\"state\":\"success\"}" /* 19 bytes */
#define GOOD LINE "Host: x\r\n" AUTH "Content-Length: 19\r\n\r\n" STATE
#define MUTANTS 10000U

static struct push_http r;
static struct push_gate gate;
static struct {
	uint32_t now;
	int answer;
	uint32_t pushes;
	uint32_t locks;
	bool locked;
	bool other_first; /* while this worker waits for the lock, the other fills the window */
	struct push_event last;
} fake;

static uint32_t now_ms(void *user)
{
	ARG_UNUSED(user);
	return fake.now;
}
static int push(void *user, const struct push_event *event)
{
	ARG_UNUSED(user);
	zassert_false(fake.locked, "the lock of the gate is held during push");
	fake.pushes++;
	fake.last = *event;
	return fake.answer;
}
static void lock(void *user)
{
	ARG_UNUSED(user);
	zassert_false(fake.locked);
	fake.locked = true;
	fake.locks++;
	if (fake.other_first) {
		fake.now++;
		gate.window_ms = fake.now;
		gate.count = CONFIG_LUMNAL_PUSH_RATE;
	}
}
static void unlock(void *user)
{
	ARG_UNUSED(user);
	zassert_true(fake.locked);
	fake.locked = false;
}
static const struct push_http_port port = {now_ms, push, lock, unlock, NULL};
static const struct push_http_port bare = {now_ms, push, NULL, NULL, NULL};

/* The pieces are copies of their exact size, so that ASan sees a read behind the end. */
static int feed(const char *text, size_t len, size_t piece)
{
	int code = 0;

	push_http_begin(&r, &gate, &port);
	for (size_t at = 0U; (at < len) && (code == 0); at += piece) {
		size_t n = MIN(piece, len - at);
		uint8_t *copy = malloc(n);

		zassert_not_null(copy);
		(void)memcpy(copy, &text[at], n);
		code = push_http_feed(&r, copy, n);
		free(copy);
	}
	return code;
}

static void answers_n(const char *text, size_t len, int code, uint32_t pushes)
{
	static const size_t pieces[] = {100000U, 1U, 7U};

	for (size_t i = 0U; i < ARRAY_SIZE(pieces); i++) {
		uint32_t before = fake.pushes;

		push_gate_init(&gate, TOKEN);
		zassert_equal(feed(text, len, pieces[i]), code, "pieces of %zu: %u, not %d, for %s",
			      pieces[i], r.code, code, text);
		zassert_equal(fake.pushes - before, pushes, "%s", text);
	}
}
static void answers(const char *text, int code)
{
	answers_n(text, strlen(text), code, (code == 200) ? 1U : 0U);
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	(void)memset(&fake, 0, sizeof(fake));
	push_gate_init(&gate, TOKEN);
}

ZTEST(push_http, test_an_event)
{
	answers(GOOD, 200);
	zassert_equal(fake.last.kind, PUSH_STATE);
	zassert_str_equal(fake.last.state, "success");
	answers("POST /api/v1/push HTTP/1.0\r\nauthorization: bearer " TOKEN
		"\r\ncontent-length: 11\r\n\r\n{\"level\":7}",
		200);
	zassert_equal(fake.last.level, 7);
	/* chunked, with an interim answer that the client does not get */
	answers(LINE AUTH "Expect: 100-continue\r\nTransfer-Encoding: chunked\r\n\r\n"
			  "a\r\n{\"heartbea\r\n8\r\nt\":true}\r\n0\r\n\r\n",
		200);
	zassert_equal(fake.last.kind, PUSH_HEARTBEAT);
	/* a request for another protocol is a request as each other */
	answers(LINE AUTH
		"Connection: Upgrade\r\nUpgrade: websocket\r\nContent-Length: 19\r\n\r\n" STATE,
		200);
	/* what follows is not read */
	answers(GOOD GOOD, 200);
	zassert_equal(push_http_feed(&r, (const uint8_t *)GOOD, sizeof(GOOD) - 1U), 200);
}

ZTEST(push_http, test_row_1_the_time_limit)
{
	fake.now = UINT32_MAX - 100U; /* the clock starts again at 0 */
	push_http_begin(&r, &gate, &port);
	zassert_equal(push_http_left(&r), CONFIG_LUMNAL_PUSH_REQUEST_MS);
	fake.now += CONFIG_LUMNAL_PUSH_REQUEST_MS - 1U;
	/* bytes do not start it again */
	zassert_equal(push_http_feed(&r, (const uint8_t *)"POST", 4U), 0);
	zassert_equal(push_http_left(&r), 1U);
	fake.now += 1U;
	zassert_equal(push_http_left(&r), 0U);
	fake.now += 100000U;
	zassert_equal(push_http_left(&r), 0U);
}

ZTEST(push_http, test_row_2_not_http)
{
	static char big[PUSH_HEAD_MAX + 64U];
	size_t rest;
	int n;

	answers("\x16\x03\x01\x02", 400);
	answers("BREW /api/v1/push HTTP/1.1\r\n\r\n", 400);
	answers("POST /api/v1/push HTTP/2.0\r\n" AUTH "\r\n", 400);
	answers("POST /api/v1/push HTTP/1.2\r\n" AUTH "\r\n", 400);
	answers("POST /api/v1/push\r\n\r\n", 400);
	answers("GET /other HTTP/3.0\r\n\r\n", 400); /* before rows 3 to 5 */
	answers(LINE "Content-Length: x\r\n\r\n", 400);
	answers(LINE "Content-Length: 5\r\nContent-Length: 6\r\n\r\n", 400);
	answers(LINE "Content-Length: 5\r\nTransfer-Encoding: chunked\r\n\r\n", 400);
	answers(LINE AUTH "Transfer-Encoding: chunked\r\n\r\nx\r\n", 400);
	/* headers of 2048 bytes, and one more */
	for (size_t extra = 0U; extra < 2U; extra++) {
		n = snprintf(big, sizeof(big), LINE AUTH "Content-Length: 19\r\nX: ");
		rest = PUSH_HEAD_MAX + extra - (size_t)n - 4U;
		(void)memset(&big[n], 'a', rest);
		(void)strcpy(&big[(size_t)n + rest], "\r\n\r\n");
		zassert_equal(strlen(big), PUSH_HEAD_MAX + extra);
		(void)strcat(big, STATE);
		answers(big, (extra == 0U) ? 200 : 400);
	}
}

ZTEST(push_http, test_rows_3_and_4_the_address)
{
	answers("POST / HTTP/1.1\r\n\r\n", 404);
	answers("GET /api/v1/pus HTTP/1.1\r\n\r\n", 404); /* before row 4 */
	answers("POST /api/v1/pusH HTTP/1.1\r\n" AUTH "\r\n", 404);
	answers("POST /api/v1/push/ HTTP/1.1\r\n" AUTH "\r\n", 404);
	answers("POST /api/v1/push?a=1 HTTP/1.1\r\n" AUTH "\r\n", 404);
	answers("POST /api/v1/push/0123456789012345678901234567890 HTTP/1.1\r\n\r\n", 404);
	answers("GET /api/v1/push HTTP/1.1\r\n\r\n", 405); /* before row 5 */
	answers("HEAD /api/v1/push HTTP/1.1\r\n\r\n", 405);
	answers("OPTIONS /api/v1/push HTTP/1.1\r\n\r\n", 405);
	answers("PUT /api/v1/push HTTP/1.1\r\n" AUTH "Content-Length: 19\r\n\r\n" STATE, 405);
	answers("CONNECT /api/v1/push HTTP/1.1\r\n\r\n", 405);
}

ZTEST(push_http, test_row_5_the_token)
{
	char text[sizeof(GOOD)];
	size_t at = (size_t)(strstr(GOOD, TOKEN) - GOOD);

	answers(LINE "\r\n", 401);
	answers(LINE "Content-Length: 5000\r\n\r\n", 401); /* before row 7 */
	answers(LINE "Authorization:\r\n\r\n", 401);
	answers(LINE "Authorization: " TOKEN "\r\n\r\n", 401);
	answers(LINE "Authorization: Basic: " TOKEN "\r\n\r\n", 401);
	answers(LINE "Authorization: Bearer  " TOKEN "\r\n\r\n", 401);
	answers(LINE "Authorization: Bearer " TOKEN "0\r\n\r\n", 401);
	answers(LINE "Authorization: Bearer " TOKEN TOKEN TOKEN "\r\n\r\n", 401);
	answers(LINE "Authorization: Bearer 00112233445566778899aabbccddeef\r\n\r\n", 401);
	answers(LINE "Authorization: Bearer 00112233445566778899AABBCCDDEEFF\r\n\r\n", 401);
	answers(LINE AUTH AUTH "Content-Length: 19\r\n\r\n" STATE, 401);
	answers(LINE AUTH "Authorization:\r\nContent-Length: 19\r\n\r\n" STATE, 401);
	answers(LINE "Authorization:\r\n" AUTH "Content-Length: 19\r\n\r\n" STATE, 401);
	answers(LINE AUTH AUTH AUTH "\r\n", 401);
	answers(LINE "X-Authorization: Bearer " TOKEN "\r\n\r\n", 401);
	answers(LINE "Proxy-Authorization-Of-A-Long-Name: Bearer " TOKEN "\r\n\r\n", 401);
	answers(LINE "Authorizatioo: Bearer " TOKEN "\r\n\r\n", 401);
	/* a token behind the body comes too late */
	answers(LINE "Transfer-Encoding: chunked\r\n\r\n0\r\n" AUTH "\r\n", 401);
	/* each character of the token counts */
	for (size_t i = 0U; i < PUSH_TOKEN_LEN; i++) {
		(void)strcpy(text, GOOD);
		text[at + i] = 'g';
		answers(text, 401);
	}
	zassert_equal(fake.locks, 0U, "a wrong token does not count for the rate");
	/* a header behind the body changes nothing */
	answers(LINE AUTH
		"Transfer-Encoding: chunked\r\n\r\n12\r\n{\"heartbeat\":true}\r\n0\r\n" AUTH "\r\n",
		200);
}

ZTEST(push_http, test_row_6_the_rate)
{
	const char *wrong = LINE "\r\n";
	const char *empty = LINE AUTH "\r\n";

	fake.now = UINT32_MAX - 500U; /* the clock starts again at 0 */
	for (uint32_t i = 0U; i < 100U; i++) {
		zassert_equal(feed(wrong, strlen(wrong), 100U), 401);
	}
	fake.now += 900U;
	for (uint32_t i = 0U; i < CONFIG_LUMNAL_PUSH_RATE; i++) {
		/* a request with a wrong body counts too */
		zassert_equal(feed(empty, strlen(empty), 100U), 400, "%u", i);
	}
	zassert_equal(feed(GOOD, strlen(GOOD), 100U), 429);
	fake.now += 999U; /* the window starts with the first request in it */
	zassert_equal(feed(GOOD, strlen(GOOD), 100U), 429);
	/* before row 7 */
	zassert_equal(feed(LINE AUTH "Content-Length: 5000\r\n\r\n",
			   strlen(LINE AUTH "Content-Length: 5000\r\n\r\n"), 100U),
		      429);
	fake.now += 1U;
	for (uint32_t i = 0U; i < CONFIG_LUMNAL_PUSH_RATE; i++) {
		zassert_equal(feed(GOOD, strlen(GOOD), 100U), 200, "%u", i);
	}
	zassert_equal(feed(GOOD, strlen(GOOD), 100U), 429);
	zassert_equal(fake.pushes, CONFIG_LUMNAL_PUSH_RATE);
	zassert_true(fake.locks > 0U);
	/* without a lock */
	push_gate_init(&gate, TOKEN);
	push_http_begin(&r, &gate, &bare);
	zassert_equal(push_http_feed(&r, (const uint8_t *)GOOD, sizeof(GOOD) - 1U), 200);
}

/* RV-050 finding 3: a time from before the lock is older than the window and opened it again. */
ZTEST(push_http, test_the_rate_with_two_workers)
{
	fake.other_first = true;
	zassert_equal(feed(GOOD, strlen(GOOD), 100U), 429);
	fake.other_first = false;
	zassert_equal(feed(GOOD, strlen(GOOD), 100U), 429);
}

/* A body of `len` bytes: a state with space behind it. */
static void body_of(size_t len, bool chunked, int code)
{
	static char text[2U * PUSH_BODY_MAX];
	int n = chunked
		    ? snprintf(text, sizeof(text),
			       LINE AUTH "Transfer-Encoding: chunked\r\n\r\n%zx\r\n", len)
		    : snprintf(text, sizeof(text), LINE AUTH "Content-Length: %zu\r\n\r\n", len);

	(void)memset(&text[n], ' ', len);
	(void)memcpy(&text[n], STATE, sizeof(STATE) - 1U);
	(void)strcpy(&text[(size_t)n + len], chunked ? "\r\n0\r\n\r\n" : "");
	answers(text, code);
}

ZTEST(push_http, test_row_7_the_size)
{
	body_of(PUSH_BODY_MAX, false, 200);
	body_of(PUSH_BODY_MAX + 1U, false, 413);
	body_of(PUSH_BODY_MAX, true, 200);
	body_of(PUSH_BODY_MAX + 1U, true, 413);
	/* decided before the body */
	answers(LINE AUTH "Content-Length: 1025\r\n\r\n", 413);
	answers(LINE AUTH "Content-Length: 9999999999999999999\r\n\r\n", 413);
}

ZTEST(push_http, test_row_8_the_body)
{
	answers(LINE AUTH "\r\n", 400);
	answers(LINE AUTH "Content-Length: 0\r\n\r\n", 400);
	answers(LINE AUTH "Content-Length: 7\r\n\r\nsuccess", 400);
	answers(LINE AUTH "Content-Length: 18\r\n\r\n" STATE, 400);
}

ZTEST(push_http, test_rows_9_to_12_the_flow)
{
	static const int cases[][2] = {
	    {-EAGAIN, 503}, {-ENOENT, 409}, {-EINVAL, 400}, {-EIO, 400}, {0, 200}};

	for (size_t i = 0U; i < ARRAY_SIZE(cases); i++) {
		fake.answer = cases[i][0];
		answers_n(GOOD, strlen(GOOD), cases[i][1], 1U);
	}
}

ZTEST(push_http, test_a_part_of_a_request_has_no_answer)
{
	size_t len = strlen(GOOD);

	for (size_t n = 0U; n < len; n++) {
		push_gate_init(&gate, TOKEN); /* complete headers count for the rate */
		zassert_equal(feed(GOOD, n, 1000U), 0, "%zu bytes", n);
	}
	zassert_equal(fake.pushes, 0U);
}

ZTEST(push_http, test_the_text_of_the_answers)
{
	static const struct {
		int code;
		const char *line;
		const char *header;
	} all[] = {{200, "200 OK", ""},
		   {400, "400 Bad Request", ""},
		   {401, "401 Unauthorized", "WWW-Authenticate: Bearer\r\n"},
		   {404, "404 Not Found", ""},
		   {405, "405 Method Not Allowed", "Allow: POST\r\n"},
		   {409, "409 Conflict", ""},
		   {413, "413 Payload Too Large", ""},
		   {429, "429 Too Many Requests", "Retry-After: 1\r\n"},
		   {503, "503 Service Unavailable", "Retry-After: 1\r\n"},
		   {0, "400 Bad Request", ""}};
	char text[160];

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		(void)snprintf(text, sizeof(text),
			       "HTTP/1.1 %s\r\n%sContent-Length: 0\r\nConnection: close\r\n\r\n",
			       all[i].line, all[i].header);
		zassert_str_equal(push_http_answer(all[i].code), text);
	}
}

ZTEST(push_http, test_changed_requests)
{
	static const char *const valid[] = {
	    GOOD,
	    LINE AUTH "Transfer-Encoding: chunked\r\n\r\n12\r\n{\"heartbeat\":true}\r\n0\r\n\r\n",
	    "GET / HTTP/1.1\r\nHost: x\r\n\r\n"};
	uint32_t seed = 36U;
	uint32_t accepted = 0U;
	uint32_t open = 0U;

	for (uint32_t i = 0U; i < MUTANTS; i++) {
		char text[256];
		size_t len = strlen(valid[i % ARRAY_SIZE(valid)]);
		uint32_t pushes = fake.pushes;
		int code;

		(void)memcpy(text, valid[i % ARRAY_SIZE(valid)], len);
		for (uint32_t k = 0U; k <= (i % 4U); k++) {
			seed = (seed * 1664525U) + 1013904223U;
			text[(seed >> 8) % len] = (char)(seed >> 24);
		}
		push_gate_init(&gate, TOKEN);
		code = feed(text, len, 1U + ((seed >> 4) % 40U));
		zassert_true((code == 0) || ((code >= 200) && (code <= 503)));
		zassert_equal(fake.pushes - pushes, (code == 200) ? 1U : 0U);
		accepted += (code == 200) ? 1U : 0U;
		open += (code == 0) ? 1U : 0U;
	}
	TC_PRINT("%u changed requests: %u accepted, %u not complete\n", MUTANTS, accepted, open);
	zassert_true(accepted > 0U);
}

ZTEST_SUITE(push_http, NULL, NULL, before, NULL, NULL);
