/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The choice of the frame with the real flash stage, the real limiter and a recording driver
 * (plan 30 T8, T16, T28, T33; TC-355, SYS-058).
 */
#include <errno.h>
#include <string.h>

#include "flow_light.h"
#include "frame_mux.h"
#include "led_driver_stub.h"

/* docs/verification/power-budgets.json, with the currents of S1 */
#define DEFAULT_UA 46400U
#define HIGH_UA 396400U
#define NO_LIMIT_UA 4000000U

static struct frame_mux mux;
static struct led_out_ctx out;
static struct led_rgb held[FLOW_LEDS], reference[FLOW_LEDS], sent[FLOW_LEDS];
static uint32_t budget_ua;
static uint32_t now;

static struct frame_mux_device device;
static struct frame_mux_flow flow;
static struct frame_mux_health health;
static bool locked;    /* the flow thread keeps the lock */
static bool alive;     /* the flow thread runs */
static uint32_t reads; /* of the block */

static uint32_t budget(void *user)
{
	ARG_UNUSED(user);
	return budget_ua;
}
static void get_device(void *user, struct frame_mux_device *to)
{
	ARG_UNUSED(user);
	*to = device;
}
static bool get_flow(void *user, struct frame_mux_flow *to)
{
	ARG_UNUSED(user);
	reads++;
	if (!locked) {
		*to = flow;
	}
	return !locked;
}
static void get_health(void *user, struct frame_mux_health *to)
{
	ARG_UNUSED(user);
	*to = health;
}

static const struct frame_mux_config cfg = {&out, get_device, get_flow, get_health, NULL};

static void start(uint32_t budget_now, uint32_t t0)
{
	static const struct led_out_config lcfg = {{14400, 14400, 14400}, 1200, FLOW_LEDS};

	budget_ua = budget_now;
	now = t0;
	device = (struct frame_mux_device){false, false, DP_NONE, 100U};
	memset(&flow, 0, sizeof(flow));
	health = (struct frame_mux_health){1, false};
	locked = false;
	alive = true;
	led_stub_reset();
	zassert_equal(led_out_init(&out, &lcfg, budget, NULL, held, reference, sent), 0);
	zassert_equal(frame_mux_init(&mux, &cfg), 0);
}
static void tick(void)
{
	health.heartbeat += alive ? 1U : 0U;
	frame_mux_step(&mux, now);
	now += FLOW_TICK_MS;
}
static void ticks(uint32_t ms)
{
	for (uint32_t i = 0; i < ms / FLOW_TICK_MS; i++) {
		tick();
	}
}
static void flow_shows(uint32_t rgb, bool with_ref)
{
	memset(&flow, 0, sizeof(flow));
	flow.lit = true;
	flow.frame.has_ref = with_ref;
	for (size_t i = 0; i < FLOW_RING_LEDS; i++) {
		flow.frame.led[i] = (struct led_rgb){rgb >> 16, rgb >> 8, rgb};
		flow.frame.ref[i] = flow.frame.led[i];
	}
}
static void expect(uint32_t ring, uint32_t centre)
{
	for (size_t i = 0; i < FLOW_LEDS; i++) {
		zassert_equal(led_hex(&led_stub.last[i]), i < FLOW_RING_LEDS ? ring : centre,
			      "LED %zu: %06x", i, led_hex(&led_stub.last[i]));
	}
}

ZTEST(flow_mux, test_configuration)
{
	struct frame_mux_config bad;

	for (int i = 0; i < 4; i++) {
		bad = cfg;
		bad.out = i == 0 ? NULL : bad.out;
		bad.device = i == 1 ? NULL : bad.device;
		bad.flow = i == 2 ? NULL : bad.flow;
		bad.health = i == 3 ? NULL : bad.health;
		zassert_equal(frame_mux_init(&mux, &bad), -EINVAL);
	}
}

/* SYS-058: all 64 combinations of the conditions, against a list written by hand. Each one is below
 * a firmware update. */
ZTEST(flow_mux, test_precedence)
{
	static const struct {
		uint32_t ring, centre;
	} want[] = {{0, 0},	   {0xFFFFFF, 0}, {0xFF00FF, 0}, {0xFF6000, 0},
		    {0x00FFFF, 0}, {0x102030, 0}, {0, 0x0D0D0D}};

	for (uint32_t bits = 0; bits < 64; bits++) {
		uint32_t first = 0;

		start(NO_LIMIT_UA, 0);
		if ((bits & 32U) != 0) {
			flow_shows(0x102030, true);
		}
		device.off = (bits & 1U) != 0;
		device.pattern = (bits & 2U) != 0 ? DP_READY : DP_NONE;
		flow.fault = (bits & 4U) != 0;
		flow.src_error = (bits & 8U) != 0;
		flow.src_stale = (bits & 16U) != 0;
		while (first < 6 && (bits & (1U << first)) == 0) {
			first++;
		}
		tick();
		expect(want[first].ring, want[first].centre);
		zassert_equal(mux.rank, FRAME_MUX_OFF + first);
		zassert_false(frame_mux_shows_update(&mux));
		zassert_equal(out.have_reference, (first >= 2 && first <= 5));
		device.update = true;
		tick();
		zassert_equal(mux.rank, FRAME_MUX_UPDATE);
		zassert_equal(led_hex(&led_stub.last[3]), 0xFFFFFF);
		zassert_equal(led_hex(&led_stub.last[0]), 0);
		zassert_true(frame_mux_shows_update(&mux));
	}
}

/* The frames are in the device_pattern suite. The time of a pattern starts when it starts, also
 * when it follows another one. */
ZTEST(flow_mux, test_device_patterns)
{
	start(NO_LIMIT_UA, 0);
	device.pattern = DP_CONNECTING;
	ticks(1000);
	zassert_equal(led_hex(&led_stub.last[7]), 0xFFFFFF, "half a turn");
	device.pattern = DP_NOT_SET_UP;
	tick();
	zassert_equal(led_hex(&led_stub.last[22]), 0);
	zassert_equal(led_hex(&led_stub.last[23]), 0xFFFFFF);
	device.pattern = DP_CONNECTING;
	tick();
	zassert_equal(led_hex(&led_stub.last[23]), 0xFFFFFF, "from the start");
	zassert_equal(led_hex(&led_stub.last[30]), 0xFFFFFF);
	zassert_equal(led_hex(&led_stub.last[7]), 0);
	zassert_equal(mux.held, 0, "a device pattern is never held");
}

/* SYS-015: of each frame, also of a fault; a colour that is on stays on. */
ZTEST(flow_mux, test_the_maximum_brightness)
{
	static const struct {
		uint8_t percent;
		uint32_t flow, fault;
	} want[] = {{100, 0x6432C8, 0xFF00FF}, {50, 0x321964, 0x800080}, {10, 0x0A0514, 0x1A001A}};

	for (size_t i = 0; i < ARRAY_SIZE(want); i++) {
		start(NO_LIMIT_UA, 0);
		device.max_percent = want[i].percent;
		flow_shows(0x6432C8, true);
		tick();
		expect(want[i].flow, 0);
		ticks(5000);
		flow.fault = true;
		tick();
		expect(want[i].fault, 0);
	}
	start(NO_LIMIT_UA, 0);
	device.max_percent = 10;
	flow_shows(0x010101, false);
	tick();
	expect(0x010101, 0);
}

/* Annex section 11: the pulse starts bright when the indication starts. */
ZTEST(flow_mux, test_pulses)
{
	start(NO_LIMIT_UA, 0);
	flow_shows(0x00FF00, true);
	ticks(5000);
	flow.fault = true;
	tick();
	expect(0xFF00FF, 0);
	ticks(1000);
	expect(0x330033, 0); /* half of the period: 20 % of 255 */
}

ZTEST(flow_mux, test_ticks_and_refresh)
{
	uint32_t sends;

	start(NO_LIMIT_UA, 0xFFFFFF00U);
	flow_shows(0x00FF00, true);
	tick();
	sends = led_stub.sends;
	/* a faster loop does not work more often */
	reads = 0;
	for (uint32_t t = 0; t < 19; t++) {
		frame_mux_step(&mux, now - FLOW_TICK_MS + t);
	}
	zassert_equal(reads, 0);
	/* a steady frame goes out once in a second, also over the end of the clock */
	ticks(980);
	zassert_equal(led_stub.sends, sends);
	tick();
	zassert_equal(led_stub.sends, sends + 1);
	ticks(2000);
	zassert_equal(led_stub.sends, sends + 3);
	/* a new reference alone goes out too */
	flow.frame.ref[3].r = 200;
	tick();
	zassert_equal(led_stub.sends, sends + 4);
	zassert_equal(reference[3].r, 200);
	flow.frame.has_ref = false;
	tick();
	zassert_equal(led_stub.sends, sends + 5);
	zassert_false(out.have_reference);
	/* a change of the last LED, and of each channel */
	for (int c = 0; c < 3; c++) {
		((uint8_t *)&flow.frame.led[35])[c] = 1;
		tick();
		zassert_equal(led_stub.sends, sends + 6 + c);
	}
}

/* T28: the green of a flow thread that stopped must not stay. */
ZTEST(flow_mux, test_dead_flow_thread)
{
	start(NO_LIMIT_UA, 0);
	flow_shows(0x00FF00, true);
	ticks(1000);
	/* it stops and keeps the lock */
	locked = true;
	tick();
	tick();
	expect(0x00FF00, 0);
	tick();
	expect(0xFF00FF, 0);
	ticks(400);
	zassert_equal(mux.rank, FRAME_MUX_FAULT);
	locked = false;
	tick();
	zassert_equal(mux.rank, FRAME_MUX_FLOW);
	/* device off works without the lock */
	locked = true;
	device.off = true;
	tick();
	expect(0, 0);
	device.off = false;
	locked = false;
	ticks(1200);
	expect(0x00FF00, 0);
	/* it stops without the lock: 200 ms */
	alive = false;
	ticks(180);
	zassert_equal(mux.rank, FRAME_MUX_FLOW);
	ticks(40);
	zassert_equal(mux.rank, FRAME_MUX_FAULT);
	alive = true;
	tick();
	zassert_equal(mux.rank, FRAME_MUX_FLOW);
	/* a load may take a second, not longer (RV-041 A4) */
	alive = false;
	health.loading = true;
	ticks(980);
	zassert_equal(mux.rank, FRAME_MUX_FLOW);
	ticks(40);
	zassert_equal(mux.rank, FRAME_MUX_FAULT);
}

/* Plan 40 section 4.4: what a firmware on trial sees of the flow thread. */
ZTEST(flow_mux, test_sign_of_life)
{
	start(NO_LIMIT_UA, 0);
	zassert_false(frame_mux_flow_alive(&mux, now), "it has not started");
	tick();
	zassert_true(frame_mux_flow_alive(&mux, now));
	ticks(5000);
	zassert_true(frame_mux_flow_alive(&mux, now));
	alive = false;
	ticks(FRAME_MUX_LOADING_MS - 100U);
	zassert_true(frame_mux_flow_alive(&mux, now));
	ticks(100U);
	zassert_false(frame_mux_flow_alive(&mux, now));
}

/* T33: a source that fails and recovers at 10 Hz. The indication passes, the flow frame waits. */
ZTEST(flow_mux, test_flapping_indication)
{
	uint32_t held_run = 0;
	uint32_t longest = 0;

	start(NO_LIMIT_UA, 0);
	flow_shows(0x00FF00, true);
	for (uint32_t t = 0; t < 250; t++) {
		uint32_t before = mux.held;

		flow.src_error = (t / 5) % 2 == 1;
		tick();
		if (flow.src_error) {
			zassert_equal(mux.held, before);
			zassert_true(led_stub.last[0].r > 0);
		}
		held_run = mux.held > before ? held_run + 1 : 0;
		longest = MAX(longest, held_run);
	}
	zassert_true(mux.held > 0);
	flow.src_error = false;
	for (uint32_t t = 0; mux.safety.out.led[0].r != 0; t++) {
		zassert_true(t <= 50, "the hold ends within a second");
		tick();
	}
	expect(0x00FF00, 0);
}

/* A held frame keeps its own reference: frame and reference stay a pair. */
ZTEST(flow_mux, test_hold_keeps_the_reference)
{
	start(NO_LIMIT_UA, 0);
	for (uint32_t t = 0; t < 60; t++) {
		flow_shows(t % 2 == 0 ? 0x00FF00 : 0x0000FF, true);
		tick();
		zassert_mem_equal(reference, led_stub.last, sizeof(reference));
	}
	zassert_true(mux.held > 0);
}

/* ---- T16: engine, effects, mux and limiter in one line ---- */

#define FLOW(nodes, wires)                                                                         \
	"{\"schema\":\"lumnal.flow/1\",\"name\":\"t\",\"nodes\":[{\"id\":\"p\",\"type\":\"src."    \
	"push\"}," nodes "],\"wires\":[" wires "]}"

static void step_all(void)
{
	light_at(now);
	flow.frame = frame;
	flow.lit = lit;
	tick();
}

/* SW-011 criterion 10: the brightness of a growing arc does not change while it grows. */
ZTEST(flow_mux, test_level_at_both_budgets)
{
	static const char text[] =
	    FLOW("{\"id\":\"f\",\"type\":\"fx.level\",\"params\":{\"priority\":1,\"colour\":"
		 "\"green\"}}",
		 "[\"p.level\",\"f.level\"]");
	static const struct {
		uint32_t budget_ua, green;
	} t[] = {{DEFAULT_UA, 1}, {HIGH_UA, 195}};

	for (size_t i = 0; i < ARRAY_SIZE(t); i++) {
		start(t[i].budget_ua, 0);
		light_load_text(text, strlen(text), 0);
		for (int32_t eighths = 1; eighths <= 8; eighths++) {
			light_number(FLOW_N_SRC_PUSH, 1, eighths * 125, now);
			step_all();
			for (int32_t k = 0; k < 32; k++) {
				zassert_equal(led_hex(&led_stub.last[k]),
					      k < eighths * 4 ? t[i].green << 8 : 0, "%u: LED %d",
					      t[i].budget_ua, k);
			}
			now += 1000;
			health.heartbeat++;
		}
	}
}

/* The depth of a pulse stays with a small budget: the reference is the peak. */
ZTEST(flow_mux, test_pulse_with_a_budget)
{
	start(HIGH_UA, 0);
	flow.fault = true;
	tick();
	expect(0x610061, 0);
	ticks(1000);
	expect(0x130013, 0); /* the scale of the peak is 98/256: 51 becomes 19 */
}

/*
 * What the default USB source leaves of the approved indications: 3.2 mA after the dark current of
 * the LEDs. A ring of two or three colours needs 3.6 mA for the first step, so it is DARK. This
 * test records a limit of the product, not a wish: see the open question in
 * docs/verification/reports/sw-flow-unit-tests.md.
 */
ZTEST(flow_mux, test_indications_on_the_default_source)
{
	start(DEFAULT_UA, 0);
	flow.fault = true;
	tick();
	expect(0, 0);
	flow.fault = false;
	flow.src_error = true;
	tick();
	expect(0x010000, 0); /* orange has become red */
	flow.src_error = false;
	flow.src_stale = true;
	tick();
	expect(0, 0);
	flow.src_stale = false;
	ticks(1200);
	expect(0, 0x040404);
	flow_shows(0x333333, true); /* unknown */
	ticks(1200);
	expect(0, 0);
	flow_shows(0x00FF00, true);
	ticks(1200);
	expect(0x000100, 0);
}

/* SYS-018, SW-024: 8 LEDs with equal gaps, not dark at the current of DEFAULT, at each brightness
 * and with the light off. */
ZTEST(flow_mux, test_an_update_on_the_default_source)
{
	for (uint8_t percent = 10; percent <= 100; percent++) {
		start(DEFAULT_UA, 0);
		device.update = true;
		device.off = true;
		device.max_percent = percent;
		zassert_false(frame_mux_shows_update(&mux), "nothing is sent yet");
		tick();
		zassert_true(frame_mux_shows_update(&mux));
		for (uint32_t i = 0; i < FLOW_LEDS; i++) {
			bool lit = (i < FLOW_RING_LEDS) && ((i % 4U) == 3U);

			zassert_equal(led_hex(&led_stub.last[i]) != 0U, lit, "LED %u, %u %%", i,
				      percent);
		}
		ticks(3000);
		zassert_equal(mux.held, 0);
		device.update = false;
		tick();
		zassert_equal(mux.rank, FRAME_MUX_OFF);
		zassert_false(frame_mux_shows_update(&mux));
	}
}

ZTEST_SUITE(flow_mux, NULL, NULL, NULL, NULL, NULL);
