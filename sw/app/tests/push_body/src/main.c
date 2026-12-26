/* SPDX-License-Identifier: Apache-2.0 */
/* TC-381 (SYS-040, SYS-005; plan 36 N1, N13): the three forms of a push body. */
#include <errno.h>
#include <stdlib.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "net/push_body.h"

#define MUTANTS 10000U
#define T32 "0123456789abcdef0123456789abcdef"

static struct push_event e;

/* The body is a copy of its exact size, so that ASan sees a read behind the end. */
static int parse(const char *text, size_t len)
{
	uint8_t *copy = malloc((len > 0U) ? len : 1U);
	int rc;

	zassert_not_null(copy);
	(void)memcpy(copy, text, len);
	rc = push_body_parse(copy, len, &e);
	free(copy);
	return rc;
}

static void state(const char *text, const char *name)
{
	zassert_ok(parse(text, strlen(text)), "%s", text);
	zassert_equal(e.kind, PUSH_STATE);
	zassert_str_equal(e.state, name);
}

static void level(const char *number, int32_t value)
{
	char text[96];
	int n = snprintf(text, sizeof(text), "{\"level\":%s}", number);

	zassert_ok(parse(text, (size_t)n), "%s", text);
	zassert_equal(e.kind, PUSH_LEVEL);
	zassert_equal(e.level, value, "%s: %d", number, e.level);
}

static void refused(const char *text)
{
	zassert_equal(parse(text, strlen(text)), -EINVAL, "%s", text);
}

static void level_refused(const char *number)
{
	char text[96];

	(void)snprintf(text, sizeof(text), "{\"level\":%s}", number);
	refused(text);
}

ZTEST(push_body, test_states)
{
	state("{\"state\":\"success\"}", "success");
	state(" \t\r\n{ \t\r\n\"state\" \t\r\n: \t\r\n\"a b\" \t\r\n} \t\r\n", "a b");
	state("{\"state\":\"a\"}", "a");
	state("{\"state\":\"" T32 "\"}", T32);
	refused("{\"state\":\"" T32 "x\"}");
	refused("{\"state\":\"\"}");
	refused("{\"state\":true}");
	refused("{\"state\":success}");
	refused("{\"state\":\"a\\u00e9\"}");
	refused("{\"state\":\"a\\\\\"}");
	refused("{\"state\":\"a\tb\"}");
	refused("{\"state\":\"a\x1f\"}");
	state("{\"state\":\"\x7f\"}", "\x7f");
}

ZTEST(push_body, test_utf8)
{
	static const char *const good[] = {
	    "\xC2\x80",		"\xDF\xBF",	   "\xE0\xA0\x80", "\xE1\x80\x80",
	    "\xED\x9F\xBF",	"\xEE\x80\x80",	   "\xEF\xBF\xBF", "\xF0\x90\x80\x80",
	    "\xF1\x80\x80\x80", "\xF4\x8F\xBF\xBF"};
	static const char *const bad[] = {"\x80",
					  "\xC1\xBF",
					  "\xC2",
					  "\xC2\x41",
					  "\xC2\xC0",
					  "\xE0\x9F\xBF",
					  "\xED\xA0\x80",
					  "\xE1\x80",
					  "\xE1\x80\x41",
					  "\xF0\x8F\xBF\xBF",
					  "\xF4\x90\x80\x80",
					  "\xF5\x80\x80\x80",
					  "\xF1\x80\x80\xC0",
					  "\xFF"};
	char text[64];

	for (size_t i = 0U; i < ARRAY_SIZE(good); i++) {
		(void)snprintf(text, sizeof(text), "{\"state\":\"%s\"}", good[i]);
		state(text, good[i]);
	}
	for (size_t i = 0U; i < ARRAY_SIZE(bad); i++) {
		(void)snprintf(text, sizeof(text), "{\"state\":\"%s\"}", bad[i]);
		refused(text);
		/* the body ends in the character */
		(void)snprintf(text, sizeof(text), "{\"state\":\"%s", bad[i]);
		refused(text);
	}
	/* 31 bytes and a character of two: 33 bytes are too many, 32 fit */
	refused("{\"state\":\"0123456789abcdef0123456789abcde\xC3\xA9\"}");
	state("{\"state\":\"0123456789abcdef0123456789abcd\xC3\xA9\"}",
	      "0123456789abcdef0123456789abcd\xC3\xA9");
}

ZTEST(push_body, test_levels)
{
	level("0", 0);
	level("-0", 0);
	level("42", 42);
	level("-7", -7);
	level("0.4", 0);
	level("0.49999999999999999999999", 0);
	level("0.5", 1);
	level("-0.5", -1);
	level("2.5", 3);
	level("99.9", 100);
	level("1000000", 1000000);
	level("-1000000.000", -1000000);
	level("999999.5", 1000000);
	level_refused("1000000.4");
	level_refused("1000000.01");
	level_refused("-1000000.4");
	level_refused("1000001");
	level_refused("-1000001");
	level_refused("9999999");
	level_refused("10000000");
	level_refused("01");
	level_refused("00");
	level_refused("+1");
	level_refused("-");
	level_refused("--1");
	level_refused(".5");
	level_refused("1.");
	level_refused("1.x");
	level_refused("1e3");
	level_refused("1.5e3");
	level_refused("\"1\"");
	level_refused("NaN");
	level_refused("1 2");
}

ZTEST(push_body, test_heartbeat)
{
	zassert_ok(parse("{\"heartbeat\":true}", 18U));
	zassert_equal(e.kind, PUSH_HEARTBEAT);
	refused("{\"heartbeat\":false}");
	refused("{\"heartbeat\":1}");
	refused("{\"heartbeat\":\"true\"}");
	refused("{\"heartbeat\":TRUE}");
	refused("{\"heartbeat\":truex}");
}

ZTEST(push_body, test_other_objects)
{
	refused("");
	refused(" ");
	refused("{}");
	refused("[]");
	refused("\"state\"");
	refused("{\"state\"}");
	refused("{\"state\" \"a\"}");
	refused("{\"State\":\"a\"}");
	refused("{\"stat\":\"a\"}");
	refused("{\"states\":\"a\"}");
	refused("{state:\"a\"}");
	refused("{\"other\":1}");
	refused("{\"state\":\"a\",\"level\":1}");
	refused("{\"level\":1,\"level\":1}");
	refused("{\"state\":\"a\",}");
	refused("{\"state\":\"a\"}x");
	refused("{\"state\":\"a\"}{}");
	refused("{{\"state\":\"a\"}}");
	refused("\xEF\xBB\xBF{\"state\":\"a\"}");
	refused("\v{\"state\":\"a\"}");
	zassert_equal(parse("{\"state\":\"a\"}\0", 14U), -EINVAL, "a zero byte behind it");
	zassert_equal(parse("{\"state\":\"a\0b\"}", 15U), -EINVAL, "a zero byte in it");
	zassert_equal(parse("{\"level\":1\0}", 12U), -EINVAL);
}

static const char *const valid[] = {"{\"state\":\"success\"}", "{\"state\":\"caf\xC3\xA9 1\"}",
				    "{\"level\":-12.5}", "{ \"heartbeat\" : true }"};

ZTEST(push_body, test_each_cut)
{
	for (size_t i = 0U; i < ARRAY_SIZE(valid); i++) {
		zassert_ok(parse(valid[i], strlen(valid[i])));
		for (size_t n = 0U; n < strlen(valid[i]); n++) {
			zassert_equal(parse(valid[i], n), -EINVAL, "%zu of %s", n, valid[i]);
		}
	}
}

ZTEST(push_body, test_changed_bodies)
{
	uint32_t seed = 36U;
	uint32_t accepted = 0U;

	for (uint32_t i = 0U; i < MUTANTS; i++) {
		char text[64];
		size_t len = strlen(valid[i % ARRAY_SIZE(valid)]);

		(void)memcpy(text, valid[i % ARRAY_SIZE(valid)], len);
		for (uint32_t k = 0U; k <= (i % 3U); k++) {
			seed = (seed * 1664525U) + 1013904223U;
			text[(seed >> 8) % len] = (char)(seed >> 24);
		}
		if (parse(text, len) != 0) {
			continue;
		}
		accepted++;
		if (e.kind == PUSH_STATE) {
			zassert_between_inclusive(strlen(e.state), 1U, FLOW_TEXT_MAX);
		} else if (e.kind == PUSH_LEVEL) {
			zassert_between_inclusive(e.level, -1000000, 1000000);
		} else {
			zassert_equal(e.kind, PUSH_HEARTBEAT);
		}
	}
	TC_PRINT("%u of %u changed bodies are still correct\n", accepted, MUTANTS);
	zassert_between_inclusive(accepted, 1U, MUTANTS - 1U);
}

ZTEST_SUITE(push_body, NULL, NULL, NULL, NULL, NULL);
