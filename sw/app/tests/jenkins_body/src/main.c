/* SPDX-License-Identifier: Apache-2.0 */
/* TC-387 (SYS-007; plan 38 M3): the answer of Jenkins. J1 to J4 are answers of Jenkins 2.580.3. */
#include <stdlib.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "poll/jenkins_body.h"

#define CHANGED 10000U
#define JOB "{\"_class\":\"hudson.model.FreeStyleProject\",\"lastBuild\":"
#define BUILD JOB "{\"_class\":\"hudson.model.FreeStyleBuild\","
#define LAST "{\"lastBuild\":"

static const char *found;

/* The body is a copy of its exact size, so that ASan sees a read behind the end. */
static int parse(const char *text, size_t len)
{
	uint8_t *copy = malloc((len > 0U) ? len : 1U);
	int rc;

	zassert_not_null(copy);
	(void)memcpy(copy, text, len);
	found = NULL;
	rc = jenkins_body_state(copy, len, &found);
	free(copy);
	return rc;
}

static void state(const char *text, const char *name)
{
	zassert_ok(parse(text, strlen(text)), "%s", text);
	zassert_str_equal(found, name, "%s", text);
}

static void refused(const char *text)
{
	zassert_equal(parse(text, strlen(text)), -POLL_ANSWER, "%s", text);
	zassert_is_null(found);
}

static void no_job(const char *text)
{
	zassert_equal(parse(text, strlen(text)), -POLL_NOT_A_JOB, "%s", text);
}

ZTEST(jenkins_body, test_real_answers)
{
	state(BUILD "\"building\":false,\"result\":\"SUCCESS\"}}", "success");
	state(BUILD "\"building\":false,\"result\":\"FAILURE\"}}", "failure");
	state(BUILD "\"building\":false,\"result\":\"UNSTABLE\"}}", "unstable");
	state(BUILD "\"building\":false,\"result\":\"ABORTED\"}}", "aborted");
	state(BUILD "\"building\":true,\"result\":null}}", "building");
	state(JOB "null}", "unknown");
	no_job("{\"_class\":\"hudson.model.Hudson\"}");
	no_job("{\"_class\":\"hudson.model.FreeStyleBuild\"}");
}

ZTEST(jenkins_body, test_table)
{
	state(LAST "{\"building\":false,\"result\":\"NOT_BUILT\"}}", "unknown");
	state(LAST "{\"building\":false,\"result\":null}}", "unknown");
	state(LAST "{\"building\":false}}", "unknown");
	state(LAST "{\"building\":true}}", "building");
	state(LAST "{\"result\":\"FAILURE\",\"building\":true}}", "building");
	state(LAST "{\"building\":true,\"result\":\"OTHER\"}}", "building");
	state(LAST "{\"result\":[1],\"building\":true}}", "building");
	state(" { \"lastBuild\"\t:\n{ \"building\" : false ,\r\"result\" : \"SUCCESS\" } } ",
	      "success");
	refused(LAST "{\"building\":false,\"result\":\"OTHER\"}}");
	refused(LAST "{\"building\":false,\"result\":\"success\"}}");
	refused(LAST "{\"building\":false,\"result\":\"SUCCES\\u0053\"}}");
	refused(LAST "{\"building\":false,\"result\":1}}");
	refused(LAST "{\"result\":\"SUCCESS\"}}");
	refused(LAST "{}}");
	refused(LAST "{\"building\":null}}");
	refused(LAST "{\"building\":\"true\"}}");
	refused(LAST "{\"building\":1}}");
	refused(LAST "[]}");
	refused(LAST "true}");
	refused(LAST "nul}");
}

ZTEST(jenkins_body, test_double_members)
{
	refused(LAST "null,\"lastBuild\":null}");
	refused(LAST "{\"building\":true,\"building\":true}}");
	refused(LAST "{\"building\":true,\"result\":null,\"result\":null}}");
}

ZTEST(jenkins_body, test_objects)
{
	no_job("{}");
	no_job(" { } ");
	no_job("{\"LastBuild\":null}");
	no_job("{\"last\\u0042uild\":null}");
	refused("");
	refused("null");
	refused("[]");
	refused("<html>");
	refused("{} x");
	refused("{}{}");
	refused("{,}");
	refused("{\"a\":1,}");
	refused("{\"a\"}");
	refused("{\"a\" 1}");
	refused("{a:1}");
	refused("{\"a\":}");
	refused("{\"a\":1 \"b\":2}");
	refused(LAST "{\"building\":true,}}");
	refused(LAST "{\"building\":true}");
	refused(LAST "{\"building\":true \"a\":1}}");
	refused(LAST "{\"building\"}}");
	refused(LAST "{\"other\":}}");
	refused("\xEF\xBB\xBF{}");
	zassert_equal(parse("{}\0", 3U), -POLL_ANSWER, "a zero byte behind it");
}

/* {"x":<value>} */
static int other(const char *value)
{
	char text[128];
	int n = snprintf(text, sizeof(text), "{\"x\":%s}", value);

	return parse(text, (size_t)n);
}

ZTEST(jenkins_body, test_other_values)
{
	static const char *const good[] = {"0",
					   "-0",
					   "12",
					   "-1.05",
					   "1e5",
					   "1E+5",
					   "0.1e-5",
					   "true",
					   "false",
					   "null",
					   "\"\"",
					   "\"a\\\"\\\\\\/\\b\\f\\n\\r\\t\\u00e9\\uABCDb\"",
					   "\"\xC3\xA9\"",
					   "[]",
					   "{}",
					   "[ ]",
					   "{ }",
					   "[1 , \"a\" , [ ] , { \"b\" : { } } ]",
					   "{\"a\":[1,{\"b\":2}],\"c\":3}"};
	static const char *const bad[] = {
	    "01",	   "+1",	  "-",	      ".5",	   "1.",      "1e",
	    "1e+",	   "1e-",	  "tru",      "True",	   "nulll",   "\"",
	    "\"a",	   "\"\\\"",	  "\"\\x\"",  "\"\\",	   "\"\\u",   "\"\\u12\"",
	    "\"\\u123g\"", "\"\\u:000\"", "\"a\nb\"", "[",	   "[1",      "[1,]",
	    "[,1]",	   "[1 2]",	  "[1}",      "{\"a\":1]", "{\"a\"}", "{\"a\":1,}",
	    "{1:2}",	   "{\"a\":1,2}", "]"};

	for (size_t i = 0U; i < ARRAY_SIZE(good); i++) {
		zassert_equal(other(good[i]), -POLL_NOT_A_JOB, "%s", good[i]);
	}
	for (size_t i = 0U; i < ARRAY_SIZE(bad); i++) {
		zassert_equal(other(bad[i]), -POLL_ANSWER, "%s", bad[i]);
	}
}

ZTEST(jenkins_body, test_depth)
{
	/* the object itself is level 1, and lastBuild is level 2 */
	zassert_equal(other("[[[[[[[1]]]]]]]"), -POLL_NOT_A_JOB, "level 8");
	zassert_equal(other("[[[[[[[[1]]]]]]]]"), -POLL_ANSWER, "level 9");
	zassert_equal(other("[[[[[[[{}]]]]]]]"), -POLL_ANSWER, "level 9, empty");
	zassert_equal(other("{\"a\":[{\"a\":[{\"a\":[{}]}]}]}"), -POLL_NOT_A_JOB, "both kinds");
	state(LAST "{\"building\":true,\"x\":[[[[[[1]]]]]]}}", "building");
	refused(LAST "{\"building\":true,\"x\":[[[[[[[1]]]]]]]}}");
}

static const char *const valid[] = {
    BUILD "\"building\":false,\"result\":\"SUCCESS\"}}",
    BUILD "\"building\":true,\"result\":null}}", JOB "null}",
    "{\"_class\":\"a\\u00e9\",\"x\":[1.5e3,{\"y\":[]}],\"lastBuild\":{\"building\":false}}"};

ZTEST(jenkins_body, test_each_cut)
{
	for (size_t i = 0U; i < ARRAY_SIZE(valid); i++) {
		zassert_ok(parse(valid[i], strlen(valid[i])));
		for (size_t n = 0U; n < strlen(valid[i]); n++) {
			zassert_equal(parse(valid[i], n), -POLL_ANSWER, "%zu of %s", n, valid[i]);
		}
	}
}

ZTEST(jenkins_body, test_changed_bodies)
{
	uint32_t seed = 38U;
	uint32_t accepted = 0U;

	for (uint32_t i = 0U; i < CHANGED; i++) {
		char text[192];
		size_t len = strlen(valid[i % ARRAY_SIZE(valid)]);
		int rc;

		(void)memcpy(text, valid[i % ARRAY_SIZE(valid)], len);
		for (uint32_t k = 0U; k <= (i % 3U); k++) {
			seed = (seed * 1664525U) + 1013904223U;
			text[(seed >> 8) % len] = (char)(seed >> 24);
		}
		rc = parse(text, len);
		if (rc == 0) {
			accepted++;
			zassert_not_null(found);
		} else {
			zassert_true((rc == -POLL_ANSWER) || (rc == -POLL_NOT_A_JOB));
		}
	}
	TC_PRINT("%u of %u changed bodies are still correct\n", accepted, CHANGED);
	zassert_between_inclusive(accepted, 1U, CHANGED - 1U);
}

ZTEST_SUITE(jenkins_body, NULL, NULL, NULL, NULL, NULL);
