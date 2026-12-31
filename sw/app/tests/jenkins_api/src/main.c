/* SPDX-License-Identifier: Apache-2.0 */
/* TC-037, TC-390 (SW-029; plan 38 M7d, plan 39 section 4.9): the JSON of the connection. */
#include <errno.h>
#include <stdio.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "web/jenkins_api.h"

static char body[JENKINS_API_BODY_MAX + 1U];
static struct connection got;

static int parse(const char *json)
{
	zassert_true(strlen(json) < sizeof(body), "test text");
	(void)strcpy(body, json);
	return jenkins_api_parse((const uint8_t *)body, strlen(body), &got);
}

/* {"key":"aaa..."} with n characters */
static const char *long_text(const char *key, size_t n, char c)
{
	static char text[JENKINS_API_BODY_MAX];
	int at = snprintf(text, sizeof(text), "{\"%s\":\"", key);

	(void)memset(&text[at], c, n);
	(void)strcpy(&text[(size_t)at + n], "\"}");
	return text;
}

ZTEST(jenkins_api, test_requests)
{
	static const struct {
		const char *key;
		size_t max;
		int error;
	} limits[] = {{"url", CONNECTION_URL_MAX, -CONNECTION_URL},
		      {"user", CONNECTION_TEXT_MAX, -CONNECTION_USER},
		      {"token", CONNECTION_TEXT_MAX, -CONNECTION_TOKEN},
		      {"time", CONNECTION_TEXT_MAX, -CONNECTION_TIME}};
	static const char *const wrong[] = {
	    "", "[]", "{", "{\"url\":\"a\"", "null", "{\"other\":\"a\"}", "{\"url\":\"a\"} x"};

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
	zassert_false(got.old);
	zassert_ok(parse("{\"url\":\"x\",\"old\":true}"));
	zassert_true(got.old);
	zassert_ok(parse("{\"url\":\"x\"}"));
	zassert_false(got.old, "not given is off");
	zassert_equal(parse("{\"url\":\"x\",\"old\":\"true\"}"), -JENKINS_API_BODY);
	for (size_t i = 0U; i < ARRAY_SIZE(limits); i++) {
		zassert_ok(parse(long_text(limits[i].key, limits[i].max, 'a')));
		zassert_equal(parse(long_text(limits[i].key, limits[i].max + 1U, 'a')),
			      limits[i].error, "%s", limits[i].key);
	}
	for (size_t i = 0U; i < ARRAY_SIZE(wrong); i++) {
		zassert_equal(parse(wrong[i]), -JENKINS_API_BODY, "%s", wrong[i]);
	}
	/* 4 characters are 3 bytes: 1480 bytes fit, 1482 do not */
	zassert_ok(parse(long_text("cert", 1972U, 'A')));
	zassert_equal(got.cert_len, 1479U);
	zassert_equal(parse(long_text("cert", 1976U, 'A')), -CONNECTION_CERT);
	for (size_t pad = 1U; pad <= 2U; pad++) { /* 1481 and 1480 bytes */
		char text[JENKINS_API_BODY_MAX];

		(void)strcpy(text, long_text("cert", 1976U, 'A'));
		(void)memset(strrchr(text, 'A') + 1 - pad, '=', pad);
		zassert_equal(parse(text), (pad == 2U) ? 0 : -CONNECTION_CERT);
	}
	zassert_equal(got.cert_len, 1480U);
	zassert_equal(parse("{\"cert\":\"A*==\"}"), -CONNECTION_CERT);
	zassert_equal(parse("{\"cert\":5}"), -CONNECTION_CERT);
	zassert_equal(parse("{\"url\":5}"), -CONNECTION_URL);
}

ZTEST(jenkins_api, test_answer)
{
	static char answer[JENKINS_API_JSON_MAX];
	static struct poll_info info;
	const char *want =
	    "{\"url\":\"https://a/"
	    "b\",\"user\":\"u\",\"token\":true,\"old\":false,\"time\":\"n\",\"cert\":"
	    "{\"name\":\"CA\",\"until\":\"2036-12-22\"},\"reason\":\"login\",\"http\":401,"
	    "\"state\":\"\",\"age_s\":2,\"tries_left\":1,\"store\":\"pending\"}";
	struct text_out t = {.to = answer, .cap = sizeof(answer)};

	info = (struct poll_info){.url = "https://a/b",
				  .user = "u",
				  .time_server = "n",
				  .token = true,
				  .cert = {"CA", "2036-12-22"},
				  .reason = POLL_LOGIN,
				  .http = 401U,
				  .age_ms = 2999U,
				  .tries_left = 1U};
	jenkins_api_info(&t, &info, CFG_PENDING);
	zassert_equal(t.len, strlen(want));
	zassert_str_equal(answer, want);
	info.old = true;
	t.len = 0U;
	jenkins_api_info(&t, &info, CFG_PENDING);
	zassert_not_null(strstr(answer, ",\"old\":true,"));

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
			t.len = 0U;
			jenkins_api_info(&t, &info, (enum cfg_service_state)s);
			zassert_true(text_fits(&t));
			zassert_not_null(
			    strstr(answer, jenkins_api_store((enum cfg_service_state)s)));
		}
	}
}

ZTEST(jenkins_api, test_refusals)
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
		 {-JENKINS_API_BODY, "body"}};

	for (size_t i = 0U; i < ARRAY_SIZE(t); i++) {
		zassert_str_equal(jenkins_api_error(t[i].rc), t[i].want);
	}
}

ZTEST_SUITE(jenkins_api, NULL, NULL, NULL, NULL, NULL);
