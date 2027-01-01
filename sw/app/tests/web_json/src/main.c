/* SPDX-License-Identifier: Apache-2.0 */
/* TC-394, TC-390 (SW-026, SYS-012; plan 39 section 4.9): the bodies that the pages send. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "web/web_json.h"

#define CHANGED 100000U

static char name[8];
static char word[16];
static bool flag;
static uint32_t given;
static const struct web_field fields[] = {
    {.name = "name", .text = name, .cap = sizeof(name)},
    {.name = "flag", .flag = &flag},
    {.name = "word", .text = word, .cap = sizeof(word), .optional = true}};

/* A copy of the exact size, so that ASan sees a read behind the end. */
static const char *read_bytes(const uint8_t *body, size_t len)
{
	uint8_t *copy = malloc(len + 1U);
	const char *wrong;

	zassert_not_null(copy);
	(void)memcpy(&copy[1], body, len);
	(void)memset(name, 0x55, sizeof(name));
	(void)memset(word, 0x55, sizeof(word));
	wrong = web_json_read(&copy[1], len, fields, ARRAY_SIZE(fields), &given);
	free(copy);
	return wrong;
}
static const char *read_text(const char *body)
{
	return read_bytes((const uint8_t *)body, strlen(body));
}

ZTEST(web_json, test_good_bodies)
{
	zassert_is_null(read_text("{\"name\":\"abc\",\"flag\":true}"));
	zassert_str_equal(name, "abc");
	zassert_true(flag);
	zassert_equal(given, 3U);
	zassert_is_null(
	    read_text(" { \"word\" : \"\" ,\t\"flag\" :false\r\n, \"name\": \"1234567\" } "));
	zassert_str_equal(name, "1234567");
	zassert_str_equal(word, "");
	zassert_false(flag);
	zassert_equal(given, 7U);
}

ZTEST(web_json, test_escapes)
{
	zassert_is_null(
	    read_text("{\"flag\":true,\"name\":\"a\",\"word\":\"\\\"\\\\\\/\\b\\f\\n\\r\\t\"}"));
	zassert_str_equal(word, "\"\\/\b\f\n\r\t");
	zassert_is_null(
	    read_text("{\"flag\":true,\"name\":\"a\",\"word\":\"\\u0041\\u00e9\\u20AC\"}"));
	zassert_str_equal(word, "A\xC3\xA9\xE2\x82\xAC");
	zassert_is_null(read_text(
	    "{\"flag\":true,\"name\":\"a\",\"word\":\"\\ud83d\\uDE00\xF0\x9F\x98\x80\"}"));
	zassert_str_equal(word, "\xF0\x9F\x98\x80\xF0\x9F\x98\x80");
	zassert_is_null(
	    read_text("{\"flag\":true,\"name\":\"a\",\"word\":\"\\u007f\\u0080\\u07ff\"}"));
	zassert_str_equal(word, "\x7F\xC2\x80\xDF\xBF");
	zassert_is_null(
	    read_text("{\"flag\":true,\"name\":\"a\",\"word\":\"\\u0800\\uffff\\udbff\\udfff\"}"));
	zassert_str_equal(word, "\xE0\xA0\x80\xEF\xBF\xBF\xF4\x8F\xBF\xBF");
}

ZTEST(web_json, test_a_wrong_field)
{
	static const struct {
		const char *body;
		const char *field;
	} all[] = {
	    {"{}", "name"},
	    {"{\"name\":\"a\"}", "flag"},
	    {"{\"flag\":true}", "name"},
	    {"{\"name\":\"12345678\",\"flag\":true}", "name"}, /* one too many */
	    {"{\"name\":\"123456\xC3\xA9\",\"flag\":true}", "name"},
	    {"{\"name\":1}", "name"},
	    {"{\"name\":null}", "name"},
	    {"{\"name\":true}", "name"},
	    {"{\"name\":[]}", "name"},
	    {"{\"name\":\"a", "name"},
	    {"{\"name\":\"\xE9\"}", "name"},
	    {"{\"name\":\"a\nb\"}", "name"},
	    {"{\"name\":\"\\x\"}", "name"},
	    {"{\"name\":\"\\", "name"},
	    {"{\"name\":\"\\u0000\"}", "name"}, /* a zero byte would hide what follows */
	    {"{\"name\":\"\\u12\"}", "name"},
	    {"{\"name\":\"\\u123g\"}", "name"},
	    {"{\"name\":\"\\u123@\"}", "name"},
	    {"{\"name\":\"\\ud83d\"}", "name"},
	    {"{\"name\":\"\\ude00\\ud83d\"}", "name"},
	    {"{\"name\":\"\\ud83d\\u12\"}", "name"},
	    {"{\"name\":\"\\ud83d\\u0041\"}", "name"},
	    {"{\"name\":\"\\ud83d\\ue000\"}", "name"},
	    {"{\"flag\":\"true\"}", "flag"},
	    {"{\"flag\":1}", "flag"},
	    {"{\"flag\":tru}", "flag"},
	};

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		const char *wrong = read_text(all[i].body);

		zassert_not_null(wrong, "%s", all[i].body);
		zassert_str_equal(wrong, all[i].field, "%s", all[i].body);
	}
	zassert_not_null(read_bytes((const uint8_t *)"{\"name\":\"a\0b\"}", 14U));
}

ZTEST(web_json, test_a_wrong_body)
{
	static const char *const all[] = {
	    "",
	    " ",
	    "[]",
	    "\"name\"",
	    "{",
	    "{\"name\"",
	    "{\"name\" \"a\"}",
	    "{name:\"a\"}",
	    "{\"name\":\"a\",}",
	    "{\"name\":\"a\" \"flag\":true}",
	    "{\"name\":\"a\",\"name\":\"b\",\"flag\":true}", /* two times */
	    "{\"name\":\"a\",\"flag\":true,\"other\":1}",
	    "{\"name\":\"a\",\"flag\":true,\"a name that is much too long\":1}",
	    "{\"name\":\"a\",\"flag\":true",
	    "{\"name\":\"a\",\"flag\":true}}",
	    "{\"name\":\"a\",\"flag\":true} x",
	    "{\"name\":\"a\",\"flag\":truefalse}",
	};

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		const char *wrong = read_text(all[i]);

		zassert_not_null(wrong, "%s", all[i]);
		zassert_str_equal(wrong, "", "%s", all[i]);
	}
}

ZTEST(web_json, test_a_raw_text)
{
	static const struct {
		const char *body;
		const char *want; /* NULL: wrong */
	} all[] = {{"{\"cert\":\"AQ+/=\"}", "AQ+/="},
		   {"{\"cert\":\"\"}", ""},
		   {"{\"cert\":\"a\\/b\"}", NULL},
		   {"{\"cert\":\"a b\"}", NULL},
		   {"{\"cert\":\"a\xC3\xA9\"}", NULL},
		   {"{\"cert\":\"ab", NULL},
		   {"{\"cert\":5}", NULL},
		   {"{\"cert\":\"a\x7F\"}", NULL}};

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		struct web_raw raw = {0};
		const struct web_field one = {.name = "cert", .raw = &raw};
		const char *wrong = web_json_read((const uint8_t *)all[i].body, strlen(all[i].body),
						  &one, 1U, &given);

		if (all[i].want == NULL) {
			zassert_equal_ptr(wrong, one.name, "%s", all[i].body);
			continue;
		}
		zassert_is_null(wrong);
		zassert_equal(raw.len, strlen(all[i].want));
		zassert_mem_equal(raw.at, all[i].want, raw.len);
	}
}

ZTEST(web_json, test_cuts_and_changes)
{
	static const char good[] =
	    "{\"name\":\"ab\\u00e9\",\"word\":\"\\ud83d\\ude00 \xE2\x82\xAC\",\"flag\":false}";
	uint32_t seed = 7U;
	uint32_t accepted = 0U;

	zassert_is_null(read_text(good));
	for (size_t len = 0U; len < (sizeof(good) - 1U); len++) {
		zassert_not_null(read_bytes((const uint8_t *)good, len), "cut at %zu", len);
	}
	for (uint32_t i = 0U; i < CHANGED; i++) {
		uint8_t body[sizeof(good) - 1U];

		(void)memcpy(body, good, sizeof(body));
		for (uint32_t k = 0U; k < (1U + (i & 1U)); k++) {
			seed = (seed * 1103515245U) + 12345U;
			body[(seed >> 16U) % sizeof(body)] = (uint8_t)(seed >> 8U);
		}
		if (read_bytes(body, sizeof(body)) == NULL) {
			accepted++;
			zassert_true(strlen(name) < sizeof(name));
			zassert_true(strlen(word) < sizeof(word));
		}
	}
	zassert_between_inclusive(accepted, 100U, CHANGED - 100U);
}

ZTEST(web_json, test_numbers)
{
	static const struct {
		const char *text;
		uint32_t want;
	} good[] = {{"0", 0U}, {"100", 100U}, {"007", 7U}, {"9999999", 9999999U}};
	static const char *const bad[] = {"10000000", "4294967296", "-1",  "1.5",
					  "\"1\"",    "",	    "1e2", "true"};
	uint32_t number;
	const struct web_field f = {.name = "n", .number = &number};
	uint32_t given;
	char body[40];

	for (size_t i = 0U; i < ARRAY_SIZE(good); i++) {
		(void)snprintf(body, sizeof(body), "{\"n\": %s }", good[i].text);
		zassert_is_null(web_json_read((uint8_t *)body, strlen(body), &f, 1U, &given));
		zassert_equal(number, good[i].want);
		zassert_equal(given, 1U);
	}
	for (size_t i = 0U; i < ARRAY_SIZE(bad); i++) {
		(void)snprintf(body, sizeof(body), "{\"n\":%s}", bad[i]);
		zassert_not_null(web_json_read((uint8_t *)body, strlen(body), &f, 1U, &given), "%s",
				 body);
	}
}

ZTEST_SUITE(web_json, NULL, NULL, NULL, NULL, NULL);
