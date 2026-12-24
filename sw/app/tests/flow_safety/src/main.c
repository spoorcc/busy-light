/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The flash limit (plan 30 T6, T18, T32, T39, T41; TC-354, SYS-057). The oracle counts flashes on
 * the frames that came out, in floating point and from the texts of WCAG 2.2 and ITU-R BT.1702-3.
 * It shares no code with the stage.
 */
#include "flow/flow_safety.h"
#include "flow_light.h"

#define TICKS_MAX 3000

static struct flow_safety s;
static struct led_rgb shown[TICKS_MAX][FLOW_LEDS];
static uint32_t n_shown;
static uint32_t n_held;
static uint32_t seed;

static uint32_t rnd(uint32_t n)
{
	seed = seed * 1664525U + 1013904223U;
	return (seed >> 16) % n;
}

static void start(void)
{
	flow_safety_init(&s);
	n_shown = 0;
	n_held = 0;
}
static enum flow_safety_result give(uint32_t now, const struct flow_frame *in, bool holdable)
{
	enum flow_safety_result rc = flow_safety_filter(&s, now, holdable, in);

	zassert_true(n_shown < TICKS_MAX);
	memcpy(shown[n_shown++], s.out.led, sizeof(shown[0]));
	n_held += rc == FLOW_SAFETY_HELD ? 1 : 0;
	return rc;
}
static struct flow_frame all(uint32_t rgb)
{
	struct flow_frame f = {.has_ref = true};

	for (size_t i = 0; i < FLOW_LEDS; i++) {
		f.led[i] = (struct led_rgb){rgb >> 16, rgb >> 8, rgb};
	}
	f.ref[0] = f.led[0];
	return f;
}

/* ---- the oracle ---- */

static double linear(uint8_t code)
{
	double c = code / 255.0;

	double x = (c + 0.055) / 1.055;
	double root = 1;

	if (c <= 0.04045) {
		return c / 12.92;
	}
	/* x to the power of 2.4 is x^2 times the fifth root of x^2 (Newton) */
	for (int i = 0; i < 40; i++) {
		root -=
		    (root * root * root * root * root - x * x) / (5 * root * root * root * root);
	}
	return x * x * root;
}
/* The stage decides "saturated red" on 16-bit light: three pairs of codes are on the edge. */
static uint32_t code16(double v) { return (uint32_t)(65535 * v + 0.5); }
static double signal_of(uint32_t tick, uint32_t first, uint32_t end, bool red)
{
	double sum = 0;

	for (uint32_t i = first; i < end; i++) {
		double r = linear(shown[tick][i].r);
		double g = linear(shown[tick][i].g);
		double b = linear(shown[tick][i].b);

		if (red) {
			sum += 4 * code16(g) <= code16(r) && 4 * code16(b) <= code16(r) ? r : 0;
		} else {
			sum += 0.2126 * r + 0.7152 * g + 0.0722 * b;
		}
	}
	return sum / (end - first);
}
/* The most opposite changes in one second. The steps are a little larger than the ones of the
 * stage, so that rounding cannot decide. */
static uint32_t worst(uint32_t first, uint32_t end, bool red)
{
	uint32_t times[TICKS_MAX];
	uint32_t n = 0;
	uint32_t most = 0;
	double peak = signal_of(0, first, end, red);
	int dir = 0;

	for (uint32_t t = 1; t < n_shown; t++) {
		double v = signal_of(t, first, end, red);

		if (dir != 0 && (v - peak) * dir > 0) {
			peak = v;
		} else if ((MAX(v, peak) - MIN(v, peak)) > 0.0012 &&
			   (MAX(v, peak) - MIN(v, peak)) / (v + peak) > 1.002 / 17) {
			dir = v > peak ? 1 : -1;
			peak = v;
			times[n++] = t;
		}
	}
	for (uint32_t i = 0; i < n; i++) {
		uint32_t k = i;

		while (k < n && times[k] - times[i] < 1000 / FLOW_TICK_MS) {
			k++;
		}
		most = MAX(most, k - i);
	}
	return most;
}
static uint32_t worst_of_all(void)
{
	static const uint8_t areas[][2] = {{0, 32}, {0, 16}, {16, 32}, {32, 36}};
	uint32_t most = 0;

	for (int red = 0; red < 2; red++) {
		for (size_t i = 0; i < ARRAY_SIZE(areas); i++) {
			most = MAX(most, worst(areas[i][0], areas[i][1], red != 0));
		}
		for (uint32_t i = 0; i < FLOW_LEDS; i++) {
			most = MAX(most, worst(i, i + 1, red != 0));
		}
	}
	return most;
}

/* ---- blinking ---- */

static uint32_t blink(uint32_t a, uint32_t b, uint32_t period_ms, uint32_t t0)
{
	const struct flow_frame fa = all(a);
	const struct flow_frame fb = all(b);

	start();
	for (uint32_t t = 0; t < 5000; t += FLOW_TICK_MS) {
		(void)give(t0 + t, t % period_ms < period_ms / 2 ? &fa : &fb, true);
	}
	return n_held;
}

ZTEST(flow_safety, test_blink_rates_and_levels)
{
	static const uint32_t starts[] = {0, 0xFFFFFFFFU - 2400U};
	static const struct {
		uint32_t a, b, period_ms;
		bool held;
	} t[] = {{0xFFFFFF, 0, 1000, false},	   {0xFFFFFF, 0, 500, false},
		 {0xFFFFFF, 0, 360, false},	   {0xFFFFFF, 0, 280, true},
		 {0xFFFFFF, 0, 100, true},	   {0x333333, 0, 100, true},
		 {0x333333, 0x202020, 100, true},  {0x0C0C0C, 0, 100, true},
		 {0xFFFFFF, 0xF0F0F0, 100, true},  /* 13 percent less light */
		 {0xFFFFFF, 0xF8F8F8, 100, false}, /* 6 percent: no flash by the 1/17 contrast */
		 {0x020202, 0, 100, false},	   /* below the floor of 0.1 percent */
		 {0xFF0000, 0x00FF00, 100, true},  {0x400000, 0x000060, 100, true},
		 {0x123456, 0x123456, 100, false}};

	for (size_t i = 0; i < ARRAY_SIZE(t); i++) {
		for (size_t k = 0; k < ARRAY_SIZE(starts); k++) {
			uint32_t held = blink(t[i].a, t[i].b, t[i].period_ms, starts[k]);

			zassert_equal(held > 0, t[i].held, "%06x %06x %u", t[i].a, t[i].b,
				      t[i].period_ms);
			zassert_true(worst_of_all() <= FLOW_FLASH_CHANGES);
			if (t[i].a != t[i].b && t[i].held) {
				/* the limit is used, the light does not freeze */
				zassert_equal(worst(0, 32, false), FLOW_FLASH_CHANGES);
			}
		}
	}
}

/* Red and blue of the same light: only the red signal sees it. */
ZTEST(flow_safety, test_red_alone)
{
	(void)blink(0x800000, 0x0000D9, 100, 0);
	zassert_true(n_held > 0);
	zassert_true(worst(0, 32, true) <= FLOW_FLASH_CHANGES);
	zassert_true(worst(0, 32, true) > 0);
	zassert_equal(worst(0, 32, false), 0, "the light does not change");
}

/* One LED, one arc, the centre: a region does not hide them. */
ZTEST(flow_safety, test_small_areas)
{
	static const uint8_t areas[][2] = {{7, 8}, {35, 36}, {0, 16}, {16, 32}, {32, 36}};

	for (size_t i = 0; i < ARRAY_SIZE(areas); i++) {
		struct flow_frame on = all(0x808080);
		struct flow_frame off = on;

		memset(&off.led[areas[i][0]], 0, (areas[i][1] - areas[i][0]) * sizeof(off.led[0]));
		start();
		for (uint32_t t = 0; t < 150; t++) {
			(void)give(t * 20, t % 2 == 0 ? &on : &off, true);
		}
		zassert_true(n_held > 0);
		zassert_true(worst_of_all() <= FLOW_FLASH_CHANGES);
	}
}

/* Two arcs in turn: the ring has a constant sum, the arcs do not. */
ZTEST(flow_safety, test_arcs_in_turn)
{
	struct flow_frame a = all(0);
	struct flow_frame b = all(0);

	memset(&a.led[0], 0x60, 16 * sizeof(a.led[0]));
	memset(&b.led[16], 0x60, 16 * sizeof(b.led[0]));
	start();
	for (uint32_t t = 0; t < 200; t++) {
		(void)give(t * 20, (t / 4) % 2 == 0 ? &a : &b, true);
	}
	zassert_true(n_held > 0);
	zassert_true(worst_of_all() <= FLOW_FLASH_CHANGES);
}

/* ---- holding ---- */

ZTEST(flow_safety, test_a_hold_keeps_the_reference_and_ends)
{
	struct flow_frame a = all(0xFF0000);
	struct flow_frame b = all(0x0000FF);
	uint32_t t = 0;
	uint32_t first;

	b.has_ref = false;
	start();
	zassert_equal(give(t, &a, true), FLOW_SAFETY_PASS);
	for (int i = 0; i < 6; i++) {
		t += 20;
		zassert_equal(give(t, i % 2 == 0 ? &b : &a, true), FLOW_SAFETY_PASS);
	}
	/* a shows; the seventh change waits until the first one is a second old */
	first = 20;
	while (give(t += 20, &b, true) == FLOW_SAFETY_HELD) {
		zassert_mem_equal(&s.out, &a, sizeof(a), "frame and reference stay together");
		zassert_true(t < first + 1000);
	}
	zassert_equal(t, first + 1000);
	zassert_mem_equal(&s.out, &b, sizeof(b));
	/* steady light passes at the limit */
	for (int i = 0; i < 100; i++) {
		zassert_equal(give(t += 20, &b, true), FLOW_SAFETY_PASS);
	}
}

/* A device indication always passes, and the flow frames after it pay for its changes (T33). */
ZTEST(flow_safety, test_device_frames_pass)
{
	const struct flow_frame a = all(0xFFFFFF);
	const struct flow_frame b = all(0);
	uint32_t t;

	start();
	for (t = 0; t < 40; t++) {
		zassert_equal(give(t * 20, t % 2 == 0 ? &a : &b, false), FLOW_SAFETY_PASS);
	}
	zassert_mem_equal(&s.out, &b, sizeof(b));
	/* the seven newest changes are kept, so the hold ends when six are left */
	for (; give(t * 20, &a, true) == FLOW_SAFETY_HELD; t++) {
		zassert_true(t < 40 + 50);
	}
	zassert_true(t > 40 + 40);
}

/* The LEDs did not change for longer than 16 bits of time: old changes do not come back. */
ZTEST(flow_safety, test_long_gap)
{
	struct flow_frame a = all(0xFFFFFF);
	struct flow_frame b = all(0);

	start();
	for (uint32_t i = 0; i < 7; i++) {
		(void)give(i * 20, i % 2 == 0 ? &a : &b, true);
	}
	zassert_equal(give(65536U + 100U, &b, true), FLOW_SAFETY_PASS);
}

/* ---- effects through the engine and the compositor (T6, T41) ---- */

static uint32_t play(const char *text, uint32_t seconds)
{
	light_load_text(text, strlen(text), 0);
	start();
	for (uint32_t t = 0; t < seconds * 1000; t += FLOW_TICK_MS) {
		light_at(t);
		(void)give(t, &frame, true);
	}
	zassert_true(worst_of_all() <= FLOW_FLASH_CHANGES, "%u: %s", worst_of_all(), text);
	return n_held;
}

#define FLOW(nodes, wires)                                                                         \
	"{\"schema\":\"lumnal.flow/1\",\"name\":\"t\",\"nodes\":[{\"id\":\"p\",\"type\":\"src."    \
	"push\"},{\"id\":\"m\",\"type\":\"map_colour\",\"params\":{\"rows\":[[\"unknown\","        \
	"\"white\"],[\"success\",\"green\"],[\"failure\",\"red\"]]}}," nodes                       \
	"],\"wires\":[[\"p.state\",\"m.in\"]" wires "]}"
#define FX(type, params)                                                                           \
	FLOW("{\"id\":\"f\",\"type\":\"" type                                                      \
	     "\",\"params\":{\"zone\":\"ring\",\"priority\":1," params "}}",                       \
	     ",[\"m.out\",\"f.colour\"]")
#define TURN(ms)                                                                                   \
	FLOW(                                                                                      \
	    "{\"id\":\"f\",\"type\":\"fx.gradient\",\"params\":{\"zone\":\"ring\",\"priority\":1," \
	    "\"stops\":[\"white\",\"off\",\"red\"],\"turn_ms\":" ms "}}",                          \
	    "")

ZTEST(flow_safety, test_effects)
{
	/* the shortest periods of the format pass */
	zassert_equal(play(FX("fx.blink", "\"on_ms\":180,\"off_ms\":180"), 10), 0);
	zassert_equal(play(FX("fx.pulse", "\"period_ms\":360,\"min_percent\":0"), 10), 0);
	/* one LED that runs around: two changes per turn */
	zassert_equal(play(FX("fx.rotate", "\"turn_ms\":400,\"tail\":1"), 10), 0);
	zassert_true(play(FX("fx.rotate", "\"turn_ms\":300,\"tail\":1"), 10) > 0);
	zassert_true(play(FX("fx.rotate", "\"turn_ms\":100,\"tail\":8"), 10) > 0);
	zassert_equal(play(TURN("2000"), 10), 0);
	zassert_true(play(TURN("300"), 10) > 0);
	/* the blink that the validator cannot refuse: on is longer than off, two priorities */
	zassert_true(
	    play(FLOW("{\"id\":\"f\",\"type\":\"fx.blink\",\"params\":{\"zone\":\"ring\","
		      "\"priority\":1,\"on_ms\":180,\"off_ms\":180}},{\"id\":\"g\",\"type\":"
		      "\"fx.blink\",\"params\":{\"zone\":\"arc_a\",\"priority\":2,\"on_ms\":"
		      "100,\"off_ms\":280}},{\"id\":\"n\",\"type\":\"map_colour\",\"params\":"
		      "{\"rows\":[[\"unknown\",\"red\"]]}}",
		      ",[\"m.out\",\"f.colour\"],[\"p.state\",\"n.in\"],[\"n.out\","
		      "\"g.colour\"]"),
		 10) > 0);
}

/* Pushes that change the state in every tick. */
ZTEST(flow_safety, test_storm_of_pushes)
{
	static const char *const names[] = {"success", "failure", "unknown"};
	const char *text = FX("fx.solid", "\"expiry_ms\":100000");

	light_load_text(text, strlen(text), 0);
	start();
	for (uint32_t t = 0; t < 10000; t += FLOW_TICK_MS) {
		light_state(FLOW_N_SRC_PUSH, names[(t / FLOW_TICK_MS) % 3], t);
		light_at(t);
		(void)give(t, &frame, true);
	}
	zassert_true(n_held > 0);
	zassert_true(worst_of_all() <= FLOW_FLASH_CHANGES);
}

/*
 * Random frames: calm and wild phases, few and many LEDs, all levels. Light that moves in two steps
 * reaches the larger step of the oracle later than the step of the stage. So the oracle can see
 * seven changes in a second, three flashes and a half. A fourth flash needs eight.
 */
ZTEST(flow_safety, test_random_frames)
{
	for (seed = 1; seed <= 40; seed++) {
		struct flow_frame f = all(0);
		uint32_t keep = seed;

		start();
		for (uint32_t t = 0; t < 400; t++) {
			uint32_t wild = (t / 100) % 4;
			uint32_t n = rnd(4) < wild ? rnd(FLOW_LEDS + 1) : 0;
			uint8_t top = (uint8_t)(1U << rnd(8));

			for (uint32_t i = 0; i < n; i++) {
				f.led[rnd(FLOW_LEDS)] =
				    (struct led_rgb){rnd(top + 1U), rnd(top + 1U), rnd(top + 1U)};
			}
			(void)give(t * 20, &f, true);
		}
		zassert_true(n_held > 0);
		zassert_true(worst_of_all() <= FLOW_FLASH_CHANGES + 1, "seed %u: %u", keep,
			     worst_of_all());
		seed = keep;
	}
}

ZTEST_SUITE(flow_safety, NULL, NULL, NULL, NULL, NULL);
