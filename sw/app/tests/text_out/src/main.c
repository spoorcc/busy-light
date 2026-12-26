/* SPDX-License-Identifier: Apache-2.0 */
/* TC-394 (SW-034): the texts of the answers. */
#include <string.h>

#include <zephyr/ztest.h>

#include "net/text_out.h"

static char buffer[128];

static struct text_out room(size_t cap)
{
	(void)memset(buffer, 0x55, sizeof(buffer));
	return (struct text_out){.to = buffer, .cap = cap};
}

ZTEST(text_out, test_the_room)
{
	struct text_out t = room(6U);

	text_put(&t, "abc");
	text_put(&t, "");
	text_put(&t, "de");
	zassert_str_equal(buffer, "abcde");
	zassert_true(text_fits(&t));
	text_put(&t, "f");
	zassert_false(text_fits(&t));
	zassert_equal(t.len, 6U);
	text_put(&t, "");
	text_number(&t, 1U);
	zassert_equal(t.len, 6U, "it stays full");
	zassert_equal(buffer[6], 0x55);
	zassert_str_equal(buffer, "abcde", "the text keeps its end");
}

ZTEST(text_out, test_a_number)
{
	struct text_out t = room(sizeof(buffer));

	text_number(&t, 0U);
	text_put(&t, " ");
	text_number(&t, 1203U);
	text_put(&t, " ");
	text_number(&t, UINT32_MAX);
	zassert_str_equal(buffer, "0 1203 4294967295");
}

ZTEST(text_out, test_json)
{
	struct text_out t = room(sizeof(buffer));

	text_json(&t, "a\"b\\c\n\x1f\x7f</b>\xC3\xA9");
	zassert_str_equal(buffer, "\"a\\\"b\\\\c\\u000a\\u001f\x7f</b>\xC3\xA9\"");
}

ZTEST(text_out, test_utf8)
{
	static const struct {
		const char *text;
		size_t want;
	} all[] = {{"a", 1U},
		   {"\x7F", 1U},
		   {"\x80", 0U},
		   {"\xC1\xBF", 0U}, /* overlong */
		   {"\xC2\x80", 2U},
		   {"\xDF\xBF", 2U},
		   {"\xDF\xC0", 0U},
		   {"\xDF\x7F", 0U},
		   {"\xE0\x9F\xBF", 0U}, /* overlong */
		   {"\xE0\xA0\x80", 3U},
		   {"\xEC\x80\x80", 3U},
		   {"\xED\x9F\xBF", 3U},
		   {"\xED\xA0\x80", 0U}, /* half of a pair */
		   {"\xEF\xBF\xBF", 3U},
		   {"\xEF\xBF\x41", 0U},
		   {"\xF0\x8F\xBF\xBF", 0U}, /* overlong */
		   {"\xF0\x90\x80\x80", 4U},
		   {"\xF1\x80\x80\x80", 4U},
		   {"\xF4\x8F\xBF\xBF", 4U},
		   {"\xF4\x90\x80\x80", 0U}, /* above U+10FFFF */
		   {"\xF5\x80\x80\x80", 0U}};

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		size_t len = strlen(all[i].text);

		zassert_equal(text_utf8((const uint8_t *)all[i].text, len), all[i].want, "%zu", i);
		zassert_equal(text_is_utf8(all[i].text), all[i].want != 0U, "%zu", i);
		if (len > 1U) {
			zassert_equal(text_utf8((const uint8_t *)all[i].text, len - 1U), 0U, "cut");
		}
	}
	zassert_equal(text_utf8((const uint8_t *)"a", 0U), 0U);
	zassert_true(text_is_utf8(""));
	zassert_true(text_is_utf8("caf\xC3\xA9"));
	zassert_false(text_is_utf8("caf\xE9"));
}

ZTEST_SUITE(text_out, NULL, NULL, NULL, NULL, NULL);
