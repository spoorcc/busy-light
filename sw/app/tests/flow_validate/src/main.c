/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Rules, limits and export of a flow (plan 30 T1, T11, T29, T30, T37; TC-352 for SW-012, TC-356
 * for SYS-059, TC-364 for the stored form of SW-017). The ranges are written here again from the
 * parameter table of annex section 8, not read from flow_desc.c.
 */
#include <errno.h>
#include <stdio.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "crc32.h"
#include "flow/flow_desc.h"
#include "flow/flow_export.h"
#include "flow/flow_parse.h"
#include "flow/flow_validate.h"
#include "flow_test.h"

#include "flow_corpus.h"

#define HEAD "{\"schema\":\"lumnal.flow/1\",\"name\":\"t\",\"nodes\":["

static struct flow_doc doc;
static struct flow_doc again;
static struct flow_error err;
static char text[2U * FLOW_FILE_MAX];
static char text2[2U * FLOW_FILE_MAX];
static uint8_t stored[FLOW_COMPACT_MAX];
static uint8_t stored2[FLOW_COMPACT_MAX];

static enum flow_err check(const char *flow)
{
	if (flow_parse(flow, strlen(flow), &doc, &err) == 0) {
		(void)flow_validate(&doc, &err);
	}
	return err.code;
}

/* What gives the input of the node under test. */
enum feed { NONE, LEVEL, STATE, COLOUR, BEAT };

static enum flow_err check_param(const char *type, const char *params, enum feed feed,
				 const char *port)
{
	static const char *const from[] = {"", "p.level", "p.state", "m.out", "p.heartbeat"};
	char wires[96] = "";

	if (feed != NONE) {
		(void)snprintf(wires, sizeof(wires), "%s[\"%s\",\"x.%s\"]",
			       (feed == COLOUR) ? "[\"p.state\",\"m.in\"]," : "", from[feed], port);
	}
	(void)snprintf(text, sizeof(text),
		       HEAD "{\"id\":\"p\",\"type\":\"src.push\"},%s"
			    "{\"id\":\"x\",\"type\":\"%s\",\"params\":{%s}}],\"wires\":[%s]}",
		       (feed == COLOUR) ? "{\"id\":\"m\",\"type\":\"map_colour\",\"params\":{"
					  "\"rows\":[[\"failure\",\"red\"]]}},"
					: "",
		       type, params, wires);
	return check(text);
}

ZTEST(flow_validate, test_every_range_at_both_ends)
{
#define ZP "\"zone\":\"ring\",\"priority\":1,"
	static const struct {
		const char *type;
		const char *others;
		const char *name;
		int64_t lo;
		int64_t hi;
		enum feed feed;
		const char *port;
	} t[] = {
	    {"src.poll", "\"url\":\"http://a\",", "interval_ms", 10000, 3600000, NONE, ""},
	    {"src.jenkins", "\"url\":\"http://a\",", "interval_ms", 10000, 3600000, NONE, ""},
	    {"src.timer", "", "interval_ms", 1000, 3600000, NONE, ""},
	    {"scale", "\"in_max\":0,", "in_min", -1073741824, 1073741824, LEVEL, "in"},
	    {"scale", "\"in_min\":0,", "in_max", -1073741824, 1073741824, LEVEL, "in"},
	    {"scale", "\"in_min\":0,\"in_max\":1,", "out_min", -1073741824, 1073741824, LEVEL,
	     "in"},
	    {"scale", "\"in_min\":0,\"in_max\":1,", "out_max", -1073741824, 1073741824, LEVEL,
	     "in"},
	    {"delay", "", "delay_ms", 1, 3600000, LEVEL, "in"},
	    {"debounce", "", "stable_ms", 1, 3600000, LEVEL, "in"},
	    {"stale", "", "after_ms", 1, 3600000, LEVEL, "in"},
	    {"fx.solid", "\"zone\":\"arc_a\",", "priority", 0, 7, COLOUR, "colour"},
	    {"fx.solid", ZP, "expiry_ms", 1, 2147483647, COLOUR, "colour"},
	    {"fx.fade", ZP, "duration_ms", 1, 3600000, COLOUR, "colour"},
	    {"fx.blink", ZP "\"off_ms\":400,", "on_ms", 1, 3600000, COLOUR, "colour"},
	    {"fx.blink", ZP "\"on_ms\":400,", "off_ms", 1, 3600000, COLOUR, "colour"},
	    {"fx.blink", ZP "\"on_ms\":400,\"off_ms\":1,", "count", 0, 1000, COLOUR, "colour"},
	    {"fx.blink", ZP "\"on_ms\":1,", "off_ms", 359, 3600000, COLOUR, "colour"},
	    {"fx.pulse", ZP, "period_ms", 360, 3600000, COLOUR, "colour"},
	    {"fx.pulse", ZP "\"period_ms\":360,", "min_percent", 0, 100, COLOUR, "colour"},
	    {"fx.gradient", ZP "\"stops\":[\"red\",\"blue\"],", "turn_ms", 100, 3600000, NONE, ""},
	    {"fx.rotate", ZP, "turn_ms", 100, 3600000, COLOUR, "colour"},
	    {"fx.rotate", ZP "\"turn_ms\":100,", "tail", 1, 8, COLOUR, "colour"},
	    {"fx.level", "\"colour\":\"red\",", "priority", 0, 7, LEVEL, "level"},
	    {"fx.off", "\"zone\":\"centre\",", "priority", 0, 7, BEAT, "trigger"},
	    {"in_range", "\"max\":5,", "min", INT32_MIN, 5, LEVEL, "in"},
	    {"in_range", "\"min\":5,", "max", 5, INT32_MAX, LEVEL, "in"},
	    {"hyst", "\"low\":5,", "high", 5, INT32_MAX, LEVEL, "in"},
	    {"hyst", "\"high\":5,", "low", INT32_MIN, 5, LEVEL, "in"},
	};
	char params[192];

	for (size_t i = 0U; i < ARRAY_SIZE(t); i++) {
		const int64_t v[4] = {t[i].lo - 1, t[i].lo, t[i].hi, t[i].hi + 1};

		for (int k = 0; k < 4; k++) {
			bool ok = (k == 1) || (k == 2);
			enum flow_err want = ok ? FLOW_OK
					     : ((v[k] < INT32_MIN) || (v[k] > INT32_MAX))
						 ? FLOW_ERR_NUMBER
						 : FLOW_ERR_PARAM_RANGE;

			(void)snprintf(params, sizeof(params), "%s\"%s\":%lld", t[i].others,
				       t[i].name, (long long)v[k]);
			zassert_equal(check_param(t[i].type, params, t[i].feed, t[i].port), want,
				      "%s %s: %s", t[i].type, params, flow_err_name(err.code));
		}
	}
	/* a fixed gradient has the value 0, outside the range of a turning one */
	zassert_equal(
	    check_param("fx.gradient", ZP "\"stops\":[\"red\",\"blue\"],\"turn_ms\":0", NONE, ""),
	    FLOW_OK);
}

ZTEST(flow_validate, test_required_parameters)
{
	/* each node with all its required parameters; the test leaves out one after the other */
	static const struct {
		const char *type;
		enum feed feed;
		const char *port;
		const char *param[5];
	} t[] = {
	    {"src.poll", NONE, "", {"\"url\":\"http://a\"", "\"interval_ms\":10000"}},
	    {"src.jenkins", NONE, "", {"\"url\":\"http://a\"", "\"interval_ms\":10000"}},
	    {"in_range", LEVEL, "in", {"\"min\":0", "\"max\":1"}},
	    {"map_state", LEVEL, "in", {"\"rows\":[[1,\"failure\"]]"}},
	    {"map_colour", STATE, "in", {"\"rows\":[[\"failure\",\"red\"]]"}},
	    {"scale", LEVEL, "in", {"\"in_min\":0", "\"in_max\":1"}},
	    {"hyst", LEVEL, "in", {"\"high\":1", "\"low\":0"}},
	    {"delay", STATE, "in", {"\"delay_ms\":1"}},
	    {"debounce", BEAT, "in", {"\"stable_ms\":1"}},
	    {"stale", BEAT, "in", {"\"after_ms\":1"}},
	    {"fx.solid", COLOUR, "colour", {"\"zone\":\"ring\"", "\"priority\":1"}},
	    {"fx.fade",
	     COLOUR,
	     "colour",
	     {"\"zone\":\"ring\"", "\"priority\":1", "\"duration_ms\":1"}},
	    {"fx.blink",
	     COLOUR,
	     "colour",
	     {"\"zone\":\"ring\"", "\"priority\":1", "\"on_ms\":200", "\"off_ms\":200"}},
	    {"fx.pulse",
	     COLOUR,
	     "colour",
	     {"\"zone\":\"ring\"", "\"priority\":1", "\"period_ms\":1000"}},
	    {"fx.gradient",
	     NONE,
	     "",
	     {"\"zone\":\"ring\"", "\"priority\":1", "\"stops\":[\"red\",\"blue\"]"}},
	    {"fx.rotate",
	     COLOUR,
	     "colour",
	     {"\"zone\":\"ring\"", "\"priority\":1", "\"turn_ms\":1000"}},
	    {"fx.level", LEVEL, "level", {"\"priority\":1", "\"colour\":\"red\""}},
	    {"fx.off", BEAT, "trigger", {"\"zone\":\"ring\"", "\"priority\":1"}},
	};

	for (size_t i = 0U; i < ARRAY_SIZE(t); i++) {
		for (size_t skip = 0U; skip <= ARRAY_SIZE(t[i].param); skip++) {
			bool left_out =
			    (skip < ARRAY_SIZE(t[i].param)) && (t[i].param[skip] != NULL);
			char params[192] = "";

			for (size_t k = 0U; k < ARRAY_SIZE(t[i].param); k++) {
				if ((k != skip) && (t[i].param[k] != NULL)) {
					strcat(params, (params[0] == '\0') ? "" : ",");
					strcat(params, t[i].param[k]);
				}
			}
			zassert_equal(check_param(t[i].type, params, t[i].feed, t[i].port),
				      left_out ? FLOW_ERR_PARAM_MISSING : FLOW_OK, "%s {%s}: %s",
				      t[i].type, params, flow_err_name(err.code));
		}
	}
}

/* Every output into every input: the rule of annex section 3, written as a table. */
ZTEST(flow_validate, test_types_of_wires)
{
	/* event, bool, number, colour, state, text */
	static const char *const out[6] = {"p.heartbeat", "s.ok",    "p.level",
					   "m.out",	  "p.state", "s.text"};
	static const struct {
		const char *node;
		const char *port;
		const char *ok; /* one character for each output */
	} t[] = {
	    {"\"not\"", "in", "011000"},
	    {"\"edge\"", "in", "011000"},
	    {"\"in_range\",\"params\":{\"min\":0,\"max\":1}", "in", "011000"},
	    {"\"stale\",\"params\":{\"after_ms\":1}", "in", "111110"},
	    {"\"delay\",\"params\":{\"delay_ms\":1}", "in", "111110"},
	    {"\"debounce\",\"params\":{\"stable_ms\":1}", "in", "111110"},
	    {"\"map_colour\",\"params\":{\"rows\":[[\"failure\",\"red\"]]}", "in", "000010"},
	    {"\"map_state\",\"params\":{\"rows\":[[1,\"failure\"]]}", "in", "001000"},
	    {"\"map_state\",\"params\":{\"rows\":[[true,\"failure\"]]}", "in", "010000"},
	    {"\"map_state\",\"params\":{\"rows\":[[\"failure\",\"success\"]]}", "in", "000011"},
	    {"\"cmp\",\"params\":{\"op\":\"lt\",\"value\":1}", "a", "001000"},
	    {"\"cmp\",\"params\":{\"op\":\"eq\",\"value\":true}", "a", "010000"},
	    {"\"cmp\",\"params\":{\"op\":\"ne\",\"value\":\"failure\"}", "a", "000011"},
	    {"\"fx.solid\",\"params\":{\"zone\":\"ring\",\"priority\":1}", "colour", "000100"},
	    {"\"fx.off\",\"params\":{\"zone\":\"ring\",\"priority\":1}", "trigger", "100000"},
	    {"\"fx.level\",\"params\":{\"priority\":1,\"colour\":\"red\"}", "level", "011000"},
	};

	for (size_t i = 0U; i < ARRAY_SIZE(t); i++) {
		for (size_t k = 0U; k < ARRAY_SIZE(out); k++) {
			(void)snprintf(text, sizeof(text),
				       HEAD
				       "{\"id\":\"p\",\"type\":\"src.push\"},"
				       "{\"id\":\"s\",\"type\":\"src.poll\",\"params\":{\"url\":"
				       "\"http://a\",\"interval_ms\":10000}},"
				       "{\"id\":\"m\",\"type\":\"map_colour\",\"params\":{\"rows\":"
				       "[[\"failure\",\"red\"]]}},{\"id\":\"x\",\"type\":%s}],"
				       "\"wires\":[[\"p.state\",\"m.in\"],[\"%s\",\"x.%s\"]]}",
				       t[i].node, out[k], t[i].port);
			zassert_equal(check(text), (t[i].ok[k] == '1') ? FLOW_OK : FLOW_ERR_TYPE,
				      "%s to %s: %s", out[k], t[i].node, flow_err_name(err.code));
		}
	}
}

ZTEST(flow_validate, test_pairs_of_one_type)
{
	/* the type that a polymorphic output passes on is the type of its input */
	zassert_equal(check(HEAD "{\"id\":\"p\",\"type\":\"src.push\"},{\"id\":\"l\",\"type\":"
				 "\"latest\"},{\"id\":\"d\",\"type\":\"delay\",\"params\":{"
				 "\"delay_ms\":1}},{\"id\":\"n\",\"type\":\"not\"}],\"wires\":["
				 "[\"p.state\",\"d.in\"],[\"d.out\",\"l.a\"],[\"p.state\",\"l.b\"],"
				 "[\"l.out\",\"n.in\"]]}"),
		      FLOW_ERR_TYPE);
	/* two wired operands: number with bool, state with state, never number with state */
	zassert_equal(check(HEAD
			    "{\"id\":\"p\",\"type\":\"src.push\"},{\"id\":\"n\",\"type\":"
			    "\"not\"},{\"id\":\"c\",\"type\":\"cmp\",\"params\":{\"op\":"
			    "\"ge\"}}],\"wires\":[[\"p.level\",\"n.in\"],[\"p.level\",\"c.a\"],"
			    "[\"n.out\",\"c.b\"]]}"),
		      FLOW_OK);
	zassert_equal(check(HEAD "{\"id\":\"p\",\"type\":\"src.push\"},{\"id\":\"c\",\"type\":"
				 "\"cmp\",\"params\":{\"op\":\"eq\"}}],\"wires\":["
				 "[\"p.level\",\"c.a\"],[\"p.state\",\"c.b\"]]}"),
		      FLOW_ERR_TYPE);
}

/* n_in and in_wire after the rewrite equal a recomputation from the wires (T37). */
static void check_links(const struct flow_doc *d)
{
	for (uint16_t n = 0U; n < d->n_nodes; n++) {
		zassert_equal(d->nodes[n].n_in, flow_desc(d->nodes[n].type)->n_in);
		for (uint8_t p = 0U; p < FLOW_IN_MAX; p++) {
			uint8_t want = FLOW_UNWIRED;

			for (uint16_t w = 0U; w < d->n_wires; w++) {
				if ((d->wires[w].to_node == n) && (d->wires[w].to_port == p)) {
					want = (uint8_t)w;
				}
			}
			zassert_equal(d->nodes[n].in_wire[p], want);
		}
	}
	for (uint16_t w = 0U; w < d->n_wires; w++) {
		zassert_true(d->wires[w].from_node < d->wires[w].to_node, "topological order");
	}
}

ZTEST(flow_validate, test_text_and_stored_form_round_trip)
{
	size_t n;
	size_t n2;
	size_t m;
	size_t m2;

	for (size_t i = 0U; i < ARRAY_SIZE(corpus); i++) {
		const struct corpus_case *c = &corpus[i];

		if ((c->want != FLOW_OK) || c->stored) {
			continue;
		}
		zassert_equal(flow_parse((const char *)c->data, c->len, &doc, &err), 0);
		zassert_equal(flow_validate(&doc, &err), 0);
		check_links(&doc);
		zassert_equal(flow_export_text(&doc, text, sizeof(text), &n), 0);
		zassert_equal(flow_export_compact(&doc, stored, sizeof(stored), &m), 0);
		zassert_equal(flow_import_compact(stored, m, &again, &err), 0, "%s: %s", c->name,
			      flow_err_name(err.code));
		check_links(&again);
		zassert_equal(flow_export_text(&again, text2, sizeof(text2), &n2), 0);
		zassert_equal(flow_export_compact(&again, stored2, sizeof(stored2), &m2), 0);
		zassert_equal(n, n2);
		zassert_mem_equal(text, text2, n);
		zassert_equal(m, m2);
		zassert_mem_equal(stored, stored2, m);
		/* exactly enough room, and one byte less */
		zassert_equal(flow_export_text(&doc, text2, n, &n2), 0);
		zassert_equal(flow_export_text(&doc, text2, n - 1U, &n2), -ENOSPC);
		zassert_equal(flow_export_compact(&doc, stored2, m, &m2), 0);
		zassert_equal(flow_export_compact(&doc, stored2, m - 1U, &m2), -ENOSPC);
	}
}

ZTEST(flow_validate, test_colour_spelling)
{
	static const char *const pairs[][2] = {
	    {"#00ff00", "\"green\""}, {"green", "\"green\""}, {"#000000", "\"off\""},
	    {"off", "\"off\""},	      {"none", "\"none\""},   {"#010a0f", "\"#010a0f\""},
	};
	char params[64];
	size_t n;

	for (size_t i = 0U; i < ARRAY_SIZE(pairs); i++) {
		(void)snprintf(params, sizeof(params), "\"rows\":[[\"failure\",\"%s\"]]",
			       pairs[i][0]);
		zassert_equal(check_param("map_colour", params, STATE, "in"), FLOW_OK);
		zassert_equal(flow_export_text(&doc, text, sizeof(text) - 1U, &n), 0);
		text[n] = '\0';
		zassert_not_null(strstr(text, pairs[i][1]), "%s", text);
	}
}

ZTEST(flow_validate, test_crc_check_value)
{
	zassert_equal(crc32_of((const uint8_t *)"123456789", 9U), 0xCBF43926U);
}

/* A stored form with a right header around a changed body. */
static enum flow_err import_changed(size_t len, size_t at, uint8_t value)
{
	uint32_t crc;

	memcpy(stored2, stored, len);
	stored2[at] = value;
	crc = crc32_of(&stored2[FLOW_COMPACT_HEAD], len - FLOW_COMPACT_HEAD);
	flow_put_le16(&stored2[12], (uint16_t)crc);
	flow_put_le16(&stored2[14], (uint16_t)(crc >> 16));
	(void)flow_import_compact(stored2, len, &again, &err);
	return err.code;
}

ZTEST(flow_validate, test_stored_form_is_not_trusted)
{
	/* push, map_colour, fx.solid: nodes at 24, 50, 76; wires at 102; texts at 110 */
	const size_t node = 24U;
	const size_t wires = node + (3U * FLOW_COMPACT_NODE);
	const size_t pool = wires + 8U + 245U + 2U;
	size_t len;

	zassert_equal(check(HEAD
			    "{\"id\":\"p\",\"type\":\"src.push\"},{\"id\":\"m\",\"type\":"
			    "\"map_colour\",\"params\":{\"rows\":[[\"failure\",\"red\"]]}},"
			    "{\"id\":\"x\",\"type\":\"fx.solid\",\"params\":{\"zone\":\"ring\","
			    "\"priority\":1}}],\"wires\":[[\"p.state\",\"m.in\"],"
			    "[\"m.out\",\"x.colour\"]]}"),
		      FLOW_OK);
	zassert_equal(flow_export_compact(&doc, stored, sizeof(stored), &len), 0);
	zassert_equal(import_changed(len, node, stored[node]), FLOW_OK);

	zassert_equal(import_changed(len, 18U, 129U), FLOW_ERR_COMPACT, "wire count");
	zassert_equal(import_changed(len, 20U, 9U), FLOW_ERR_COMPACT, "state count");
	zassert_equal(import_changed(len, 21U, 1U), FLOW_ERR_COMPACT, "reserved");
	zassert_equal(import_changed(len, 22U, 1U), FLOW_ERR_COMPACT, "reserved");
	zassert_equal(import_changed(len, 16U, 2U), FLOW_ERR_COMPACT, "fewer nodes than bytes");
	zassert_equal(import_changed(len, node, 0U), FLOW_ERR_COMPACT, "node type 0");
	zassert_equal(import_changed(len, node + 3U, 'x'), FLOW_ERR_COMPACT, "id after the NUL");
	zassert_equal(import_changed(len, node + 1U, 'P'), FLOW_ERR_CHARSET, "id");
	zassert_equal(import_changed(len, node + 18U, 1U), FLOW_ERR_COMPACT, "n_in");
	zassert_equal(import_changed(len, node + 22U, 1U), FLOW_ERR_COMPACT, "params_off");
	zassert_equal(import_changed(len, node + 24U, 1U), FLOW_ERR_COMPACT, "params_len");
	zassert_equal(import_changed(len, wires + 1U, 9U), FLOW_ERR_UNKNOWN_PORT, "wire port");
	zassert_equal(import_changed(len, wires + 2U, 3U), FLOW_ERR_COMPACT, "wire to node 3");
	zassert_equal(import_changed(len, wires + 8U + 32U, 'x'), FLOW_ERR_COMPACT, "name end");
	zassert_equal(import_changed(len, wires + 8U, 0U), FLOW_ERR_SCHEMA, "empty name");
	zassert_equal(import_changed(len, wires + 8U, ','), FLOW_ERR_CHARSET, "name");
	zassert_equal(import_changed(len, pool, 0U), FLOW_ERR_COMPACT, "parameter id 0");
	zassert_equal(import_changed(len, pool, 2U), FLOW_ERR_COMPACT, "parameter id 2");
	zassert_equal(import_changed(len, pool + 1U, 5U), FLOW_ERR_COMPACT, "record too short");
	zassert_equal(import_changed(len, pool + 1U, 200U), FLOW_ERR_COMPACT, "record too long");
	zassert_equal(import_changed(len, pool + 3U, 0U), FLOW_ERR_PARAM_RANGE, "no rows");
	zassert_equal(import_changed(len, pool + 3U, 2U), FLOW_ERR_COMPACT, "more rows");
	zassert_equal(import_changed(len, pool + 3U, 17U), FLOW_ERR_LIMIT_ROWS);
	zassert_equal(import_changed(len, pool + 4U, 6U), FLOW_ERR_COMPACT, "state 6");
	zassert_equal(import_changed(len, pool + 5U, 2U), FLOW_ERR_COMPACT, "colour kind 2");
	zassert_equal(import_changed(len, pool + 5U, 0U), FLOW_ERR_COMPACT, "none with a value");
	zassert_equal(import_changed(len, pool + 9U, 2U), FLOW_ERR_PARAM_MISSING, "no zone");
	zassert_equal(import_changed(len, pool + 13U, 1U), FLOW_ERR_COMPACT, "record order");
	zassert_equal(import_changed(len, pool + 12U, 4U), FLOW_ERR_COMPACT, "zone 4");
	zassert_equal(import_changed(len, pool + 16U, 8U), FLOW_ERR_PARAM_RANGE, "priority 8");
}

/* One parameter value of a wrong form, straight into the check. */
static enum flow_err value(enum flow_param_kind kind, const uint8_t *v, uint16_t len)
{
	struct flow_param_desc desc = {"x", (uint8_t)kind, true, 0, 1, 0, NULL};

	(void)memset(&doc, 0, sizeof(doc));
	return flow_param_check(&doc, &desc, v, len);
}

ZTEST(flow_validate, test_wrong_forms_of_a_value)
{
	static const uint8_t zero[8] = {0};

	zassert_equal(value(FLOW_K_INT, zero, 3U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_BOOL, zero, 2U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_BOOL, (const uint8_t *)"\2", 1U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_COLOUR, zero, 3U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_COLOUR, zero, 4U), FLOW_ERR_PARAM_RANGE);
	zassert_equal(value(FLOW_K_COLOUR_ANY, zero, 4U), FLOW_OK);
	zassert_equal(value(FLOW_K_CONST, zero, 1U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_CONST, zero, 4U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_CONST, zero, 6U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_CONST, zero, 5U), FLOW_OK);
	zassert_equal(value(FLOW_K_CONST, (const uint8_t *)"\3\0", 2U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_CONST, (const uint8_t *)"\2\2", 2U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_CONST, (const uint8_t *)"\1\41", 35U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_CONST, (const uint8_t *)"\1\1\n", 3U), FLOW_ERR_CHARSET);
	zassert_equal(value(FLOW_K_STOPS, zero, 0U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_STOPS, (const uint8_t *)"\2\0", 2U), FLOW_ERR_COMPACT);
	zassert_equal(
	    value(FLOW_K_STOPS, (const uint8_t *)"\5\1\0\0\0\1\0\0\0\1\0\0\0\1\0\0\0\1\0\0\0", 21U),
	    FLOW_ERR_PARAM_RANGE);
	zassert_equal(value(FLOW_K_ROWS_STATE, zero, 0U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_ROWS_STATE, (const uint8_t *)"\1\2\1", 3U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_ROWS_STATE, (const uint8_t *)"\1\2\1\1\0", 5U),
		      FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_ROWS_STATE, (const uint8_t *)"\1\1\1\n\1", 5U),
		      FLOW_ERR_CHARSET);
	zassert_equal(value(FLOW_K_ROWS_COLOUR, (const uint8_t *)"\1", 1U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_ROWS_COLOUR, (const uint8_t *)"\1\1\1", 3U), FLOW_ERR_COMPACT);
	zassert_equal(value(FLOW_K_POINTER, zero, 0U), FLOW_OK, "the whole document");
	zassert_equal(value(FLOW_K_POINTER, (const uint8_t *)"/a~0~1", 6U), FLOW_OK);
	zassert_equal(value(FLOW_K_POINTER, (const uint8_t *)"/a~", 3U), FLOW_ERR_PARAM_RANGE);
	zassert_equal(value(FLOW_K_SLOT, zero, 0U), FLOW_ERR_SLOT);
}

ZTEST(flow_validate, test_character_sets)
{
	static const struct {
		enum flow_charset cs;
		const char *ok;	   /* each one alone, after an 'a' */
		const char *wrong; /* the same */
	} t[] = {{FLOW_CS_DISPLAY, "azAZ09 _.-", "`{@[/:,!\"\\\n\x7F\x80"},
		 {FLOW_CS_ID, "az09_", "AZ-. `{/:\x80"},
		 {FLOW_CS_SLOT, "az09-", "AZ_. `{/:\x80"},
		 {FLOW_CS_ASCII, " ~!#[]azAZ09/", "\"\\\x1F\x7F\x80"}};

	for (size_t i = 0U; i < ARRAY_SIZE(t); i++) {
		for (const char *c = t[i].ok; *c != '\0'; c++) {
			zassert_true(flow_charset_ok(t[i].cs, (const char[]){'a', *c}, 2U), "%c",
				     *c);
		}
		for (const char *c = t[i].wrong; *c != '\0'; c++) {
			zassert_false(flow_charset_ok(t[i].cs, (const char[]){'a', *c}, 2U), "%c",
				      *c);
		}
	}
	/* an id and a slot name start with a letter and are not empty */
	zassert_false(flow_charset_ok(FLOW_CS_ID, "1", 1U));
	zassert_false(flow_charset_ok(FLOW_CS_ID, "_", 1U));
	zassert_false(flow_charset_ok(FLOW_CS_ID, "", 0U));
	zassert_false(flow_charset_ok(FLOW_CS_SLOT, "-", 1U));
	zassert_false(flow_charset_ok(FLOW_CS_SLOT, "1", 1U));
	zassert_false(flow_charset_ok(FLOW_CS_SLOT, "", 0U));
	zassert_true(flow_charset_ok(FLOW_CS_DISPLAY, "", 0U));
	zassert_true(flow_charset_ok(FLOW_CS_ASCII, "", 0U));
}

ZTEST(flow_validate, test_types_of_pairs)
{
	/* event, bool, number, colour, state, text into both data inputs */
	static const char *const out[6] = {"p.heartbeat", "s.ok",    "p.level",
					   "m.out",	  "p.state", "s.text"};
	static const char *const ok[2] = {"011110", "001110"};

	for (size_t a = 0U; a < 6U; a++) {
		for (size_t b = 0U; b < 6U; b++) {
			for (int select = 0; select < 2; select++) {
				bool good = (a == b) && (ok[select][a] == '1');

				(void)snprintf(
				    text, sizeof(text),
				    HEAD "{\"id\":\"p\",\"type\":\"src.push\"},"
					 "{\"id\":\"s\",\"type\":\"src.poll\",\"params\":{"
					 "\"url\":\"http://a\",\"interval_ms\":10000}},"
					 "{\"id\":\"m\",\"type\":\"map_colour\",\"params\":{"
					 "\"rows\":[[\"failure\",\"red\"]]}},"
					 "{\"id\":\"x\",\"type\":\"%s\"}],\"wires\":["
					 "[\"p.state\",\"m.in\"],%s[\"%s\",\"x.a\"],"
					 "[\"%s\",\"x.b\"]]}",
				    (select != 0) ? "select" : "latest",
				    (select != 0) ? "[\"s.ok\",\"x.cond\"]," : "", out[a], out[b]);
				zassert_equal(check(text), good ? FLOW_OK : FLOW_ERR_TYPE, "%s: %s",
					      text, flow_err_name(err.code));
			}
		}
	}
}

ZTEST(flow_validate, test_credential_needs_https)
{
	static const char *const url[2] = {"http://a.example/", "https://a.example/"};
	static const char *const type[2] = {"src.poll", "src.jenkins"};
	char params[128];

	for (int i = 0; i < 4; i++) {
		(void)snprintf(params, sizeof(params),
			       "\"url\":\"%s\",\"interval_ms\":10000,\"credential\":\"ci\"",
			       url[i % 2]);
		zassert_equal(check_param(type[i / 2], params, NONE, ""),
			      ((i % 2) == 0) ? FLOW_ERR_HOST : FLOW_OK);
	}
	/* the parser refuses a text over every limit before it is stored */
	(void)snprintf(text2, sizeof(text2), "\"credential\":\"%0200d\"", 1);
	zassert_equal(check_param("src.poll", text2, NONE, ""), FLOW_ERR_SLOT);
	zassert_equal(check_param("src.timer", "\"interval_ms\":1000,\"once\":false", NONE, ""),
		      FLOW_OK);
	zassert_equal(flow_param_int(&doc, &doc.nodes[1], 1U), 0);
	/* the second row of a map has the wrong type; the third is not read */
	zassert_equal(check_param("map_state",
				  "\"rows\":[[1,\"failure\"],[true,\"failure\"],[2,\"failure\"]]",
				  LEVEL, "in"),
		      FLOW_ERR_TYPE);
}

ZTEST(flow_validate, test_document_that_no_parser_made)
{
	(void)memset(&doc, 0, sizeof(doc));
	zassert_equal(flow_validate(&doc, &err), -EINVAL);
	zassert_equal(err.code, FLOW_ERR_SCHEMA);
	(void)strcpy(doc.name, "t");
	zassert_equal(flow_validate(&doc, &err), -EINVAL);
	zassert_equal(err.code, FLOW_ERR_SCHEMA);
	doc.n_nodes = 1U;
	doc.nodes[0].type = (uint8_t)FLOW_N_NOT;
	(void)strcpy(doc.nodes[0].id, "a");
	doc.n_wires = 1U;
	doc.wires[0] = (struct flow_wire){1U, 1U, 0U, 0U, 0U};
	zassert_equal(flow_validate(&doc, &err), -EINVAL);
	zassert_equal(err.code, FLOW_ERR_UNKNOWN_ID);
	doc.wires[0] = (struct flow_wire){0U, 1U, 1U, 0U, 0U};
	zassert_equal(flow_validate(&doc, &err), -EINVAL);
	zassert_equal(err.code, FLOW_ERR_UNKNOWN_ID);
	doc.wires[0] = (struct flow_wire){0U, 1U, 0U, 7U, 0U};
	zassert_equal(flow_validate(&doc, &err), -EINVAL);
	zassert_equal(err.code, FLOW_ERR_UNKNOWN_PORT);
	doc.n_wires = 0U;
	doc.n_states = 1U;
	(void)strcpy(doc.state_name[0], "A");
	zassert_equal(flow_validate(&doc, &err), -EINVAL);
	zassert_equal(err.code, FLOW_ERR_CHARSET);
	doc.n_states = 0U;
	(void)strcpy(doc.author, "a\\b");
	zassert_equal(flow_validate(&doc, &err), -EINVAL);
	zassert_equal(err.code, FLOW_ERR_CHARSET);
	doc.author[0] = '\0';
	/* bytes after the last whole record */
	doc.n_wires = 0U;
	doc.nodes[0].params_len = 2U;
	zassert_equal(flow_validate(&doc, &err), -EINVAL);
	zassert_equal(err.code, FLOW_ERR_COMPACT);
}

/* The limits over all enabled flows: at the limit, then one over; the refused one adds nothing. */
/* Every limit of a set at its value and one above it, with a flow that adds one of each. */
ZTEST(flow_validate, test_set_limits_are_exact)
{
	static const struct {
		struct flow_set_acc full; /* one place is left */
		enum flow_err want;
	} t[] = {
	    {{.flows = CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX - 1}, FLOW_ERR_LIMIT_FLOWS},
	    {{.nodes = CONFIG_LUMNAL_FLOW_NODES_MAX - 4}, FLOW_ERR_LIMIT_NODES},
	    {{.manual = CONFIG_LUMNAL_FLOW_MANUAL_MAX - 1}, FLOW_ERR_LIMIT_NODES},
	    {{.wires = CONFIG_LUMNAL_FLOW_WIRES_MAX - 1}, FLOW_ERR_LIMIT_WIRES},
	    {{.fx = CONFIG_LUMNAL_FLOW_FX_MAX - 1}, FLOW_ERR_LIMIT_FX},
	    {{.poll = CONFIG_LUMNAL_FLOW_POLL_MAX - 1}, FLOW_ERR_LIMIT_POLL},
	};

	zassert_equal(check(HEAD
			    "{\"id\":\"a\",\"type\":\"src.manual\"},"
			    "{\"id\":\"b\",\"type\":\"src.poll\",\"params\":{"
			    "\"url\":\"http://a\",\"interval_ms\":10000}},"
			    "{\"id\":\"c\",\"type\":\"fx.gradient\",\"params\":{\"zone\":\"ring\","
			    "\"priority\":1,\"stops\":[\"red\",\"blue\"]}},"
			    "{\"id\":\"d\",\"type\":\"not\"}],\"wires\":[[\"b.ok\",\"d.in\"]]}"),
		      FLOW_OK, "%s", flow_err_name(err.code));
	for (size_t i = 0U; i < ARRAY_SIZE(t); i++) {
		struct flow_set_acc acc = t[i].full;

		zassert_equal(flow_set_add(&acc, &doc, &err), 0, "%u", (unsigned int)i);
		zassert_equal(flow_set_add(&acc, &doc, &err), -EINVAL, "%u", (unsigned int)i);
		zassert_equal(err.code, t[i].want, "%u", (unsigned int)i);
		/* one above the limit, not four or two */
		acc = t[i].full;
		acc.flows += (acc.flows != 0U) ? 1U : 0U;
		acc.nodes += (acc.nodes != 0U) ? 1U : 0U;
		acc.manual += (acc.manual != 0U) ? 1U : 0U;
		acc.wires += (acc.wires != 0U) ? 1U : 0U;
		acc.fx += (acc.fx != 0U) ? 1U : 0U;
		acc.poll += (acc.poll != 0U) ? 1U : 0U;
		zassert_equal(flow_set_add(&acc, &doc, &err), -EINVAL, "%u", (unsigned int)i);
		zassert_equal(err.code, t[i].want, "%u", (unsigned int)i);
	}
}

ZTEST(flow_validate, test_set_limits)
{
	static const struct {
		const char *node; /* format with one %d */
		unsigned int each;
		unsigned int limit;
		enum flow_err want;
	} t[] = {
	    {"{\"id\":\"n%d\",\"type\":\"src.push\"}", 22U, 64U, FLOW_ERR_LIMIT_NODES},
	    {"{\"id\":\"n%d\",\"type\":\"src.manual\"}", 2U, 4U, FLOW_ERR_LIMIT_NODES},
	    {"{\"id\":\"n%d\",\"type\":\"src.jenkins\",\"params\":{\"url\":\"http://a\","
	     "\"interval_ms\":10000}}",
	     2U, 4U, FLOW_ERR_LIMIT_POLL},
	    {"{\"id\":\"n%d\",\"type\":\"fx.gradient\",\"params\":{\"zone\":\"ring\","
	     "\"priority\":1,\"stops\":[\"red\",\"blue\"]}}",
	     8U, 16U, FLOW_ERR_LIMIT_FX},
	    {"{\"id\":\"n%d\",\"type\":\"src.push\"}", 1U, 4U, FLOW_ERR_LIMIT_FLOWS},
	};

	for (size_t i = 0U; i < ARRAY_SIZE(t); i++) {
		struct flow_set_acc acc = {0};
		struct flow_set_acc before;
		size_t at = (size_t)snprintf(text, sizeof(text), HEAD);
		unsigned int fit = t[i].limit / t[i].each;

		for (unsigned int n = 0U; n < t[i].each; n++) {
			at += (size_t)snprintf(&text[at], sizeof(text) - at, (n == 0U) ? "" : ",");
			at += (size_t)snprintf(&text[at], sizeof(text) - at, t[i].node, n);
		}
		(void)snprintf(&text[at], sizeof(text) - at, "],\"wires\":[]}");
		zassert_equal(check(text), FLOW_OK, "%s", flow_err_name(err.code));
		for (unsigned int n = 0U; n < fit; n++) {
			zassert_equal(flow_set_add(&acc, &doc, &err), 0);
		}
		before = acc;
		zassert_equal(flow_set_add(&acc, &doc, &err), -EINVAL);
		zassert_equal(err.code, t[i].want, "%s", flow_err_name(err.code));
		zassert_mem_equal(&acc, &before, sizeof(acc));
	}
}

ZTEST(flow_validate, test_set_limits_of_wires_and_parameters)
{
	static const struct {
		const char *name;
		enum flow_err want;
	} t[] = {{"accept/limit_wires.json", FLOW_ERR_LIMIT_NODES},
		 {"accept/limit_rows.json", FLOW_ERR_LIMIT_FLOWS}};

	for (size_t i = 0U; i < ARRAY_SIZE(t); i++) {
		struct flow_set_acc acc = {0};
		int rc = 0;

		for (size_t k = 0U; k < ARRAY_SIZE(corpus); k++) {
			if (strcmp(corpus[k].name, t[i].name) == 0) {
				zassert_equal(flow_parse((const char *)corpus[k].data,
							 corpus[k].len, &doc, &err),
					      0);
				zassert_equal(flow_validate(&doc, &err), 0);
			}
		}
		while (rc == 0) {
			rc = flow_set_add(&acc, &doc, &err);
		}
		zassert_equal(err.code, t[i].want, "%s", flow_err_name(err.code));
	}
	/* the sums of wires and of parameter bytes alone */
	struct flow_set_acc acc = {.wires = 128U};

	zassert_equal(check(HEAD
			    "{\"id\":\"p\",\"type\":\"src.push\"},{\"id\":\"n\",\"type\":\"not\"}],"
			    "\"wires\":[[\"p.level\",\"n.in\"]]}"),
		      FLOW_OK);
	zassert_equal(flow_set_add(&acc, &doc, &err), -EINVAL);
	zassert_equal(err.code, FLOW_ERR_LIMIT_WIRES);
	zassert_equal(check_param("src.timer", "\"interval_ms\":1000", NONE, ""), FLOW_OK);
	acc = (struct flow_set_acc){.arena = 6144U - 8U};
	zassert_equal(flow_set_add(&acc, &doc, &err), 0);
	zassert_equal(acc.arena, 6144U);
	zassert_equal(flow_set_add(&acc, &doc, &err), -EINVAL);
	zassert_equal(err.code, FLOW_ERR_LIMIT_POOL);
}

ZTEST(flow_validate, test_names_of_the_table)
{
	zassert_is_null(flow_desc(0U));
	zassert_is_null(flow_desc((uint8_t)FLOW_N_END));
	zassert_equal(flow_type_of("fx.off", 6U), FLOW_N_FX_OFF);
	zassert_equal(flow_type_of("fx.of", 5U), 0U);
	zassert_str_equal(flow_err_name(FLOW_ERR_NEWER), "FLOW_ERR_NEWER");
	zassert_str_equal(flow_err_name(FLOW_ERR_COUNT), "FLOW_ERR_?");
	for (int64_t v = INT32_MIN; v <= INT32_MAX; v += 65521) {
		uint8_t b[4];

		flow_put_le32(b, (int32_t)v);
		zassert_equal(flow_get_le32(b), (int32_t)v);
	}
}

ZTEST_SUITE(flow_validate, NULL, NULL, NULL, NULL, NULL);
