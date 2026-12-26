/* SPDX-License-Identifier: Apache-2.0 */
/* TC-037 (SYS-037, plan 32 section 5): the state of the simulation panel. */
#include <errno.h>
#include <stdio.h>
#include <string.h>

#include <zephyr/sys/util.h>
#include <zephyr/ztest.h>

#include "sim/sim_jenkins.h"
#include "sim/sim_state.h"

static char text[256];

static size_t put(const char *json)
{
	zassert_true(strlen(json) < sizeof(text), "test text");
	(void)strcpy(text, json);
	return strlen(text);
}

static int inputs(const char *json)
{
	size_t len = put(json);

	return sim_state_post_inputs(text, len);
}

static int test(const char *json)
{
	size_t len = put(json);

	return sim_state_post_test(text, len);
}

static void before(void *fixture)
{
	ARG_UNUSED(fixture);
	sim_state_reset();
}

/* Plan 30: values and flows from the page. */
ZTEST(sim_state, test_tc037_push_requests)
{
	static const struct {
		const char *text;
		int rc;
		struct sim_push want;
	} t[] = {
	    {"{\"source\":\"push\",\"state\":\"success\"}",
	     0,
	     {SIM_PUSH_STATE, false, "success", 0}},
	    {"{\"source\":\"jenkins\",\"state\":\"a\"}", 0, {SIM_PUSH_STATE, true, "a", 0}},
	    {"{\"level\":-5,\"source\":\"push\"}", 0, {SIM_PUSH_LEVEL, false, "", -5}},
	    {"{\"source\":\"jenkins\",\"error\":true}", 0, {SIM_PUSH_ERROR, true, "", 0}},
	    {"{\"source\":\"jenkins\",\"error\":false}", -EINVAL, {0}},
	    {"{\"source\":\"other\",\"level\":5}", -EINVAL, {0}},
	    {"{\"source\":\"push\"}", -EINVAL, {0}},
	    {"{\"level\":5}", -EINVAL, {0}},
	    {"{\"source\":\"push\",\"level\":5,\"state\":\"a\"}", -EINVAL, {0}},
	    {"{\"source\":\"push\",\"state\":\"\"}", -EINVAL, {0}},
	    {"{\"source\":\"push\",\"state\":\"123456789012345678901234567890123\"}", -EINVAL, {0}},
	    {"source", -EINVAL, {0}},
	};
	char text[96];

	for (size_t i = 0; i < ARRAY_SIZE(t); i++) {
		struct sim_push got = {0};

		(void)snprintf(text, sizeof(text), "%s", t[i].text);
		zassert_equal(sim_state_parse_push(text, strlen(text), &got), t[i].rc, "%s",
			      t[i].text);
		if (t[i].rc == 0) {
			zassert_equal(got.kind, t[i].want.kind);
			zassert_equal(got.jenkins, t[i].want.jenkins);
			zassert_equal(got.level, t[i].want.level);
			zassert_str_equal(got.state, t[i].want.state);
		}
	}
}

ZTEST(sim_state, test_tc037_flow_requests)
{
	char good[] = "{\"preset\":\"level-gauge\"}";
	char bad[] = "{\"preset\":5}";
	const char *name = NULL;

	zassert_equal(sim_state_parse_flow(good, strlen(good), &name), 0);
	zassert_str_equal(name, "level-gauge");
	zassert_equal(sim_state_parse_flow(bad, strlen(bad), &name), -EINVAL);
}

ZTEST(sim_state, test_tc037_a_test_frame_stays_until_its_end)
{
	struct led_rgb frame[CONFIG_LUMNAL_LED_COUNT];
	char text[] = "{\"led\":0,\"rgb\":\"ff0000\"}";
	uint32_t seq;

	sim_state_reset();
	zassert_false(sim_state_test_on());
	zassert_equal(sim_state_post_test(text, strlen(text)), 1);
	zassert_true(sim_state_test_on());
	zassert_true(sim_state_take_test(frame, CONFIG_LUMNAL_LED_COUNT, &seq));
	zassert_true(sim_state_test_on(), "taken, and still shown");
	sim_state_end_test();
	zassert_false(sim_state_test_on());
}

ZTEST_SUITE(sim_state, NULL, NULL, before, NULL, NULL);

ZTEST(sim_state, test_tc037_start_is_a_good_source_with_default_current)
{
	struct sim_inputs in;

	sim_state_get_inputs(&in);
	zassert_false(in.cc_ok_1a5, NULL);
	zassert_true(in.hold_ok && in.fault_n, NULL);
}

ZTEST(sim_state, test_tc037_inputs_change_only_the_given_keys)
{
	struct sim_inputs in;

	zassert_equal(inputs("{\"cc_ok_1a5\": true}"), 0, NULL);
	zassert_equal(inputs("{\"fault_n\": false}"), 0, NULL);
	sim_state_get_inputs(&in);
	zassert_true(in.cc_ok_1a5, "kept from the first request");
	zassert_true(in.hold_ok, "never given");
	zassert_false(in.fault_n, NULL);
}

ZTEST(sim_state, test_tc037_wrong_inputs_change_nothing)
{
	static const char *const wrong[] = {
	    "",	   "{}",  "x", "{\"cc_ok_1a5\": 1}", "{\"cc_ok_1a5\": true", "{\"other\": true}",
	    "[1]", "null"};
	struct sim_inputs in;

	for (size_t i = 0U; i < ARRAY_SIZE(wrong); i++) {
		zassert_equal(inputs(wrong[i]), -EINVAL, "%s", wrong[i]);
	}
	/* the first key is good, the second is not: neither is applied */
	zassert_equal(inputs("{\"cc_ok_1a5\": true, \"hold_ok\": 5}"), -EINVAL, NULL);
	sim_state_get_inputs(&in);
	zassert_false(in.cc_ok_1a5, NULL);
	zassert_true(in.hold_ok && in.fault_n, NULL);
}

ZTEST(sim_state, test_tc037_one_led_or_all)
{
	struct led_rgb f[36];
	uint32_t seq = 0U;

	zassert_false(sim_state_take_test(f, 36U, &seq), "nothing pending");
	zassert_equal(test("{\"led\": 35, \"rgb\": \"01fFa0\"}"), 1, NULL);
	zassert_true(sim_state_take_test(f, 36U, &seq), NULL);
	zassert_equal(seq, 1U, NULL);
	for (size_t i = 0U; i < 35U; i++) {
		zassert_equal(f[i].r | f[i].g | f[i].b, 0U, "LED %u dark", (unsigned int)i);
	}
	zassert_true((f[35].r == 0x01U) && (f[35].g == 0xFFU) && (f[35].b == 0xA0U), NULL);
	zassert_false(sim_state_take_test(f, 36U, &seq), "only once");

	zassert_equal(test("{\"led\": -1, \"rgb\": \"0a0b0c\"}"), 2, NULL);
	zassert_true(sim_state_take_test(f, 36U, &seq), NULL);
	for (size_t i = 0U; i < 36U; i++) {
		zassert_true((f[i].r == 10U) && (f[i].g == 11U) && (f[i].b == 12U), NULL);
	}
}

ZTEST(sim_state, test_tc037_a_newer_test_frame_replaces_the_pending_one)
{
	struct led_rgb f[40];
	uint32_t seq = 0U;

	(void)memset(f, 0xEE, sizeof(f));
	zassert_equal(test("{\"led\": 0, \"rgb\": \"ff0000\"}"), 1, NULL);
	zassert_equal(test("{\"led\": 1, \"rgb\": \"00ff00\"}"), 2, NULL);
	zassert_true(sim_state_take_test(f, 40U, &seq), NULL);
	zassert_equal(seq, 2U, NULL);
	zassert_equal(f[0].r, 0U, NULL);
	zassert_equal(f[1].g, 255U, NULL);
	zassert_equal(f[39].r, 0U, "entries above the LED count are dark");
}

ZTEST(sim_state, test_tc037_wrong_test_frames_are_refused)
{
	static const char *const wrong[] = {"{\"led\": 36, \"rgb\": \"ff0000\"}",
					    "{\"led\": -2, \"rgb\": \"ff0000\"}",
					    "{\"led\": 0, \"rgb\": \"ff000\"}",
					    "{\"led\": 0, \"rgb\": \"ff00000\"}",
					    "{\"led\": 0, \"rgb\": \"gg0000\"}",
					    "{\"led\": 0}",
					    "{\"rgb\": \"ff0000\"}",
					    "{\"led\": \"0\", \"rgb\": \"ff0000\"}",
					    "{\"led\": 99999999999, \"rgb\": \"ff0000\"}",
					    ""};
	struct led_rgb f[36];
	uint32_t seq;

	for (size_t i = 0U; i < ARRAY_SIZE(wrong); i++) {
		zassert_equal(test(wrong[i]), -EINVAL, "%s", wrong[i]);
	}
	zassert_false(sim_state_take_test(f, 36U, &seq), "nothing pending");
}

ZTEST(sim_state, test_tc037_the_answer_holds_status_and_36_leds_in_order)
{
	static char buf[SIM_STATE_JSON_MAX];
	const struct sim_status st = {
	    .level = 1U,
	    .budget_ua = 396400U,
	    .backoff_s = 59U,
	    .locked = true,
	    .seq = 7U,
	    .store = 5U,
	    .inputs = {.cc_ok_1a5 = true, .hold_ok = false, .fault_n = true}};
	struct led_rgb f[40] = {{1U, 2U, 3U}};
	const char *head =
	    "{\"n\":1,\"seq\":7,\"level\":1,\"budget_ua\":396400,\"locked\":true,"
	    "\"backoff_s\":59,\"preset\":\"\",\"rank\":0,\"held\":0,\"store\":5,\"test\":false,"
	    "\"cc_ok_1a5\":true,\"hold_ok\":false,\"fault_n\":true,"
	    "\"f\":[\"010203\",\"000000\",";
	int n;

	f[35] = (struct led_rgb){0xFFU, 0U, 0x10U};
	f[36] = (struct led_rgb){0xAAU, 0xAAU, 0xAAU};
	sim_state_put_frame(f, 40U); /* a longer frame is cut, not written past the end */
	sim_state_put_status(&st);
	n = sim_state_frame_json(buf, sizeof(buf));
	zassert_equal(n, (int)strlen(buf), NULL);
	zassert_mem_equal(buf, head, strlen(head), "%s", buf);
	zassert_str_equal(&buf[n - 10], "\"ff0010\"]}", "%s", buf);
}

ZTEST(sim_state, test_tc037_the_longest_answer_fits_and_a_short_buffer_is_an_error)
{
	static char buf[SIM_STATE_JSON_MAX];
	const struct sim_status st = {.level = UINT32_MAX,
				      .budget_ua = UINT32_MAX,
				      .backoff_s = UINT32_MAX,
				      .seq = UINT32_MAX,
				      .preset = "a-long-name-of-a-preset-flow",
				      .rank = UINT32_MAX,
				      .held = UINT32_MAX,
				      .store = UINT32_MAX};
	int n;

	sim_state_put_status(&st);
	n = sim_state_frame_json(buf, sizeof(buf));
	zassert_true((n > 0) && (n < (int)sizeof(buf)), "%d", n);
	zassert_equal(sim_state_frame_json(buf, (size_t)n), -ENOMEM, "no room for the end");
	zassert_equal(sim_state_frame_json(buf, 20U), -ENOMEM, NULL);
	zassert_equal(sim_state_frame_json(buf, (size_t)n + 1U), n, "exact size");
}

/* ---- /jenkins (plan 38 M7d) ---- */

static char body[SIM_JENKINS_BODY_MAX + 1U];
static struct connection got;

static int parse(const char *json)
{
	zassert_true(strlen(json) < sizeof(body), "test text");
	(void)strcpy(body, json);
	return sim_jenkins_parse(body, strlen(body), &got);
}

/* {"key":"aaa..."} with n characters */
static const char *long_text(const char *key, size_t n, char c)
{
	static char text[SIM_JENKINS_BODY_MAX];
	int at = snprintf(text, sizeof(text), "{\"%s\":\"", key);

	(void)memset(&text[at], c, n);
	(void)strcpy(&text[(size_t)at + n], "\"}");
	return text;
}

ZTEST(sim_state, test_tc037_jenkins_requests)
{
	static const struct {
		const char *key;
		size_t max;
		int error;
	} limits[] = {{"url", CONNECTION_URL_MAX, -CONNECTION_URL},
		      {"user", CONNECTION_TEXT_MAX, -CONNECTION_USER},
		      {"token", CONNECTION_TEXT_MAX, -CONNECTION_TOKEN},
		      {"time", CONNECTION_TEXT_MAX, -CONNECTION_TIME}};
	static const char *const wrong[] = {"", "[]", "{", "{\"url\":5}", "{\"url\":\"a\"", "null"};

	zassert_ok(parse("{\"url\":\"https://a/b\",\"user\":\"u\",\"token\":\"t\",\"time\":\"n\","
			 "\"cert\":\"AQID\"}"));
	zassert_str_equal(got.url, "https://a/b");
	zassert_str_equal(got.user, "u");
	zassert_str_equal(got.token, "t");
	zassert_str_equal(got.time_server, "n");
	zassert_equal(got.cert_len, 3U);
	zassert_mem_equal(got.cert, "\1\2\3", 3U);
	zassert_ok(parse("{\"url\":\"x\",\"cert\":\"\"}"));
	zassert_equal(got.cert_len + strlen(got.user), 0U, "nothing of the last request");
	for (size_t i = 0U; i < ARRAY_SIZE(limits); i++) {
		zassert_ok(parse(long_text(limits[i].key, limits[i].max, 'a')));
		zassert_equal(parse(long_text(limits[i].key, limits[i].max + 1U, 'a')),
			      limits[i].error, "%s", limits[i].key);
	}
	for (size_t i = 0U; i < ARRAY_SIZE(wrong); i++) {
		zassert_equal(parse(wrong[i]), -SIM_JENKINS_BODY, "%s", wrong[i]);
	}
	/* 4 characters are 3 bytes: 1480 bytes fit, 1482 do not */
	zassert_ok(parse(long_text("cert", 1972U, 'A')));
	zassert_equal(got.cert_len, 1479U);
	zassert_equal(parse(long_text("cert", 1976U, 'A')), -CONNECTION_CERT);
	for (size_t pad = 1U; pad <= 2U; pad++) { /* 1481 and 1480 bytes */
		char text[SIM_JENKINS_BODY_MAX];

		(void)strcpy(text, long_text("cert", 1976U, 'A'));
		(void)memset(strrchr(text, 'A') + 1 - pad, '=', pad);
		zassert_equal(parse(text), (pad == 2U) ? 0 : -CONNECTION_CERT);
	}
	zassert_equal(got.cert_len, 1480U);
	zassert_equal(parse("{\"cert\":\"A*==\"}"), -CONNECTION_CERT);
}

ZTEST(sim_state, test_tc037_jenkins_answer)
{
	static char answer[SIM_JENKINS_JSON_MAX];
	static struct poll_info info;
	const char *want =
	    "{\"url\":\"https://a/b\",\"user\":\"u\",\"token\":true,\"time\":\"n\",\"cert\":"
	    "{\"name\":\"CA\",\"until\":\"2036-12-22\"},\"reason\":\"login\",\"http\":401,"
	    "\"state\":\"\",\"age_s\":2,\"tries_left\":1,\"store\":\"pending\"}";
	int n;

	info = (struct poll_info){.url = "https://a/b",
				  .user = "u",
				  .time_server = "n",
				  .token = true,
				  .cert = {"CA", "2036-12-22"},
				  .reason = POLL_LOGIN,
				  .http = 401U,
				  .age_ms = 2999U,
				  .tries_left = 1U};
	n = sim_jenkins_json(answer, sizeof(answer), &info, CFG_PENDING);
	zassert_equal(n, (int)strlen(want));
	zassert_str_equal(answer, want);
	zassert_equal(sim_jenkins_json(answer, (size_t)n, &info, CFG_PENDING), -ENOMEM);

	(void)memset(info.url, 'u', CONNECTION_URL_MAX);
	(void)memset(info.user, 'u', CONNECTION_TEXT_MAX);
	(void)memset(info.time_server, 't', CONNECTION_TEXT_MAX);
	(void)memset(info.cert.name, 'n', POLL_CERT_NAME_MAX);
	(void)memset(info.state, 's', FLOW_TEXT_MAX);
	info.age_ms = UINT32_MAX;
	info.http = UINT16_MAX;
	for (int r = POLL_NEVER; r < POLL_ABANDONED; r++) {
		info.reason = (enum poll_reason)r;
		for (int s = CFG_SAVED; s <= CFG_UNCLEAN; s++) {
			zassert_true(sim_jenkins_json(answer, sizeof(answer), &info,
						      (enum cfg_service_state)s) > 0);
			zassert_is_null(strstr(answer, "(null)"), "reason %d, store %d", r, s);
		}
	}
}

ZTEST(sim_state, test_tc037_jenkins_refusals)
{
	static const struct {
		int rc;
		const char *want;
	} t[] = {{-CONNECTION_URL, "url"},
		 {-CONNECTION_USER, "user"},
		 {-CONNECTION_TOKEN, "token"},
		 {-CONNECTION_CERT, "cert"},
		 {-CONNECTION_TIME, "time"},
		 {-CONNECTION_TOKEN_AGAIN, "token_again"},
		 {-CONNECTION_CERT_TEXT, "cert_text"},
		 {-CONNECTION_FULL, "full"},
		 {-CONNECTION_WIPED, "wiped"},
		 {-CONNECTION_LOCKED, "locked"},
		 {-EROFS, "locked"},
		 {-SIM_JENKINS_BODY, "body"}};
	char answer[32];
	char want[32];

	for (size_t i = 0U; i < ARRAY_SIZE(t); i++) {
		int n = snprintf(want, sizeof(want), "{\"error\":\"%s\"}", t[i].want);

		zassert_equal(sim_jenkins_error_json(answer, sizeof(answer), t[i].rc), n);
		zassert_str_equal(answer, want);
	}
	zassert_equal(sim_jenkins_error_json(answer, 5U, -CONNECTION_URL), -ENOMEM);
}
