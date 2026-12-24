/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Effects and compositor (plan 30 T5, T7; TC-351 and TC-368). Each flow runs on the real engine.
 * The expected values are written by hand from annex section 9.
 */
#include "flow_light.h"

#define FLOW(nodes, wires)                                                                         \
	"{\"schema\":\"lumnal.flow/1\",\"name\":\"t\",\"nodes\":[{\"id\":\"p\",\"type\":\"src."    \
	"push\"}," nodes "],\"wires\":[" wires "]}"
#define NODE(id, type, params) "{\"id\":\"" id "\",\"type\":\"" type "\",\"params\":{" params "}}"
#define WIRE(from, to) "[\"" from "\",\"" to "\"]"
/* success: the first colour, failure: the second, all others: none */
#define MAP(id, a, b)                                                                              \
	NODE(id, "map_colour", "\"rows\":[[\"success\",\"" a "\"],[\"failure\",\"" b "\"]]")
#define ONE(type, a, b, params)                                                                    \
	FLOW(MAP("m", a, b) "," NODE("f", type, params),                                           \
	     WIRE("p.state", "m.in") "," WIRE("m.out", "f.colour"))
#define RING "\"zone\":\"ring\",\"priority\":3"

static void load(const char *text, uint32_t now) { light_load_text(text, strlen(text), now); }
static void state(const char *name, uint32_t now)
{
	light_state(FLOW_N_SRC_PUSH, name, now);
	light_at(now);
}
static void expect(uint8_t first, uint8_t end, uint32_t rgb)
{
	for (uint8_t i = first; i < end; i++) {
		zassert_equal(led_hex(&frame.led[i]), rgb, "LED %u: %06x, not %06x", i,
			      led_hex(&frame.led[i]), rgb);
	}
}
static void expect_ref(uint8_t first, uint8_t end, uint32_t rgb)
{
	for (uint8_t i = first; i < end; i++) {
		zassert_equal(led_hex(&frame.ref[i]), rgb, "LED %u: %06x", i,
			      led_hex(&frame.ref[i]));
	}
}

ZTEST(flow_fx, test_solid_in_each_zone)
{
	static const struct {
		const char *zone;
		uint8_t first, end;
	} t[] = {{"ring", 0, 32}, {"arc_a", 0, 16}, {"arc_b", 16, 32}, {"centre", 32, 36}};
	char text[512];

	for (size_t i = 0; i < ARRAY_SIZE(t); i++) {
		(void)snprintf(text, sizeof(text),
			       ONE("fx.solid", "#102030", "off", "\"zone\":\"%s\",\"priority\":0"),
			       t[i].zone);
		load(text, 0);
		zassert_false(lit, "the colour none shows nothing");
		zassert_false(frame.has_ref);
		state("success", 20);
		zassert_true(lit);
		zassert_true(frame.has_ref);
		expect(0, t[i].first, 0);
		expect(t[i].first, t[i].end, 0x102030);
		expect(t[i].end, FLOW_LEDS, 0);
		expect_ref(t[i].first, t[i].end, 0x102030);
		/* black covers, "none" does not */
		state("failure", 40);
		zassert_true(lit);
		expect(0, FLOW_LEDS, 0);
		state("aborted", 60);
		zassert_false(lit);
	}
}

ZTEST(flow_fx, test_blink)
{
	load(ONE("fx.blink", "red", "green", RING ",\"on_ms\":300,\"off_ms\":100,\"count\":3"), 0);
	state("success", 0xFFFFFF00U);
	expect(0, 32, 0xFF0000);
	light_at(0xFFFFFF00U + 299U);
	expect(0, 32, 0xFF0000);
	light_at(0xFFFFFF00U + 300U);
	zassert_true(lit, "the dark phase is not idle");
	expect(0, FLOW_LEDS, 0);
	expect_ref(0, 32, 0xFF0000);
	light_at(0xFFFFFF00U + 399U);
	expect(0, FLOW_LEDS, 0);
	/* an equal value does not start it again */
	state("success", 0xFFFFFF00U + 400U);
	expect(0, 32, 0xFF0000);
	light_at(0xFFFFFF00U + 1199U);
	zassert_true(frame.has_ref);
	light_at(0xFFFFFF00U + 1200U);
	zassert_false(lit || frame.has_ref, "three cycles");
	state("success", 0xFFFFFF00U + 1300U);
	zassert_false(lit, "nor after the end");
	state("failure", 0xFFFFFF00U + 1400U);
	expect(0, 32, 0x00FF00);
}

/* Without a count it goes on. */
ZTEST(flow_fx, test_blink_without_end)
{
	load(ONE("fx.blink", "red", "green", RING ",\"on_ms\":300,\"off_ms\":100"), 0);
	state("success", 0);
	light_at(400000000U);
	expect(0, 32, 0xFF0000);
	light_at(400000300U);
	zassert_true(lit);
	expect(0, FLOW_LEDS, 0);
	zassert_true(frame.has_ref);
}

ZTEST(flow_fx, test_pulse)
{
	load(ONE("fx.pulse", "#ff8001", "off", RING ",\"period_ms\":1001,\"min_percent\":20"), 0);
	state("success", 1000);
	expect(0, 32, 0xFF8001);
	light_at(1250); /* 100 - 80 * 250 / 500 = 60 */
	expect(0, 32, 0x994C00);
	light_at(1499); /* 100 - 79 = 21 */
	expect(0, 32, 0x351A00);
	light_at(1500); /* 20 */
	expect(0, 32, 0x331900);
	light_at(1751); /* 20 + 80 * 251 / 501 = 60 */
	expect(0, 32, 0x994C00);
	light_at(2001);
	expect(0, 32, 0xFF8001);
	expect_ref(0, 32, 0xFF8001);
}

ZTEST(flow_fx, test_fade)
{
	load(ONE("fx.fade", "#c80000", "#00640a", RING ",\"duration_ms\":1000"), 0);
	state("success", 100);
	expect(0, 32, 0); /* from dark */
	expect_ref(0, 32, 0xC80000);
	light_at(350);
	expect(0, 32, 0x320000);
	light_at(1100);
	expect(0, 32, 0xC80000);
	light_at(9000);
	expect(0, 32, 0xC80000);
	/* from the colour that shows; toward zero: 200 - 200 * 0.333 = 133.4 is 134 */
	state("failure", 9000);
	expect(0, 32, 0xC80000);
	expect_ref(0, 32, 0xC8640A);
	light_at(9333);
	expect(0, 32, 0x862103);
	/* a change on the way starts from there */
	state("success", 9333);
	expect(0, 32, 0x862103);
	/* "none" ends it */
	state("aborted", 9400);
	zassert_false(lit);

	load(ONE("fx.fade", "#ff0000", "off", RING ",\"duration_ms\":1000,\"curve\":\"ease\""), 0);
	state("success", 0);
	light_at(250); /* 0.25^2 * 2.5 = 0.156 */
	expect(0, 32, 0x270000);
	light_at(500);
	expect(0, 32, 0x7F0000);
	light_at(1000);
	expect(0, 32, 0xFF0000);
}

ZTEST(flow_fx, test_gradient)
{
	load(FLOW(NODE("g", "fx.gradient",
		       "\"zone\":\"centre\",\"priority\":1,\"stops\":[\"#000000\",\"#5a0000\"]"),
		  ""),
	     0);
	/* 0, 1/3, 2/3, 1 in 1/1000 */
	expect(32, 33, 0);
	expect(33, 34, 0x1D0000);
	expect(34, 35, 0x3B0000);
	expect(35, 36, 0x5A0000);
	expect_ref(32, 36, 0x5A0000);

	load(FLOW(NODE("g", "fx.gradient",
		       "\"zone\":\"centre\",\"priority\":1,\"stops\":[\"#640000\",\"#006400\","
		       "\"#000064\",\"#646464\"]"),
		  ""),
	     0);
	expect(33, 34, 0x006400);
	expect(34, 35, 0x000064);
	expect(35, 36, 0x646464);
	expect_ref(32, 36, 0x646464);

	/* turning: two stops at 0 and 500, and back to the first */
	load(FLOW(NODE("g", "fx.gradient",
		       "\"zone\":\"centre\",\"priority\":1,\"stops\":[\"#640000\",\"#000000\"],"
		       "\"turn_ms\":1000"),
		  ""),
	     0);
	expect(32, 33, 0x640000);
	expect(33, 34, 0x320000);
	expect(34, 35, 0);
	expect(35, 36, 0x320000);
	light_at(100);
	expect(32, 33, 0x500000);
	expect(33, 34, 0x1E0000);
	expect(34, 35, 0x140000);
	expect(35, 36, 0x460000);
	light_at(1000);
	expect(32, 33, 0x640000);
}

ZTEST(flow_fx, test_gradient_enable)
{
	load(FLOW(NODE("r", "in_range", "\"min\":1,\"max\":9") "," NODE(
		      "g", "fx.gradient", RING ",\"stops\":[\"red\",\"red\"]"),
		  WIRE("p.level", "r.in") "," WIRE("r.out", "g.enable")),
	     0);
	zassert_false(lit, "the input is not valid yet");
	light_number(FLOW_N_SRC_PUSH, 1, 5, 20);
	light_at(20);
	expect(0, 32, 0xFF0000);
	light_number(FLOW_N_SRC_PUSH, 1, 0, 40);
	light_at(40);
	zassert_false(lit);
}

ZTEST(flow_fx, test_rotate)
{
	load(ONE("fx.rotate", "#5a0000", "off", RING ",\"turn_ms\":3200,\"tail\":3"), 0);
	state("success", 0);
	expect(0, 1, 0x5A0000);
	expect(1, 30, 0);
	expect(30, 31, 0x1E0000);
	expect(31, 32, 0x3C0000);
	light_at(199);
	expect(1, 2, 0x5A0000);
	light_at(500);
	expect(5, 6, 0x5A0000);
	expect(4, 5, 0x3C0000);
	expect(3, 4, 0x1E0000);
	expect(0, 3, 0);
	expect(6, 32, 0);
	expect_ref(0, 32, 0x5A0000);
	/* a tail longer than the zone */
	load(ONE("fx.rotate", "#500000", "off",
		 "\"zone\":\"centre\",\"priority\":1,\"turn_ms\":400,\"tail\":8"),
	     0);
	state("success", 0);
	expect(32, 33, 0x500000);
	expect(35, 36, 0x460000);
	expect(34, 35, 0x3C0000);
	expect(33, 34, 0x320000);
}

/* SYS-032, SW-021 */
ZTEST(flow_fx, test_level)
{
#define LEVEL(more, wires)                                                                         \
	FLOW(NODE("q", "src.poll", "\"url\":\"http://a\",\"interval_ms\":10000") "," NODE(         \
		 "f", "fx.level", "\"priority\":1,\"colour\":\"#c80000\"" more),                   \
	     WIRE("p.level", "f.level") wires)
	static const struct {
		int32_t permille;
		uint8_t full;
		uint32_t next; /* the LED after the full ones */
	} t[] = {{0, 0, 0},	   {250, 8, 0},	       {500, 16, 0},  {516, 16, 0x660000},
		 {750, 24, 0},	   {1000, 32, 0},      {1200, 32, 0}, {-3, 0, 0},
		 {1, 0, 0x060000}, {999, 31, 0xC10000}};

	load(LEVEL("", ""), 0);
	zassert_false(lit);
	for (size_t i = 0; i < ARRAY_SIZE(t); i++) {
		light_number(FLOW_N_SRC_PUSH, 1, t[i].permille, 1000U * i);
		light_at(1000U * i);
		zassert_equal(lit, t[i].full > 0 || t[i].next > 0, "%d", t[i].permille);
		expect(0, t[i].full, 0xC80000);
		expect(t[i].full, MIN(t[i].full + 1, 32), t[i].next);
		expect(t[i].full + 1, FLOW_LEDS, 0);
		expect_ref(0, 32, 0xC80000);
	}
	load(LEVEL(",\"background\":\"none\"", ""), 0);
	light_number(FLOW_N_SRC_PUSH, 1, 500, 20);
	light_at(20);
	expect(16, 32, 0);
	expect_ref(16, 32, 0xC80000);
	/* a start LED, the bar goes over the end; a background */
	load(LEVEL(",\"background\":\"#00000a\"", "," WIRE("q.value", "f.start")), 0);
	light_number(FLOW_N_SRC_PUSH, 1, 250, 20);
	light_at(20);
	zassert_false(lit, "a wired start blocks until it is valid");
	light_number(FLOW_N_SRC_POLL, 0, 30, 40);
	light_at(40);
	expect(30, 32, 0xC80000);
	expect(0, 6, 0xC80000);
	expect(6, 30, 0x00000A);
	expect_ref(0, 32, 0xC8000A);
	light_number(FLOW_N_SRC_POLL, 0, 99, 60);
	light_at(60);
	expect(31, 32, 0xC80000);
	expect(30, 31, 0x00000A);
	light_number(FLOW_N_SRC_POLL, 0, -1, 80);
	light_at(80);
	expect(0, 8, 0xC80000);
	expect(8, 32, 0x00000A);
}

/* Lifetime rules 4 and 5. */
ZTEST(flow_fx, test_priority_expiry_and_off)
{
	load(
	    FLOW(
		NODE("m", "map_colour", "\"rows\":[[\"success\",\"red\"],[\"failure\",\"red\"]]") "," NODE(
		    "n", "map_colour",
		    "\"rows\":[[\"failure\",\"blue\"]]") "," NODE("hi", "fx.solid",
								  "\"zone\":\"arc_a\","
								  "\"priority\":5,\"expiry_ms\":"
								  "500") "," NODE("lo", "fx.solid",
										  "\"zone\":"
										  "\"ring\","
										  "\"priority\":"
										  "2") "," NODE("o",
												"fx"
												".o"
												"f"
												"f",
												"\""
												"zo"
												"ne"
												"\""
												":"
												"\""
												"ri"
												"ng"
												"\""
												","
												"\""
												"pr"
												"io"
												"ri"
												"ty"
												"\""
												":"
												"2"),
		WIRE("p.state", "m.in") "," WIRE("p.state", "n.in") "," WIRE(
		    "n.out", "hi.colour") "," WIRE("m.out", "lo.colour") "," WIRE("p.heartbeat",
										  "o.trigger")),
	    0);
	state("failure", 0);
	expect(0, 16, 0x0000FF);
	expect(16, 32, 0xFF0000);
	expect_ref(0, 16, 0xFF00FF); /* the hidden one counts */
	light_at(499);
	expect(0, 16, 0x0000FF);
	light_at(500);
	expect(0, 32, 0xFF0000);
	light_post(FLOW_N_SRC_PUSH, 0, 2, (struct flow_value){.type = FLOW_T_EVENT});
	light_at(520);
	zassert_false(lit, "fx.off");
	state("success", 540);
	zassert_false(lit, "red again is an equal value");
	state("aborted", 560);
	state("success", 580);
	expect(0, 32, 0xFF0000);
	/* fx.off has its own zone and priority only */
	state("failure", 600);
	light_post(FLOW_N_SRC_PUSH, 0, 2, (struct flow_value){.type = FLOW_T_EVENT});
	light_at(620);
	expect(0, 16, 0x0000FF);
	expect(16, 32, 0);
}

ZTEST(flow_fx, test_same_priority)
{
#define TWO                                                                                                       \
	FLOW(                                                                                                     \
	    NODE(                                                                                                 \
		"m", "map_colour",                                                                                \
		"\"rows\":[[\"success\",\"red\"],[\"failure\",\"red\"],[\"building\","                            \
		"\"cyan\"]]") "," NODE("n", "map_colour",                                                         \
				       "\"rows\":[[\"success\",\"green\"],[\"failure\","                          \
				       "\"blue\"],[\"building\",\"green\"]]") "," NODE("s1",                      \
										       "fx.solid",                \
										       RING) "," NODE("s2",       \
												      "fx.solid", \
												      RING),      \
	    WIRE("p.state", "m.in") "," WIRE("p.state", "n.in") "," WIRE(                                         \
		"m.out", "s1.colour") "," WIRE("n.out", "s2.colour"))
	load(TWO, 0);
	state("success", 20);
	expect(0, 32, 0x00FF00); /* the same tick: the later node */
	state("building", 40);	 /* only s1 changes */
	expect(0, 32, 0x00FFFF);
	state("failure", 60);
	expect(0, 32, 0x0000FF);
	/* a new load ends everything */
	flow_fx_stop_all(&fx);
	light_at(80);
	zassert_false(lit);
}

/* Damaged parameters: dark, and no crash. */
/* Clears a parameter of the only node of a type; the effect then starts again from it. */
static void damage(uint8_t type, uint8_t param)
{
	for (uint8_t i = 0; i < engine.img.n_nodes; i++) {
		if (engine.img.node[i].type == type) {
			engine.img.arena[engine.img.node[i].par + param] = 0;
			flow_fx_stop_all(&fx);
			return;
		}
	}
	zassert_unreachable("no such node");
}

ZTEST(flow_fx, test_damaged_parameters)
{
	load(ONE("fx.fade", "red", "off", RING ",\"duration_ms\":1000"), 0);
	damage(FLOW_N_FX_FADE, 3);
	state("success", 20);
	zassert_true(lit);
	expect(0, 32, 0);

	load(LEVEL("", ""), 0);
	damage(FLOW_N_FX_LEVEL, 2);
	light_number(FLOW_N_SRC_PUSH, 1, 1000, 20);
	light_at(20);
	zassert_true(lit);
	expect(0, 32, 0);

	load(FLOW(NODE("r", "in_range", "\"min\":1,\"max\":9") "," NODE(
		      "g", "fx.gradient", RING ",\"stops\":[\"red\",\"red\"]"),
		  WIRE("p.level", "r.in") "," WIRE("r.out", "g.enable")),
	     0);
	damage(FLOW_N_FX_GRADIENT, 3);
	light_number(FLOW_N_SRC_PUSH, 1, 5, 20);
	light_at(20);
	zassert_true(lit);
	expect(0, 32, 0);
}

/* More effect nodes than slots cannot come from the validator; the slot table still holds. */
ZTEST(flow_fx, test_full_table)
{
	load(ONE("fx.solid", "red", "off", RING), 0);
	for (size_t i = 0; i < ARRAY_SIZE(fx.slot); i++) {
		fx.slot[i].used = true;
		fx.slot[i].node = 60;
	}
	state("success", 20);
	zassert_false(lit);
}

ZTEST_SUITE(flow_fx, NULL, NULL, NULL, NULL, NULL);
