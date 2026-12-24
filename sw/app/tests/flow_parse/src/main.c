/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Parser, corpus and fuzz tests of the flow input (plan 30 T1, T2, T36; TC-352 for SW-012 and
 * TC-353 for SW-013). The corpus is sw/app/tests/flow_corpus; the wanted code of a case is in its
 * file name.
 */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "crc32.h"
#include "flow/flow_desc.h"
#include "flow/flow_export.h"
#include "flow/flow_parse.h"
#include "flow/flow_validate.h"
#include "flow_test.h"

#include "flow_corpus.h"

#define FUZZ_SEED 0x1EAF1007U
#define FUZZ_MUTANTS 10000U

static struct flow_doc doc;
static struct flow_doc again;
static struct flow_error err;
static char text[2U * FLOW_FILE_MAX];
static uint8_t input[2U * FLOW_FILE_MAX];

static int read_text(const char *s, size_t len)
{
	int rc = flow_parse(s, len, &doc, &err);

	return (rc == 0) ? flow_validate(&doc, &err) : rc;
}

static void expect(const char *s, enum flow_err want, int node, int offset)
{
	int rc = read_text(s, strlen(s));

	zassert_equal(err.code, want, "%s: got %s", s, flow_err_name(err.code));
	zassert_equal(rc, (want == FLOW_OK) ? 0 : -EINVAL);
	if (node >= 0) {
		zassert_equal(err.node, node, "%s: node %u", s, err.node);
	}
	if (offset >= 0) {
		zassert_equal(err.offset, offset, "%s: offset %u", s, err.offset);
	}
}

ZTEST(flow_parse, test_corpus_gives_the_named_code)
{
	for (size_t i = 0U; i < ARRAY_SIZE(corpus); i++) {
		const struct corpus_case *c = &corpus[i];
		int rc = c->stored ? flow_import_compact(c->data, c->len, &doc, &err)
				   : read_text((const char *)c->data, c->len);

		zassert_equal(err.code, c->want, "%s: got %s", c->name, flow_err_name(err.code));
		zassert_equal(rc, (c->want == FLOW_OK) ? 0 : -EINVAL, "%s", c->name);
	}
}

ZTEST(flow_parse, test_every_cut_of_a_flow_is_refused)
{
	for (size_t i = 0U; i < ARRAY_SIZE(corpus); i++) {
		const struct corpus_case *c = &corpus[i];

		if ((strcmp(c->name, "accept/jenkins_job.json") != 0) &&
		    (strcmp(c->name, "accept/jenkins_job.hex") != 0)) {
			continue;
		}
		/* the last byte of the text is the line end, which may be absent */
		for (size_t len = 0U; len < (c->len - 1U); len++) {
			/* a copy of the exact size lets the address sanitizer see a read over it */
			uint8_t *cut = malloc(len + 1U);

			zassert_not_null(cut);
			memcpy(cut, c->data, len);
			zassert_equal(c->stored ? flow_import_compact(cut, len, &doc, &err)
						: read_text((const char *)cut, len),
				      -EINVAL, "%s cut at %zu", c->name, len);
			free(cut);
		}
	}
}

#define HEAD "{\"schema\":\"lumnal.flow/1\",\"name\":\"t\",\"nodes\":["

ZTEST(flow_parse, test_error_place)
{
	expect(
	    HEAD
	    "{\"id\":\"a\",\"type\":\"src.push\"},{\"id\":\"b\",\"type\":\"nope\"}],\"wires\":[]}",
	    FLOW_ERR_UNKNOWN_NODE, 1, (int)strlen(HEAD) + 46);
	expect(
	    HEAD
	    "{\"id\":\"a\",\"type\":\"src.timer\",\"params\":{\"interval_ms\":999}}],\"wires\":[]}",
	    FLOW_ERR_PARAM_RANGE, 0, (int)strlen(HEAD) + 53);
	expect(HEAD "{\"id\":\"a\",\"type\":\"not\"}],\"wires\":[]}", FLOW_ERR_UNWIRED, 0,
	       (int)strlen(HEAD));
	expect("{", FLOW_ERR_SYNTAX, FLOW_NO_NODE, 1);
	expect("{\"a\":tru}", FLOW_ERR_SYNTAX, FLOW_NO_NODE, 5);
}

/* Annex section 12, precedence: an earlier group wins although its byte comes later. */
ZTEST(flow_parse, test_error_precedence)
{
	/* 1 before 2: a number error at the end wins over an unknown key at the start */
	expect("{\"zzz\":1,\"name\":01}", FLOW_ERR_NUMBER, FLOW_NO_NODE, -1);
	/* 2 before 3: an unknown top-level key after a wrong parameter */
	expect(HEAD
	       "{\"id\":\"a\",\"type\":\"src.timer\",\"params\":{\"interval_ms\":1}}],\"zzz\":1}",
	       FLOW_ERR_UNKNOWN_KEY, FLOW_NO_NODE, -1);
	/* 3: an unknown key wins over a wrong value before it */
	expect(HEAD "{\"id\":\"a\",\"type\":\"src.timer\",\"params\":{\"interval_ms\":1,\"q\":1}}],"
		    "\"wires\":[]}",
	       FLOW_ERR_UNKNOWN_KEY, 0, -1);
	/* 3 before 4: a wrong value of node 1 before the double id of node 1 */
	expect(HEAD "{\"id\":\"a\",\"type\":\"src.push\"},{\"id\":\"a\",\"type\":\"src.timer\","
		    "\"params\":{\"interval_ms\":1}}],\"wires\":[]}",
	       FLOW_ERR_PARAM_RANGE, 1, -1);
	/* 4 before 5: the double id before the wire to nowhere */
	expect(HEAD "{\"id\":\"a\",\"type\":\"src.push\"},{\"id\":\"a\",\"type\":\"src.push\"}],"
		    "\"wires\":[[\"x.y\",\"a.state\"]]}",
	       FLOW_ERR_DUP_ID, 1, -1);
}

ZTEST(flow_parse, test_syntax_forms)
{
	static const char *const wrong[] = {
	    "[1]",	     "{]",
	    "{,}",	     "{\"a\"}",
	    "{\"a\" 1}",     "{\"a\":}",
	    "{\"a\":1,}",    "{\"a\":1 2}",
	    "{\"a\":[1,]}",  "{\"a\":[,1]}",
	    "{\"a\":[}",     "{\"a\":1}}",
	    "{\"a\":[1}",    "{\"a\":nul}",
	    "{\"a\":\"",     "{1:2}",
	    "{\"a\"::1}",    "{\"a\":1}\"",
	    "{\"a\":fals}",  "\"a\"",
	    "{\"a\":1}x",    "\xEF\xBB\xBF{}",
	    "{\"a\":[1 1]}", "{\"a\":{\"b\"}}",
	    "{true:1}",
	};

	for (size_t i = 0U; i < ARRAY_SIZE(wrong); i++) {
		expect(wrong[i], FLOW_ERR_SYNTAX, FLOW_NO_NODE, -1);
	}
	expect("{}", FLOW_ERR_SCHEMA, FLOW_NO_NODE, -1);
	expect(" \t\r\n{ } \n", FLOW_ERR_SCHEMA, FLOW_NO_NODE, -1);
	/* a value of any form in an unknown key is walked over without an error of its own */
	expect("{\"q\":{\"a\":[1,{\"b\":true}],\"c\":false}}", FLOW_ERR_UNKNOWN_KEY, FLOW_NO_NODE,
	       1);
}

ZTEST(flow_parse, test_utf8_forms)
{
	static const struct {
		const char *bytes;
		enum flow_err want;
	} forms[] = {
	    /* legal UTF-8, not in the character set */
	    {"\xC2\x80", FLOW_ERR_CHARSET},
	    {"\xDF\xBF", FLOW_ERR_CHARSET},
	    {"\xE0\xA0\x80", FLOW_ERR_CHARSET},
	    {"\xED\x9F\xBF", FLOW_ERR_CHARSET},
	    {"\xEF\xBF\xBF", FLOW_ERR_CHARSET},
	    {"\xF0\x90\x80\x80", FLOW_ERR_CHARSET},
	    {"\xF4\x8F\xBF\xBF", FLOW_ERR_CHARSET},
	    {"\xF1\x80\x80\x80", FLOW_ERR_CHARSET},
	    {"\x01", FLOW_ERR_CHARSET},
	    {"\x7F", FLOW_ERR_CHARSET},
	    /* not UTF-8 */
	    {"\x80", FLOW_ERR_UTF8},
	    {"\xC1\xBF", FLOW_ERR_UTF8},
	    {"\xE0\x9F\xBF", FLOW_ERR_UTF8},
	    {"\xED\xA0\x80", FLOW_ERR_UTF8},
	    {"\xF0\x8F\xBF\xBF", FLOW_ERR_UTF8},
	    {"\xF4\x90\x80\x80", FLOW_ERR_UTF8},
	    {"\xF5\x80\x80\x80", FLOW_ERR_UTF8},
	    {"\xE1\x80", FLOW_ERR_UTF8},
	    {"\xF1\x80\x80", FLOW_ERR_UTF8},
	    {"\xE1\x80\xC0", FLOW_ERR_UTF8},
	    {"\xC2", FLOW_ERR_UTF8},
	};
	char flow[128];

	for (size_t i = 0U; i < ARRAY_SIZE(forms); i++) {
		(void)snprintf(flow, sizeof(flow), "{\"name\":\"%s\"}", forms[i].bytes);
		expect(flow, forms[i].want, FLOW_NO_NODE, -1);
	}
	/* a sequence that the end of the text cuts off */
	zassert_equal(read_text("{\"a\":\"\xE1\x80", 8U), -EINVAL);
	zassert_equal(err.code, FLOW_ERR_UTF8);
	/* a NUL inside a string is one byte of the string */
	zassert_equal(read_text("{\"name\":\"a\0b\"}", 14U), -EINVAL);
	zassert_equal(err.code, FLOW_ERR_CHARSET);
}

ZTEST(flow_parse, test_wrong_json_types)
{
	static const char *const tops[] = {
	    "\"schema\":1", "\"name\":[]",   "\"states\":1", "\"states\":[1]",	"\"states\":[[1]]",
	    "\"nodes\":{}", "\"nodes\":[1]", "\"wires\":1",  "\"version\":true"};
	static const char *const nodes[] = {
	    "{\"id\":1}",
	    "{\"type\":1}",
	    "{\"params\":[]}",
	    "{\"id\":\"a\",\"type\":\"src.timer\",\"params\":{\"interval_ms\":true}}",
	    "{\"id\":\"a\",\"type\":\"src.timer\",\"params\":{\"interval_ms\":1000,\"once\":1}}",
	    "{\"id\":\"a\",\"type\":\"src.timer\",\"params\":{\"once\":\"true\"}}",
	    "{\"id\":\"a\",\"type\":\"edge\",\"params\":{\"on\":1}}",
	    "{\"id\":\"a\",\"type\":\"cmp\",\"params\":{\"op\":\"eq\",\"value\":[]}}",
	    "{\"id\":\"a\",\"type\":\"src.poll\",\"params\":{\"url\":1}}",
	    "{\"id\":\"a\",\"type\":\"fx.gradient\",\"params\":{\"stops\":1}}",
	    "{\"id\":\"a\",\"type\":\"fx.gradient\",\"params\":{\"stops\":[1]}}",
	    "{\"id\":\"a\",\"type\":\"map_state\",\"params\":{\"rows\":1}}",
	    "{\"id\":\"a\",\"type\":\"map_state\",\"params\":{\"rows\":[1]}}",
	    "{\"id\":\"a\",\"type\":\"map_state\",\"params\":{\"rows\":[[]]}}",
	    "{\"id\":\"a\",\"type\":\"map_state\",\"params\":{\"rows\":[[1]]}}",
	    "{\"id\":\"a\",\"type\":\"map_state\",\"params\":{\"rows\":[[1,1]]}}",
	    "{\"id\":\"a\",\"type\":\"map_state\",\"params\":{\"rows\":[[[1],\"failure\"]]}}",
	    "{\"id\":\"a\",\"type\":\"map_colour\",\"params\":{\"rows\":[[1,\"red\"]]}}",
	    "{\"id\":\"a\",\"type\":\"map_colour\",\"params\":{\"rows\":[[\"failure\",{}]]}}",
	};
	char flow[256];

	for (size_t i = 0U; i < ARRAY_SIZE(tops); i++) {
		(void)snprintf(flow, sizeof(flow), "{%s}", tops[i]);
		expect(flow, FLOW_ERR_TYPE, -1, -1);
	}
	for (size_t i = 0U; i < ARRAY_SIZE(nodes); i++) {
		(void)snprintf(flow, sizeof(flow), HEAD "%s],\"wires\":[]}", nodes[i]);
		expect(flow, FLOW_ERR_TYPE, -1, -1);
	}
}

ZTEST(flow_parse, test_number_forms)
{
	static const char *const wrong[] = {
	    "1E3", "1e3", "1+1", "1-1", "1.", "00", "--1", "-01", "99999999999999999999"};
	char flow[64];

	for (size_t i = 0U; i < ARRAY_SIZE(wrong); i++) {
		(void)snprintf(flow, sizeof(flow), "{\"a\":%s}", wrong[i]);
		expect(flow, FLOW_ERR_NUMBER, FLOW_NO_NODE, -1);
	}
	expect("{\"a\":-", FLOW_ERR_NUMBER, FLOW_NO_NODE, -1);
	expect("{\"a\":0", FLOW_ERR_SYNTAX, FLOW_NO_NODE, -1);
	expect("{\"a\":-2147483648,\"b\":2147483647}", FLOW_ERR_UNKNOWN_KEY, FLOW_NO_NODE, 1);
}

ZTEST(flow_parse, test_colour_forms)
{
	static const char *const wrong[] = {"#00000g", "#00000G",  "#0000:0", "#/00000", "#00`000",
					    "#00000",  "#0000000", "0000000", "Red",	 ""};
	char flow[256];

	for (size_t i = 0U; i < ARRAY_SIZE(wrong); i++) {
		(void)snprintf(flow, sizeof(flow),
			       HEAD "{\"id\":\"a\",\"type\":\"fx.gradient\",\"params\":{"
				    "\"stops\":[\"%s\",\"red\"]}}],\"wires\":[]}",
			       wrong[i]);
		expect(flow, FLOW_ERR_PARAM_RANGE, 0, -1);
	}
}

ZTEST(flow_parse, test_wire_forms)
{
	static const struct {
		const char *wire;
		enum flow_err want;
	} t[] = {{"1", FLOW_ERR_SYNTAX},
		 {"[]", FLOW_ERR_SYNTAX},
		 {"[1,\"b.in\"]", FLOW_ERR_SYNTAX},
		 {"[\"a.level\"]", FLOW_ERR_SYNTAX},
		 {"[\"a.level\",{}]", FLOW_ERR_SYNTAX},
		 {"[\"a\",\"b.in\"]", FLOW_ERR_SYNTAX},
		 {"[\"a.level\",\"\"]", FLOW_ERR_SYNTAX},
		 {"[\"a.level\",\"c.in\"]", FLOW_ERR_UNKNOWN_ID},
		 {"[\"a.\",\"b.in\"]", FLOW_ERR_UNKNOWN_PORT},
		 {"[\"a.level.x\",\"b.in\"]", FLOW_ERR_UNKNOWN_PORT},
		 {"[\"a.level\",\"b.out\"]", FLOW_ERR_WIRE_DIR},
		 {"[\"a.level\",\"b.in\"]", FLOW_OK}};
	char flow[256];

	for (size_t i = 0U; i < ARRAY_SIZE(t); i++) {
		(void)snprintf(flow, sizeof(flow),
			       HEAD "{\"id\":\"a\",\"type\":\"src.push\"},{\"id\":\"b\",\"type\":"
				    "\"not\"}],\"wires\":[%s]}",
			       t[i].wire);
		expect(flow, t[i].want, -1, -1);
	}
}

/* The parameter bytes end at every place of a record: only the last length fits. */
ZTEST(flow_parse, test_pool_ends_inside_a_record)
{
	unsigned int fits = 0U;

	for (int last = 0; last <= 32; last++) {
		size_t at = (size_t)snprintf(text, sizeof(text),
					     HEAD "{\"id\":\"s\",\"type\":\"src.push\"}");

		for (int n = 0; n < 4; n++) {
			int rows = (n < 3) ? 16 : 10;

			at +=
			    (size_t)snprintf(&text[at], sizeof(text) - at,
					     ",{\"id\":\"m%d\",\"type\":\"map_state\",\"params\":{"
					     "\"rows\":[",
					     n);
			for (int i = 0; i < rows; i++) {
				int len = ((n == 3) && (i == 9)) ? last : 32;

				at += (size_t)snprintf(
				    &text[at], sizeof(text) - at, "%s[\"%.*s\",\"success\"]",
				    (i > 0) ? "," : "", len, "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx");
			}
			at += (size_t)snprintf(&text[at], sizeof(text) - at, "]}}");
		}
		(void)snprintf(&text[at], sizeof(text) - at,
			       ",{\"id\":\"c\",\"type\":\"cmp\",\"params\":{\"op\":\"eq\","
			       "\"value\":\"0123456789\"}}],\"wires\":[]}");
		if (flow_parse(text, strlen(text), &doc, &err) == 0) {
			fits++;
			zassert_true(doc.pool_len <= CONFIG_LUMNAL_FLOW_POOL_MAX);
		} else {
			zassert_equal(err.code, FLOW_ERR_LIMIT_POOL, "%d", last);
		}
	}
	zassert_true((fits > 0U) && (fits < 33U), "%u", fits);
}

ZTEST(flow_parse, test_size_limit)
{
	const struct corpus_case *c = NULL;

	for (size_t i = 0U; i < ARRAY_SIZE(corpus); i++) {
		if (strcmp(corpus[i].name, "accept/jenkins_job.json") == 0) {
			c = &corpus[i];
		}
	}
	zassert_not_null(c);
	memset(text, ' ', sizeof(text));
	memcpy(text, c->data, c->len);
	zassert_equal(read_text(text, FLOW_FILE_MAX), 0);
	zassert_equal(read_text(text, FLOW_FILE_MAX + 1U), -EINVAL);
	zassert_equal(err.code, FLOW_ERR_SIZE);
}

/* After a mutation the input is refused with a code, or it is a flow with a stable export. */
static void check_input(size_t len, bool stored)
{
	static char once[2U * FLOW_FILE_MAX];
	size_t n;
	size_t m;
	int rc = stored ? flow_import_compact(input, len, &doc, &err)
			: read_text((const char *)input, len);

	if (rc != 0) {
		zassert_equal(rc, -EINVAL);
		zassert_true((err.code > FLOW_OK) && (err.code < FLOW_ERR_COUNT));
		return;
	}
	zassert_equal(flow_export_text(&doc, once, sizeof(once), &n), 0);
	if (n > FLOW_FILE_MAX) {
		return; /* a stored form can hold a flow whose text is over the import limit */
	}
	zassert_equal(flow_parse(once, n, &again, &err), 0, "%s", flow_err_name(err.code));
	zassert_equal(flow_validate(&again, &err), 0, "%s", flow_err_name(err.code));
	zassert_equal(flow_export_text(&again, text, sizeof(text), &m), 0);
	zassert_equal(n, m);
	zassert_mem_equal(once, text, n);
}

ZTEST(flow_parse, test_fuzz)
{
	static const char *const words[] = {
	    "\"",     "{",	  "}", "[",	"]",   ",",	     ":",  "-0",	"true",
	    "\"id\"", "\"none\"", "0", "\"a\"", "1e9", "\"params\"", "\\", "2147483648"};
	const char *count = getenv("FLOW_FUZZ_MUTANTS");
	const char *seed_text = getenv("FLOW_FUZZ_SEED");
	uint32_t mutants = (count != NULL) ? (uint32_t)strtoul(count, NULL, 0) : FUZZ_MUTANTS;
	uint32_t seed = (seed_text != NULL) ? (uint32_t)strtoul(seed_text, NULL, 0) : FUZZ_SEED;
	uint32_t accepted = 0U;

	TC_PRINT("seed 0x%08x, %u mutants\n", seed, mutants);
	for (uint32_t i = 0U; i < mutants; i++) {
		const struct corpus_case *c = &corpus[test_rand(&seed) % ARRAY_SIZE(corpus)];
		uint32_t edits = 1U + (test_rand(&seed) % 4U);
		size_t len = c->len;

		if ((len == 0U) || (len > FLOW_FILE_MAX)) {
			continue;
		}
		memcpy(input, c->data, len);
		for (uint32_t e = 0U; e < edits; e++) {
			size_t at = test_rand(&seed) % len;
			const char *w = words[test_rand(&seed) % ARRAY_SIZE(words)];

			switch (test_rand(&seed) % 4U) {
			case 0:
				input[at] = (uint8_t)test_rand(&seed);
				break;
			case 1:
				input[at] ^= (uint8_t)(1U << (test_rand(&seed) % 8U));
				break;
			case 2: /* a word in place of the bytes */
				if ((at + strlen(w)) <= len) {
					memcpy(&input[at], w, strlen(w));
				}
				break;
			default: /* a part moved over another part */
				memmove(&input[at], &input[test_rand(&seed) % len],
					MIN((size_t)(test_rand(&seed) % 64U),
					    len - MAX(at, (size_t)(len - 1U))));
				break;
			}
		}
		if (c->stored && ((test_rand(&seed) % 8U) != 0U) && (len > FLOW_COMPACT_HEAD)) {
			/* a right header, so that the mutation reaches the body */
			uint32_t crc = crc32_of(&input[FLOW_COMPACT_HEAD], len - FLOW_COMPACT_HEAD);

			memcpy(input, "LFL1\1\0\0\0", 8U);
			flow_put_le32(&input[8], (int32_t)len);
			flow_put_le16(&input[12], (uint16_t)crc);
			flow_put_le16(&input[14], (uint16_t)(crc >> 16));
		}
		check_input(len, c->stored);
		accepted += (err.code == FLOW_OK) ? 1U : 0U;
	}
	TC_PRINT("%u mutants are still flows\n", accepted);
	zassert_true((mutants < 1000U) || (accepted > 0U), "the mutation is too strong");
}

ZTEST_SUITE(flow_parse, NULL, NULL, NULL, NULL, NULL);
