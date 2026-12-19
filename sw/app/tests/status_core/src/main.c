/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Tests of the status core (plan 31 step 1): the restricted JSON extractor, the table, level and
 * Jenkins mappers, and the poll interval. Pure C, host only. Requirements SYS-006 (poll interval and
 * extraction), SYS-007 (Jenkins preset and states), SYS-032 (level scale); limits from ADR-0005 items 2
 * to 6. Test cases TC-006 (polling) and TC-007 (Jenkins preset).
 */
#include <errno.h>
#include <stddef.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "core/status_json.h"
#include "core/status_mapper.h"
#include "core/status_poll.h"
#include "core/status_state.h"

static int extract(const char *json, const char *pointer, struct status_value *v)
{
	return status_json_extract(json, strlen(json), pointer, v);
}

static int map_jenkins(const char *json, enum status_state *out)
{
	return status_map_jenkins(json, strlen(json), out);
}

static int map_level(const struct status_level *l, const char *json, uint16_t *p)
{
	return status_map_level(l, json, strlen(json), p);
}

static int map_table(const struct status_table *t, const char *json, enum status_state *out)
{
	return status_map_table(t, json, strlen(json), out);
}

/* ---- restricted JSON extraction (ADR-0005 items 2 and 3, SYS-006) ---- */

ZTEST_SUITE(status_core, NULL, NULL, NULL, NULL, NULL);

ZTEST(status_core, test_extracts_number_text_bool_and_null)
{
	struct status_value v;

	zassert_equal(extract("{\"a\":{\"n\":42}}", "/a/n", &v), 0, "number");
	zassert_equal(v.type, STATUS_VALUE_NUMBER, "type");
	zassert_equal(v.micro, 42000000, "42 times 10^6");

	zassert_equal(extract("{\"s\":\"SUCCESS\"}", "/s", &v), 0, "text");
	zassert_equal(v.type, STATUS_VALUE_TEXT, "type");
	zassert_equal(v.text_len, 7U, "length");
	zassert_equal(strcmp(v.text, "SUCCESS"), 0, "text value");

	zassert_equal(extract("{\"b\":true}", "/b", &v), 0, "bool");
	zassert_equal(v.type, STATUS_VALUE_BOOL, "type");
	zassert_true(v.boolean, "true");

	zassert_equal(extract("{\"r\":null}", "/r", &v), 0, "null");
	zassert_equal(v.type, STATUS_VALUE_NULL, "type");
}

ZTEST(status_core, test_decimal_numbers_keep_six_fractional_digits)
{
	struct status_value v;

	zassert_equal(extract("{\"x\":-1.5}", "/x", &v), 0, "decimal");
	zassert_equal(v.micro, -1500000, "-1.5 times 10^6");
	zassert_equal(extract("{\"x\":0.000001}", "/x", &v), 0, "six digits");
	zassert_equal(v.micro, 1, "1 micro");
	zassert_equal(extract("{\"x\":0.0000001}", "/x", &v), -EINVAL, "seven digits refused");
	zassert_equal(extract("{\"x\":1e3}", "/x", &v), -EINVAL, "exponent refused as a target");
}

ZTEST(status_core, test_integer_must_fit_thirty_two_bits)
{
	struct status_value v;

	zassert_equal(extract("{\"x\":2147483647}", "/x", &v), 0, "int32 max");
	zassert_equal(extract("{\"x\":2147483648}", "/x", &v), -EINVAL, "int32 max plus one refused");
	zassert_equal(extract("{\"x\":-2147483648}", "/x", &v), 0, "int32 min");
}

ZTEST(status_core, test_array_index_and_missing_path)
{
	struct status_value v;

	zassert_equal(extract("{\"list\":[10,20,30]}", "/list/2", &v), 0, "index");
	zassert_equal(v.micro, 30000000, "third element");
	zassert_equal(extract("{\"list\":[10,20,30]}", "/list/3", &v), -ENOENT, "past the end");
	zassert_equal(extract("{\"list\":[10]}", "/list/x", &v), -EINVAL, "non-numeric index");
	zassert_equal(extract("{\"a\":1}", "/b", &v), -ENOENT, "missing key");
	zassert_equal(extract("{\"a\":1}", "/a/b", &v), -ENOENT, "descend into a number");
}

ZTEST(status_core, test_duplicate_key_on_the_path_is_refused)
{
	struct status_value v;

	zassert_equal(extract("{\"a\":1,\"a\":2}", "/a", &v), -EINVAL, "two keys named a");
	/* only the keys on the path are checked for duplicates; other keys are skipped as they are */
	zassert_equal(extract("{\"a\":1,\"b\":{\"c\":1,\"c\":2}}", "/a", &v), 0, "duplicate elsewhere is skipped");
}

ZTEST(status_core, test_escaped_key_matches_its_decoded_name)
{
	struct status_value v;

	zassert_equal(extract("{\"a\\u0062\":7}", "/ab", &v), 0, "u0062 is b");
	zassert_equal(v.micro, 7000000, "value");
	zassert_equal(extract("{\"a\\\"q\":7}", "/a\"q", &v), 0, "escaped quote");
}

ZTEST(status_core, test_skipped_values_are_checked_for_syntax_and_depth)
{
	struct status_value v;

	zassert_equal(extract("{\"skip\":[1,},\"a\":1}", "/a", &v), -EINVAL, "syntax error in a skipped value");
	zassert_equal(extract("{\"a\":1} x", "/a", &v), -EINVAL, "trailing text");
	zassert_equal(extract("{\"a\":1", "/a", &v), -EINVAL, "unclosed object");
	zassert_equal(extract("{\"s\":\"a\tb\",\"a\":1}", "/a", &v), -EINVAL, "raw control character");
}

/* depth 32 is allowed, 33 is not, also in a skipped part (ADR-0005 item 3) */
static void nested(char *buf, size_t levels)
{
	size_t n = 0U;

	buf[n++] = '{';
	buf[n++] = '\"';
	buf[n++] = 'a';
	buf[n++] = '\"';
	buf[n++] = ':';
	for (size_t i = 1U; i < levels; i++) {
		buf[n++] = '[';
	}
	buf[n++] = '1';
	for (size_t i = 1U; i < levels; i++) {
		buf[n++] = ']';
	}
	buf[n++] = '}';
	buf[n] = '\0';
}

ZTEST(status_core, test_depth_limit_counts_skipped_parts)
{
	static char buf[256];
	struct status_value v;

	/* object at level 1, arrays up to level 32 */
	nested(buf, 32U);
	zassert_equal(extract(buf, "/b", &v), -ENOENT, "depth 32 parses");

	nested(buf, 33U);
	zassert_equal(extract(buf, "/b", &v), -EMSGSIZE, "depth 33 refused");
}

ZTEST(status_core, test_input_limit_is_8_KiB)
{
	static char buf[STATUS_JSON_MAX_INPUT + 1];
	struct status_value v;

	memset(buf, ' ', sizeof(buf));
	buf[0] = '{';
	buf[1] = '\"';
	buf[2] = 'a';
	buf[3] = '\"';
	buf[4] = ':';
	buf[5] = '1';
	buf[6] = '}';
	buf[STATUS_JSON_MAX_INPUT - 1U] = ' ';
	buf[STATUS_JSON_MAX_INPUT] = ' ';
	zassert_equal(status_json_extract(buf, STATUS_JSON_MAX_INPUT, "/a", &v), 0, "8192 bytes");
	zassert_equal(status_json_extract(buf, STATUS_JSON_MAX_INPUT + 1U, "/a", &v), -EMSGSIZE, "8193 bytes");
}

ZTEST(status_core, test_path_limits)
{
	struct status_value v;
	char path[STATUS_JSON_MAX_PATH + 2];

	zassert_equal(extract("{\"a\":1}", "a", &v), -EINVAL, "no leading slash");
	zassert_equal(extract("{\"a\":1}", "/a//b", &v), -EINVAL, "empty segment");
	zassert_equal(extract("{\"a\":1}", "/a~1b", &v), -EINVAL, "no escapes in restricted paths");
	zassert_equal(extract("{\"a\":1}", "/a/*", &v), -ENOENT, "wildcard is a plain key that does not exist");

	/* nine segments: refused (ADR-0005 item 2: depth 8) */
	zassert_equal(extract("{\"a\":1}", "/a/a/a/a/a/a/a/a/a", &v), -EMSGSIZE, "nine segments");

	/* 65 characters: refused (path length 64) */
	memset(path, 'k', sizeof(path));
	path[0] = '/';
	path[STATUS_JSON_MAX_PATH + 1U] = '\0';
	zassert_equal(extract("{\"a\":1}", path, &v), -EMSGSIZE, "65 characters");
}

ZTEST(status_core, test_text_target_limit)
{
	static char json[160];
	struct status_value v;

	/* 65 characters of text in the target: refused, the target buffer holds 64 */
	memset(json, 'x', sizeof(json));
	strcpy(json, "{\"t\":\"");
	memset(json + 6, 'y', 65U);
	strcpy(json + 6 + 65, "\"}");
	zassert_equal(extract(json, "/t", &v), -EMSGSIZE, "65 characters of text");
}

/* ---- table mapper (ADR-0005 items 4 and 6) ---- */

static void make_result_table(struct status_table *t)
{
	memset(t, 0, sizeof(*t));
	strcpy(t->pointer, "/result");
	t->nrows = 2U;
	t->rows[0].match.type = STATUS_VALUE_TEXT;
	strcpy(t->rows[0].match.text, "SUCCESS");
	t->rows[0].match.text_len = 7U;
	t->rows[0].state = STATUS_SUCCESS;
	t->rows[1].match.type = STATUS_VALUE_NULL;
	t->rows[1].state = STATUS_RUNNING;
}

ZTEST(status_core, test_table_maps_exact_text_and_null)
{
	struct status_table t;
	enum status_state s;

	make_result_table(&t);
	zassert_equal(status_table_check(&t), 0, "valid table");
	zassert_equal(map_table(&t, "{\"result\":\"SUCCESS\"}", &s), 0, "text row");
	zassert_equal(s, STATUS_SUCCESS, "success");
	zassert_equal(map_table(&t, "{\"result\":null}", &s), 0, "null row");
	zassert_equal(s, STATUS_RUNNING, "running");
	zassert_equal(map_table(&t, "{\"result\":\"success\"}", &s), -ENOENT, "case differs: no match");
	zassert_equal(map_table(&t, "{\"result\":\"SUCCESS2\"}", &s), -ENOENT, "not a prefix match");
}

ZTEST(status_core, test_table_row_types_do_not_cross_match)
{
	struct status_table t;
	enum status_state s;

	memset(&t, 0, sizeof(t));
	strcpy(t.pointer, "/n");
	t.nrows = 2U;
	t.rows[0].match.type = STATUS_VALUE_NUMBER;
	t.rows[0].match.micro = 1000000;
	t.rows[0].state = STATUS_FAILED;
	t.rows[1].match.type = STATUS_VALUE_BOOL;
	t.rows[1].match.boolean = true;
	t.rows[1].state = STATUS_ABORTED;

	zassert_equal(map_table(&t, "{\"n\":1}", &s), 0, "number 1");
	zassert_equal(s, STATUS_FAILED, "failed");
	zassert_equal(map_table(&t, "{\"n\":true}", &s), 0, "bool true");
	zassert_equal(s, STATUS_ABORTED, "aborted");
	zassert_equal(map_table(&t, "{\"n\":\"1\"}", &s), -ENOENT, "text 1 is not number 1");
	zassert_equal(map_table(&t, "{\"n\":false}", &s), -ENOENT, "false has no row");
}

ZTEST(status_core, test_table_limits)
{
	struct status_table t;

	make_result_table(&t);
	t.nrows = STATUS_TABLE_MAX_ROWS + 1U;
	zassert_equal(status_table_check(&t), -EMSGSIZE, "17 rows refused");
	t.nrows = STATUS_TABLE_MAX_ROWS;
	zassert_equal(status_table_check(&t), 0, "16 rows allowed");
	strcpy(t.pointer, "result");
	zassert_equal(status_table_check(&t), -EINVAL, "pointer must start with a slash");
}

/* ---- Jenkins preset (SYS-007, ADR-0005 item 6) ---- */

ZTEST(status_core, test_jenkins_running_while_building)
{
	enum status_state s;

	zassert_equal(map_jenkins("{\"building\":true,\"result\":null}", &s), 0, "building");
	zassert_equal(s, STATUS_RUNNING, "running");
	/* while building, the result is not read */
	zassert_equal(map_jenkins("{\"building\":true,\"result\":\"FAILURE\"}", &s), 0, "building wins");
	zassert_equal(s, STATUS_RUNNING, "still running");
}

ZTEST(status_core, test_jenkins_results_when_not_building)
{
	enum status_state s;
	static const struct {
		const char *json;
		enum status_state want;
	} cases[] = {
		{"{\"building\":false,\"result\":\"SUCCESS\"}", STATUS_SUCCESS},
		{"{\"building\":false,\"result\":\"UNSTABLE\"}", STATUS_UNSTABLE},
		{"{\"building\":false,\"result\":\"FAILURE\"}", STATUS_FAILED},
		{"{\"building\":false,\"result\":\"ABORTED\"}", STATUS_ABORTED},
	};

	for (size_t i = 0U; i < ARRAY_SIZE(cases); i++) {
		zassert_equal(status_map_jenkins(cases[i].json, strlen(cases[i].json), &s), 0, "result %u", (unsigned int)i);
		zassert_equal(s, cases[i].want, "state %u", (unsigned int)i);
	}
}

ZTEST(status_core, test_jenkins_unmapped_results_are_refused)
{
	enum status_state s;

	/* NOT_BUILT and a null result with the build finished are not in the preset */
	zassert_equal(map_jenkins("{\"building\":false,\"result\":\"NOT_BUILT\"}", &s), -ENOENT, "not built");
	zassert_equal(map_jenkins("{\"building\":false,\"result\":null}", &s), -ENOENT, "null result");
	zassert_equal(map_jenkins("{\"result\":\"SUCCESS\"}", &s), -EINVAL, "building missing");
	zassert_equal(map_jenkins("{\"building\":\"no\",\"result\":\"SUCCESS\"}", &s), -EINVAL, "building not bool");
}

/* ---- level (SYS-032, ADR-0005 item 5) ---- */

static void make_level(struct status_level *l, const char *pointer, int64_t min, int64_t max)
{
	memset(l, 0, sizeof(*l));
	strcpy(l->pointer, pointer);
	l->min_micro = min;
	l->max_micro = max;
}

ZTEST(status_core, test_level_scales_and_clamps)
{
	struct status_level l;
	uint16_t p;

	make_level(&l, "/v", 0, 100000000);
	zassert_equal(status_level_check(&l), 0, "0 to 100 is valid");
	zassert_equal(map_level(&l, "{\"v\":50}", &p), 0, "50");
	zassert_equal((unsigned int)p, 500U, "50 percent");
	zassert_equal(map_level(&l, "{\"v\":-5}", &p), 0, "below min");
	zassert_equal((unsigned int)p, 0U, "clamped to 0");
	zassert_equal(map_level(&l, "{\"v\":250}", &p), 0, "above max");
	zassert_equal((unsigned int)p, 1000U, "clamped to 1000");
	zassert_equal(map_level(&l, "{\"v\":12.5}", &p), 0, "decimal");
	zassert_equal((unsigned int)p, 125U, "12.5 percent");
}

ZTEST(status_core, test_level_refuses_equal_bounds_and_non_numbers)
{
	struct status_level l;
	uint16_t p;

	make_level(&l, "/v", 5000000, 5000000);
	zassert_equal(status_level_check(&l), -EINVAL, "min equal to max");
	make_level(&l, "/v", 0, 100000000);
	zassert_equal(map_level(&l, "{\"v\":\"50\"}", &p), -EINVAL, "text is not a level");
	zassert_equal(map_level(&l, "{\"v\":null}", &p), -EINVAL, "null is not a level");
	zassert_equal(map_level(&l, "{\"w\":1}", &p), -ENOENT, "missing value");
}

ZTEST(status_core, test_level_inverted_range_inverts)
{
	struct status_level l;
	uint16_t p;

	make_level(&l, "/v", 100000000, 0);
	zassert_equal(status_level_check(&l), 0, "inverted range accepted");
	zassert_equal(map_level(&l, "{\"v\":25}", &p), 0, "25 on a 100 to 0 scale");
	zassert_equal((unsigned int)p, 750U, "75 percent");
}

/* ---- poll interval (SYS-006) ---- */

ZTEST(status_core, test_poll_interval_range_and_default)
{
	struct status_poll p;

	zassert_equal(status_poll_init(&p, 4U), -EINVAL, "4 s refused");
	zassert_equal(status_poll_init(&p, 301U), -EINVAL, "301 s refused");
	zassert_equal(status_poll_init(&p, 5U), 0, "5 s");
	zassert_equal(status_poll_init(&p, 300U), 0, "300 s");
	zassert_equal(status_poll_init(&p, STATUS_POLL_DEFAULT_S), 0, "default");
	zassert_equal(STATUS_POLL_DEFAULT_S, 30U, "default is 30 s");
}

ZTEST(status_core, test_poll_due_at_the_interval)
{
	struct status_poll p;

	zassert_equal(status_poll_init(&p, 30U), 0, "init");
	zassert_true(status_poll_due(&p, 0U), "first poll is due at once");
	status_poll_started(&p, 100U);
	zassert_false(status_poll_due(&p, 129U), "not due before the interval");
	zassert_true(status_poll_due(&p, 130U), "due at the interval");
}

/* ---- failed polls (SYS-010): three successive failures show the error indication ---- */

ZTEST(status_core, test_three_successive_failures_show_the_error)
{
	struct status_poll p;

	zassert_equal(status_poll_init(&p, 30U), 0, "init");
	zassert_false(status_poll_in_error(&p), "no error before any poll");
	status_poll_finished(&p, false);
	status_poll_finished(&p, false);
	zassert_false(status_poll_in_error(&p), "two failures are not enough");
	status_poll_finished(&p, false);
	zassert_true(status_poll_in_error(&p), "third failure shows the error");
}

ZTEST(status_core, test_a_success_clears_the_error_and_the_count)
{
	struct status_poll p;

	zassert_equal(status_poll_init(&p, 30U), 0, "init");
	status_poll_finished(&p, false);
	status_poll_finished(&p, false);
	status_poll_finished(&p, true);
	status_poll_finished(&p, false);
	status_poll_finished(&p, false);
	zassert_false(status_poll_in_error(&p), "the success reset the count");
	status_poll_finished(&p, false);
	zassert_true(status_poll_in_error(&p), "three failures again after the success");
}

ZTEST(status_core, test_recovers_after_one_success_and_polling_goes_on)
{
	struct status_poll p;

	zassert_equal(status_poll_init(&p, 30U), 0, "init");
	for (unsigned int i = 0U; i < 10U; i++) {
		status_poll_finished(&p, false);
	}
	zassert_true(status_poll_in_error(&p), "error after many failures");
	zassert_true(status_poll_due(&p, 0U), "still due: polling continues during the error");
	status_poll_finished(&p, true);
	zassert_false(status_poll_in_error(&p), "one success recovers");
}
