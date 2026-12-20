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

#include "adapters/status_json.h"
#include "adapters/status_mapper.h"
#include "core/status_poll.h"
#include "core/status_state.h"
#include "adapters/status_push.h"
#include "adapters/status_source.h"
#include "app/status_app.h"
#include "ports/status_fetch.h"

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

/* ---- push (SYS-003, SYS-004, SYS-005; ADR-0005 item 7 for the neutral body) ---- */

#define PUSH_TOKEN "0123456789abcdef0123456789abcdef"

static int push(struct status_push *p, uint32_t now, const char *token, const char *body)
{
	return status_push_handle(p, now, token, strlen(token), body, strlen(body));
}

static void push_default(struct status_push *p)
{
	zassert_equal(status_push_init(p, PUSH_TOKEN, 1000U, 60U), 0, "init");
}

ZTEST(status_core, test_push_state_is_accepted_and_shown)
{
	struct status_push p;

	push_default(&p);
	zassert_equal(push(&p, 0U, PUSH_TOKEN, "{\"state\":\"failed\"}"), STATUS_PUSH_OK, "accepted");
	zassert_true(p.has_state, "a state is shown");
	zassert_equal(p.state, STATUS_FAILED, "failed");
}

ZTEST(status_core, test_push_level_replaces_the_state)
{
	struct status_push p;

	push_default(&p);
	zassert_equal(push(&p, 0U, PUSH_TOKEN, "{\"state\":\"success\"}"), STATUS_PUSH_OK, "state");
	zassert_equal(push(&p, 0U, PUSH_TOKEN, "{\"level\":500}"), STATUS_PUSH_OK, "level");
	zassert_true(p.has_level, "level shown");
	zassert_equal((unsigned int)p.level_permille, 500U, "500");
	zassert_false(p.has_state, "the level replaces the state");
}

ZTEST(status_core, test_push_wrong_or_missing_token_is_refused_and_changes_nothing)
{
	struct status_push p;

	push_default(&p);
	zassert_equal(push(&p, 0U, PUSH_TOKEN, "{\"state\":\"success\"}"), STATUS_PUSH_OK, "first state");
	zassert_equal(push(&p, 0U, "0123456789abcdef0123456789abcdee", "{\"state\":\"failed\"}"),
		      STATUS_PUSH_UNAUTHORIZED, "one character off");
	zassert_equal(push(&p, 0U, "0123456789abcdef", "{\"state\":\"failed\"}"), STATUS_PUSH_UNAUTHORIZED,
		      "prefix of the token");
	zassert_equal(push(&p, 0U, "", "{\"state\":\"failed\"}"), STATUS_PUSH_UNAUTHORIZED, "empty token");
	zassert_equal(p.state, STATUS_SUCCESS, "state unchanged by refused pushes (SYS-004)");
}

ZTEST(status_core, test_push_body_limit_is_1_KiB)
{
	static char body[STATUS_PUSH_MAX_BODY + 1U];
	struct status_push p;
	size_t n = strlen("{\"state\":\"failed\"}");

	push_default(&p);
	memset(body, ' ', sizeof(body));
	memcpy(body, "{\"state\":\"failed\"}", n);
	body[STATUS_PUSH_MAX_BODY] = ' ';
	zassert_equal(status_push_handle(&p, 0U, PUSH_TOKEN, strlen(PUSH_TOKEN), body, STATUS_PUSH_MAX_BODY),
		      STATUS_PUSH_OK, "1024 bytes");
	zassert_equal(status_push_handle(&p, 0U, PUSH_TOKEN, strlen(PUSH_TOKEN), body, STATUS_PUSH_MAX_BODY + 1U),
		      STATUS_PUSH_TOO_LARGE, "1025 bytes");
}

ZTEST(status_core, test_push_malformed_or_ambiguous_body_is_400)
{
	struct status_push p;

	push_default(&p);
	zassert_equal(push(&p, 0U, PUSH_TOKEN, "not json"), STATUS_PUSH_BAD_REQUEST, "not json");
	zassert_equal(push(&p, 0U, PUSH_TOKEN, "{}"), STATUS_PUSH_BAD_REQUEST, "neither field");
	zassert_equal(push(&p, 0U, PUSH_TOKEN, "{\"state\":\"failed\",\"level\":5}"), STATUS_PUSH_BAD_REQUEST,
		      "both fields");
	zassert_equal(push(&p, 0U, PUSH_TOKEN, "{\"state\":\"unknown\"}"), STATUS_PUSH_BAD_REQUEST, "unknown state");
	zassert_equal(push(&p, 0U, PUSH_TOKEN, "{\"level\":1001}"), STATUS_PUSH_BAD_REQUEST, "above 1000");
	zassert_equal(push(&p, 0U, PUSH_TOKEN, "{\"level\":-1}"), STATUS_PUSH_BAD_REQUEST, "below 0");
	zassert_equal(push(&p, 0U, PUSH_TOKEN, "{\"level\":\"5\"}"), STATUS_PUSH_BAD_REQUEST, "text level");
	zassert_equal(push(&p, 0U, PUSH_TOKEN, "{\"level\":2.5}"), STATUS_PUSH_BAD_REQUEST, "fraction");
	zassert_false(p.has_state, "nothing shown");
	zassert_false(p.has_level, "nothing shown");
}

ZTEST(status_core, test_push_rate_limit_refuses_then_resets_with_the_window)
{
	struct status_push p;

	zassert_equal(status_push_init(&p, PUSH_TOKEN, 3U, 10U), 0, "init");
	zassert_equal(push(&p, 0U, PUSH_TOKEN, "{\"state\":\"success\"}"), STATUS_PUSH_OK, "1");
	zassert_equal(push(&p, 1U, PUSH_TOKEN, "{\"state\":\"success\"}"), STATUS_PUSH_OK, "2");
	zassert_equal(push(&p, 2U, PUSH_TOKEN, "{\"state\":\"success\"}"), STATUS_PUSH_OK, "3");
	zassert_equal(push(&p, 5U, PUSH_TOKEN, "{\"state\":\"failed\"}"), STATUS_PUSH_RATE_LIMITED, "4th in window");
	zassert_equal(p.state, STATUS_SUCCESS, "the refused push changed nothing");
	zassert_equal(push(&p, 10U, PUSH_TOKEN, "{\"state\":\"failed\"}"), STATUS_PUSH_OK, "new window");
	zassert_equal(p.state, STATUS_FAILED, "failed");
}

ZTEST(status_core, test_push_init_limits)
{
	struct status_push p;
	char long_token[STATUS_PUSH_TOKEN_MAX + 2U];

	zassert_equal(status_push_init(&p, "", 1U, 1U), -EINVAL, "empty token");
	memset(long_token, 'x', sizeof(long_token));
	long_token[STATUS_PUSH_TOKEN_MAX + 1U] = '\0';
	zassert_equal(status_push_init(&p, long_token, 1U, 1U), -EINVAL, "65 characters");
	zassert_equal(status_push_init(&p, PUSH_TOKEN, 0U, 1U), -EINVAL, "no requests allowed");
	zassert_equal(status_push_init(&p, PUSH_TOKEN, 1U, 0U), -EINVAL, "zero window");
}

/* SYS-005 (TC-005): random requests, none with the token, never a state change and never a crash */
ZTEST(status_core, test_push_random_requests_never_change_the_state)
{
	static const char alphabet[] = "{}[]\":,0123456789.-+eE truefalsnul\\abcdefSUCCESS";
	static char body[STATUS_PUSH_MAX_BODY + 64U];
	struct status_push p;
	uint32_t seed = 12345U;
	unsigned int ok_count = 0U;

	zassert_equal(status_push_init(&p, PUSH_TOKEN, 1000000U, 1U), 0, "init");
	status_push_handle(&p, 0U, PUSH_TOKEN, strlen(PUSH_TOKEN), "{\"state\":\"success\"}", 19U);
	zassert_equal(p.state, STATUS_SUCCESS, "start state");
	for (unsigned int i = 0U; i < 10000U; i++) {
		size_t n;
		int rc;

		seed = (seed * 1103515245U) + 12345U;
		n = (seed >> 16) % (STATUS_PUSH_MAX_BODY + 64U);
		for (size_t k = 0U; k < n; k++) {
			seed = (seed * 1103515245U) + 12345U;
			body[k] = alphabet[(seed >> 16) % (sizeof(alphabet) - 1U)];
		}
		rc = status_push_handle(&p, 0U, "guess", 5U, body, n);
		if (rc == STATUS_PUSH_OK) {
			ok_count++;
		}
	}
	zassert_equal(ok_count, 0U, "no request with a wrong token is accepted");
	zassert_equal(p.state, STATUS_SUCCESS, "state unchanged after 10000 requests");
}

/* ---- poll application over a fake answer port (SYS-006, SYS-010) ---- */

struct fake_answer {
	int rc;
	struct status_answer ans;
	unsigned int calls;
};

static int fake_answer_fn(void *user, struct status_answer *out)
{
	struct fake_answer *f = user;

	f->calls++;
	if (f->rc == 0) {
		*out = f->ans;
	}
	return f->rc;
}

static void app_init_fake(struct status_app *a, struct fake_answer *f, uint32_t interval_s)
{
	struct status_fetch_port port = {.fetch = fake_answer_fn, .user = f};

	zassert_equal(status_app_init(a, &port, interval_s), 0, "app init");
}

static struct status_answer state_answer(enum status_state st)
{
	struct status_answer ans = {.is_level = false, .state = st, .level_permille = 0U};

	return ans;
}

ZTEST(status_core, test_app_first_pass_shows_the_state)
{
	struct status_app a;
	struct fake_answer f = {.rc = 0, .ans = state_answer(STATUS_SUCCESS), .calls = 0U};
	enum status_state s;

	app_init_fake(&a, &f, STATUS_POLL_DEFAULT_S);
	status_app_pass(&a, 0U);
	zassert_equal(f.calls, 1U, "fetched once");
	zassert_true(status_app_state(&a, &s), "a state is shown");
	zassert_equal(s, STATUS_SUCCESS, "success");
	zassert_false(status_app_in_error(&a), "no error");
}

ZTEST(status_core, test_app_does_not_fetch_before_the_interval)
{
	struct status_app a;
	struct fake_answer f = {.rc = 0, .ans = state_answer(STATUS_RUNNING), .calls = 0U};

	app_init_fake(&a, &f, STATUS_POLL_DEFAULT_S);
	status_app_pass(&a, 0U);
	status_app_pass(&a, 29U);
	zassert_equal(f.calls, 1U, "only the first pass fetched");
	status_app_pass(&a, 30U);
	zassert_equal(f.calls, 2U, "fetched at the interval");
}

ZTEST(status_core, test_app_three_failures_show_the_error_and_recovery_clears_it)
{
	struct status_app a;
	struct fake_answer f = {.rc = -ECONNREFUSED, .ans = state_answer(STATUS_RUNNING), .calls = 0U};
	enum status_state s;

	app_init_fake(&a, &f, STATUS_POLL_DEFAULT_S);
	status_app_pass(&a, 0U);
	status_app_pass(&a, 30U);
	zassert_false(status_app_in_error(&a), "two failures");
	status_app_pass(&a, 60U);
	zassert_true(status_app_in_error(&a), "three failures show the error (SYS-010)");

	f.rc = 0;
	f.ans = state_answer(STATUS_FAILED);
	status_app_pass(&a, 90U);
	zassert_false(status_app_in_error(&a), "one success clears the error");
	zassert_true(status_app_state(&a, &s), "state shown again");
	zassert_equal(s, STATUS_FAILED, "failed");
}

ZTEST(status_core, test_app_failed_poll_keeps_the_last_good_answer)
{
	struct status_app a;
	struct fake_answer f = {.rc = 0, .ans = state_answer(STATUS_UNSTABLE), .calls = 0U};
	enum status_state s;

	app_init_fake(&a, &f, STATUS_POLL_DEFAULT_S);
	status_app_pass(&a, 0U);
	f.rc = -ETIMEDOUT;
	status_app_pass(&a, 30U);
	zassert_true(status_app_state(&a, &s), "still shown");
	zassert_equal(s, STATUS_UNSTABLE, "last good answer kept");
}

ZTEST(status_core, test_app_level_answer_is_shown)
{
	struct status_app a;
	struct status_answer ans = {.is_level = true, .state = STATUS_RUNNING, .level_permille = 500U};
	struct fake_answer f = {.rc = 0, .ans = ans, .calls = 0U};
	uint16_t lvl;
	enum status_state s;

	app_init_fake(&a, &f, STATUS_POLL_DEFAULT_S);
	status_app_pass(&a, 0U);
	zassert_true(status_app_level(&a, &lvl), "level shown");
	zassert_equal((unsigned int)lvl, 500U, "500 permille");
	zassert_false(status_app_state(&a, &s), "no state when a level is shown");
}

ZTEST(status_core, test_app_init_refuses_bad_arguments)
{
	struct status_app a;
	struct status_fetch_port port = {.fetch = NULL, .user = NULL};
	struct fake_answer f = {.rc = 0, .ans = state_answer(STATUS_RUNNING), .calls = 0U};
	struct status_fetch_port good = {.fetch = fake_answer_fn, .user = &f};

	zassert_equal(status_app_init(&a, NULL, 30U), -EINVAL, "no port");
	zassert_equal(status_app_init(&a, &port, 30U), -EINVAL, "port without fetch");
	zassert_equal(status_app_init(&a, &good, 4U), -EINVAL, "interval below 5 s");
}

/* ---- source adapter: bytes, decoding and failed polls (ADR-0005, SYS-006, SYS-007, SYS-010) ---- */

struct fake_fetch {
	int rc;
	const char *body;
	unsigned int calls;
};

static int fake_fetch_fn(void *user, char *buf, size_t cap, size_t *len)
{
	struct fake_fetch *f = user;
	size_t n;

	f->calls++;
	if (f->rc != 0) {
		return f->rc;
	}
	n = strlen(f->body);
	if (n > cap) {
		return -EMSGSIZE;
	}
	memcpy(buf, f->body, n);
	*len = n;
	return 0;
}

static void wire(struct status_app *a, struct status_source_adapter *s, const struct status_source *src,
		 struct fake_fetch *f, uint32_t interval_s)
{
	struct status_raw_port raw = {.fetch = fake_fetch_fn, .user = f};

	zassert_equal(status_source_init(s, src, &raw), 0, "source init");
	zassert_equal(status_app_init(a, &s->port, interval_s), 0, "app init");
}

ZTEST(status_core, test_source_jenkins_answer_is_shown)
{
	struct status_app a;
	struct status_source_adapter s;
	struct status_source src = {.kind = SOURCE_JENKINS, .table = NULL, .level = NULL};
	struct fake_fetch f = {.rc = 0, .body = "{\"building\":false,\"result\":\"SUCCESS\"}", .calls = 0U};
	enum status_state st;

	wire(&a, &s, &src, &f, STATUS_POLL_DEFAULT_S);
	status_app_pass(&a, 0U);
	zassert_equal(f.calls, 1U, "fetched once");
	zassert_true(status_app_state(&a, &st), "a state is shown");
	zassert_equal(st, STATUS_SUCCESS, "success");
	zassert_false(status_app_in_error(&a), "no error");
}

ZTEST(status_core, test_source_connection_failures_show_the_error_and_recovery_clears_it)
{
	struct status_app a;
	struct status_source_adapter s;
	struct status_source src = {.kind = SOURCE_JENKINS, .table = NULL, .level = NULL};
	struct fake_fetch f = {.rc = -ECONNREFUSED, .body = "", .calls = 0U};
	enum status_state st;

	wire(&a, &s, &src, &f, STATUS_POLL_DEFAULT_S);
	status_app_pass(&a, 0U);
	status_app_pass(&a, 30U);
	zassert_false(status_app_in_error(&a), "two failures");
	status_app_pass(&a, 60U);
	zassert_true(status_app_in_error(&a), "three failures show the error (SYS-010)");

	f.rc = 0;
	f.body = "{\"building\":false,\"result\":\"FAILURE\"}";
	status_app_pass(&a, 90U);
	zassert_false(status_app_in_error(&a), "one success clears the error");
	zassert_true(status_app_state(&a, &st), "state shown again");
	zassert_equal(st, STATUS_FAILED, "failed");
}

ZTEST(status_core, test_source_unmappable_answer_is_a_failed_poll)
{
	struct status_app a;
	struct status_source_adapter s;
	struct status_source src = {.kind = SOURCE_JENKINS, .table = NULL, .level = NULL};
	struct fake_fetch f = {.rc = 0, .body = "{\"building\":false,\"result\":\"NOT_BUILT\"}", .calls = 0U};

	wire(&a, &s, &src, &f, STATUS_POLL_DEFAULT_S);
	status_app_pass(&a, 0U);
	status_app_pass(&a, 30U);
	status_app_pass(&a, 60U);
	zassert_true(status_app_in_error(&a), "three unmappable answers");
}

ZTEST(status_core, test_source_answer_larger_than_the_buffer_is_a_failed_poll)
{
	struct status_app a;
	struct status_source_adapter s;
	struct status_source src = {.kind = SOURCE_JENKINS, .table = NULL, .level = NULL};
	struct fake_fetch f = {.rc = -EMSGSIZE, .body = "", .calls = 0U};

	wire(&a, &s, &src, &f, STATUS_POLL_DEFAULT_S);
	status_app_pass(&a, 0U);
	status_app_pass(&a, 30U);
	status_app_pass(&a, 60U);
	zassert_true(status_app_in_error(&a), "too large counts as failed");
}

ZTEST(status_core, test_source_level_answer_is_scaled_and_shown)
{
	struct status_app a;
	struct status_source_adapter s;
	struct status_source src;
	static struct status_level lv;
	struct fake_fetch f = {.rc = 0, .body = "{\"v\":50}", .calls = 0U};
	uint16_t lvl;

	memset(&lv, 0, sizeof(lv));
	strcpy(lv.pointer, "/v");
	lv.min_micro = 0;
	lv.max_micro = 100000000;
	src.kind = SOURCE_LEVEL;
	src.table = NULL;
	src.level = &lv;
	wire(&a, &s, &src, &f, STATUS_POLL_DEFAULT_S);
	status_app_pass(&a, 0U);
	zassert_true(status_app_level(&a, &lvl), "level shown");
	zassert_equal((unsigned int)lvl, 500U, "50 percent");
	zassert_false(status_app_in_error(&a), "no error");
}

ZTEST(status_core, test_source_init_refuses_bad_arguments)
{
	struct status_source_adapter s;
	struct status_source src = {.kind = SOURCE_JENKINS, .table = NULL, .level = NULL};
	struct status_source no_table = {.kind = SOURCE_TABLE, .table = NULL, .level = NULL};
	struct status_source no_level = {.kind = SOURCE_LEVEL, .table = NULL, .level = NULL};
	struct status_source bad_kind = {.kind = (enum status_source_kind)99, .table = NULL, .level = NULL};
	struct status_raw_port raw = {.fetch = fake_fetch_fn, .user = NULL};
	struct status_raw_port no_fetch = {.fetch = NULL, .user = NULL};

	zassert_equal(status_source_init(&s, NULL, &raw), -EINVAL, "no source");
	zassert_equal(status_source_init(&s, &src, NULL), -EINVAL, "no raw port");
	zassert_equal(status_source_init(&s, &src, &no_fetch), -EINVAL, "raw port without fetch");
	zassert_equal(status_source_init(&s, &no_table, &raw), -EINVAL, "table source without table");
	zassert_equal(status_source_init(&s, &no_level, &raw), -EINVAL, "level source without level");
	zassert_equal(status_source_init(&s, &bad_kind, &raw), -EINVAL, "unknown kind");
}
