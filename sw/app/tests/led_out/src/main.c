/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Unit, property and boundary tests of the LED output limiter on native_sim (plan 13 S2, TC-111
 * for SW-011; the chain case is TC-106 (a) and TC-109 (a)). The driver is a recording stub. The
 * oracle in this file is written independently of led_out.c: it uses 64 bit sums and a plain
 * linear search for the largest fitting scale.
 *
 * The values are the owner-approved table of S1 (docs/verification/power-budgets.json): 36 LEDs,
 * 14 400 uA per channel and 1200 uA dark current per LED (12 mA and 1 mA with a 20 % margin),
 * budgets 46 400, 396 400 and 896 400 uA, hue limit 5 degrees.
 */
#include <errno.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "led_driver_stub.h"
#include "led_out.h"
#include "power_cap.h"

#define N_LED 36U
#define I_CH 14400U
#define I_DARK 1200U
#define B_DEFAULT 46400U
#define B_HIGH_LOCKED 396400U
#define B_HIGH 896400U
#define HUE_LIMIT_DEG 5.0
#define SCALE_STEPS 256U

static uint32_t cur_budget;
static struct led_rgb held[STUB_MAX_LED];
static struct led_rgb refbuf[STUB_MAX_LED];
static struct led_rgb outbuf[STUB_MAX_LED];
static struct led_out_ctx o;

static uint32_t budget_cb(void *user)
{
	ARG_UNUSED(user);
	return cur_budget;
}

static struct led_out_config config(uint16_t n, uint32_t i_dark)
{
	return (struct led_out_config){.i_ch_ua = {I_CH, I_CH, I_CH}, .i_dark_ua = i_dark, .n_led = n};
}

static void setup(uint16_t n, uint32_t i_dark, uint32_t budget)
{
	struct led_out_config c = config(n, i_dark);

	led_stub_reset();
	(void)memset(held, 0, sizeof(held));
	(void)memset(refbuf, 0, sizeof(refbuf));
	(void)memset(outbuf, 0, sizeof(outbuf));
	cur_budget = budget;
	zassert_equal(led_out_init(&o, &c, budget_cb, NULL, held, refbuf, outbuf), 0, "init");
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	setup(N_LED, I_DARK, B_DEFAULT);
}

ZTEST_SUITE(led_out, NULL, NULL, before, NULL, NULL);

/* ---- oracle, independent of led_out.c ---- */

static uint64_t o_sum(const struct led_rgb *f, uint16_t n)
{
	uint64_t s = 0U;

	for (uint16_t i = 0U; i < n; i++) {
		s += (uint64_t)f[i].r * I_CH + (uint64_t)f[i].g * I_CH + (uint64_t)f[i].b * I_CH;
	}
	return s;
}

static uint64_t o_est(const struct led_rgb *f, uint16_t n)
{
	return (o_sum(f, n) + 254U) / 255U;
}

static uint64_t o_avail(uint32_t budget, uint16_t n, uint32_t i_dark)
{
	uint64_t dark = (uint64_t)n * i_dark;

	return (budget > dark) ? (budget - dark) : 0U;
}

static bool o_lit(const struct led_rgb *f, uint16_t n)
{
	for (uint16_t i = 0U; i < n; i++) {
		if ((f[i].r | f[i].g | f[i].b) != 0U) {
			return true;
		}
	}
	return false;
}

static void o_scale(const struct led_rgb *in, struct led_rgb *out, uint16_t n, uint32_t s)
{
	for (uint16_t i = 0U; i < n; i++) {
		out[i].r = (uint8_t)(((uint32_t)in[i].r * s) / SCALE_STEPS);
		out[i].g = (uint8_t)(((uint32_t)in[i].g * s) / SCALE_STEPS);
		out[i].b = (uint8_t)(((uint32_t)in[i].b * s) / SCALE_STEPS);
	}
}

/* The largest scale 0..256 whose scaled frame fits avail, by a linear search from the top. */
static uint32_t o_largest_scale(const struct led_rgb *in, uint16_t n, uint64_t avail)
{
	struct led_rgb tmp[STUB_MAX_LED];

	for (uint32_t s = SCALE_STEPS; s > 0U; s--) {
		o_scale(in, tmp, n, s);
		if (o_est(tmp, n) <= avail) {
			return s;
		}
	}
	return 0U;
}

/*
 * Checks one submit against the oracle. Returns 0 when everything holds, or a positive code of the
 * first violated property. `brute` also checks the largest-fit rule against the linear search.
 */
static int check_submit(const struct led_rgb *req, uint16_t n, uint32_t budget, uint32_t i_dark,
			enum led_out_result res, bool brute)
{
	const struct led_rgb *sent = led_stub.last;
	uint64_t avail = o_avail(budget, n, i_dark);
	bool lit = o_lit(req, n);
	bool sent_lit = o_lit(sent, n);
	bool same = (memcmp(sent, req, (size_t)n * sizeof(struct led_rgb)) == 0);

	if (o_est(sent, n) > avail) {
		return 1; /* (a) the bound */
	}
	if (o_est(req, n) <= avail) {
		if (!same || (res != LED_OUT_SENT)) {
			return 2; /* (c) a frame that fits is sent unchanged */
		}
		return 0;
	}
	if (same) {
		return 3; /* did not fit but went out unchanged */
	}
	for (uint16_t i = 0U; i < n; i++) {
		if ((sent[i].r > req[i].r) || (sent[i].g > req[i].g) || (sent[i].b > req[i].b)) {
			return 4; /* (e) no channel rises */
		}
	}
	if ((lit && !sent_lit) != (res == LED_OUT_NO_BUDGET)) {
		return 5; /* (f) NO_BUDGET exactly when a lit request goes out dark */
	}
	if (sent_lit && (res != LED_OUT_LIMITED)) {
		return 6;
	}
	if (brute) {
		struct led_rgb want[STUB_MAX_LED];
		uint32_t s = o_largest_scale(req, n, avail);

		o_scale(req, want, n, s);
		if (memcmp(sent, want, (size_t)n * sizeof(struct led_rgb)) != 0) {
			return 7; /* (e) one scale, the largest that fits, floor rounding */
		}
	}
	return 0;
}

/* ---- (a) one LED, every value of every channel, at a stepped range of budgets ---- */

static const uint32_t one_led_budgets[] = {
	0U,     1200U,  1201U,  1202U,  1700U,  2000U,  5000U,  10000U, 14400U, 15600U,
	20000U, 30000U, 43199U + 1200U, 43200U + 1200U, 43201U + 1200U, B_DEFAULT,
};

/* TC-111 (a), (c), (e), (f): all 16.7 million frames of one LED at each budget. */
ZTEST(led_out, test_tc111_a_one_led_every_value_every_channel)
{
	uint32_t violations = 0U;
	uint32_t first_code = 0U;
	uint32_t idx = 0U;

	for (size_t b = 0U; b < ARRAY_SIZE(one_led_budgets); b++) {
		setup(1U, I_DARK, one_led_budgets[b]);
		for (uint32_t r = 0U; r < 256U; r++) {
			for (uint32_t g = 0U; g < 256U; g++) {
				for (uint32_t bl = 0U; bl < 256U; bl++) {
					struct led_rgb f = {(uint8_t)r, (uint8_t)g, (uint8_t)bl};
					enum led_out_result res = led_out_submit(&o, &f);
					bool brute = ((idx++ % 61U) == 0U);
					int code = check_submit(&f, 1U, one_led_budgets[b], I_DARK, res,
								brute);

					if (code != 0) {
						violations++;
						if (first_code == 0U) {
							first_code = (uint32_t)code;
							TC_PRINT("first violation: budget %u frame %u %u %u code %d\n",
								 one_led_budgets[b], r, g, bl, code);
						}
					}
				}
			}
		}
	}
	zassert_equal(violations, 0U, "violations, first code %u", first_code);
}

/* ---- (a) coarse multi-LED grid ---- */

static const uint32_t grid_budgets[] = {
	0U, 3600U, 3601U, 4000U, 8000U, 20000U, 50000U, 100000U, 130000U, 200000U,
};

/* TC-111 (a): three LEDs, values 0, 1, 127 and 255 per channel (64 colours per LED). */
ZTEST(led_out, test_tc111_a_coarse_multi_led_grid)
{
	static const uint8_t v[] = {0U, 1U, 127U, 255U};
	uint32_t violations = 0U;

	for (size_t b = 0U; b < ARRAY_SIZE(grid_budgets); b++) {
		setup(3U, I_DARK, grid_budgets[b]);
		for (uint32_t c0 = 0U; c0 < 64U; c0++) {
			for (uint32_t c1 = 0U; c1 < 64U; c1++) {
				for (uint32_t c2 = 0U; c2 < 64U; c2++) {
					uint32_t code_of[3] = {c0, c1, c2};
					struct led_rgb f[3];
					enum led_out_result res;

					for (size_t i = 0U; i < 3U; i++) {
						f[i].r = v[code_of[i] & 3U];
						f[i].g = v[(code_of[i] >> 2) & 3U];
						f[i].b = v[(code_of[i] >> 4) & 3U];
					}
					res = led_out_submit(&o, f);
					if (check_submit(f, 3U, grid_budgets[b], I_DARK, res, true) != 0) {
						violations++;
					}
				}
			}
		}
	}
	zassert_equal(violations, 0U, "violations");
}

/* ---- (b) edge frames and random frames ---- */

static const uint32_t ring_budgets[] = {
	0U,      43199U,  43200U,  43201U,  44400U,  46400U,  50000U,  100000U, 200000U,
	396400U, 600000U, 896400U, 1500000U, 3000000U,
};

static void fill(struct led_rgb *f, uint8_t r, uint8_t g, uint8_t b)
{
	for (size_t i = 0U; i < N_LED; i++) {
		f[i] = (struct led_rgb){r, g, b};
	}
}

/* TC-111 (b): the named edge frames at every budget. */
ZTEST(led_out, test_tc111_b_edge_frames)
{
	struct led_rgb f[N_LED];
	uint32_t violations = 0U;

	for (size_t b = 0U; b < ARRAY_SIZE(ring_budgets); b++) {
		setup(N_LED, I_DARK, ring_budgets[b]);
		for (int kind = 0; kind < 12; kind++) {
			enum led_out_result res;

			(void)memset(f, 0, sizeof(f));
			switch (kind) {
			case 0: /* all dark */
				break;
			case 1: /* one LED at white */
				f[0] = (struct led_rgb){255U, 255U, 255U};
				break;
			case 2: /* one LED at white, the last */
				f[N_LED - 1U] = (struct led_rgb){255U, 255U, 255U};
				break;
			case 3: /* all white */
				fill(f, 255U, 255U, 255U);
				break;
			case 4: /* all red */
				fill(f, 255U, 0U, 0U);
				break;
			case 5: /* all green */
				fill(f, 0U, 255U, 0U);
				break;
			case 6: /* all blue */
				fill(f, 0U, 0U, 255U);
				break;
			case 7: /* alternating white and dark */
				for (size_t i = 0U; i < N_LED; i += 2U) {
					f[i] = (struct led_rgb){255U, 255U, 255U};
				}
				break;
			case 8: /* alternating red and blue */
				for (size_t i = 0U; i < N_LED; i++) {
					f[i] = (i % 2U == 0U) ? (struct led_rgb){255U, 0U, 0U}
							      : (struct led_rgb){0U, 0U, 255U};
				}
				break;
			case 9: /* the smallest lit value everywhere */
				fill(f, 1U, 1U, 1U);
				break;
			case 10: /* the status palette amber */
				fill(f, 255U, 165U, 0U);
				break;
			default: /* one channel of one LED at 1 */
				f[17] = (struct led_rgb){0U, 1U, 0U};
				break;
			}
			res = led_out_submit(&o, f);
			if (check_submit(f, N_LED, ring_budgets[b], I_DARK, res, true) != 0) {
				violations++;
				TC_PRINT("edge frame %d budget %u violates\n", kind, ring_budgets[b]);
			}
		}
	}
	zassert_equal(violations, 0U, "violations");
}

static uint32_t rng_state = 0x1234ABCDU;

static uint32_t rng(void)
{
	rng_state ^= rng_state << 13;
	rng_state ^= rng_state >> 17;
	rng_state ^= rng_state << 5;
	return rng_state;
}

#define RANDOM_FRAMES 10000000U

/* TC-111 (b), (c), (d): 10 million random frames, fixed seed, a random budget of the stepped
 * range for each; every 4096th frame is also checked against the linear search for the scale,
 * every 16th is sent a second time. */
ZTEST(led_out, test_tc111_b_ten_million_random_frames)
{
	struct led_rgb f[N_LED];
	uint32_t violations = 0U;
	uint32_t limited = 0U;
	uint32_t no_budget = 0U;
	uint32_t unchanged = 0U;

	rng_state = 0x1234ABCDU;
	setup(N_LED, I_DARK, B_DEFAULT);
	for (uint32_t k = 0U; k < RANDOM_FRAMES; k++) {
		uint32_t budget = ring_budgets[rng() % ARRAY_SIZE(ring_budgets)];
		uint32_t density = rng() & 7U;
		uint32_t maxv = (rng() & 1U) ? 255U : ((rng() % 255U) + 1U);
		enum led_out_result res;

		cur_budget = budget;
		for (size_t i = 0U; i < N_LED; i++) {
			uint32_t w = rng();

			f[i].r = ((w & 7U) <= density) ? (uint8_t)((w >> 8) % (maxv + 1U)) : 0U;
			f[i].g = (((w >> 3) & 7U) <= density) ? (uint8_t)((w >> 16) % (maxv + 1U)) : 0U;
			f[i].b = (((w >> 6) & 7U) <= density) ? (uint8_t)((w >> 24) % (maxv + 1U)) : 0U;
		}
		res = led_out_submit(&o, f);
		if (check_submit(f, N_LED, budget, I_DARK, res, ((k & 4095U) == 0U)) != 0) {
			violations++;
		}
		limited += (res == LED_OUT_LIMITED) ? 1U : 0U;
		no_budget += (res == LED_OUT_NO_BUDGET) ? 1U : 0U;
		unchanged += (res == LED_OUT_SENT) ? 1U : 0U;
		if ((k & 15U) == 0U) {
			/* (d) a second pass over a sent frame changes nothing */
			struct led_rgb sent[N_LED];

			(void)memcpy(sent, led_stub.last, sizeof(sent));
			res = led_out_submit(&o, sent);
			if ((memcmp(led_stub.last, sent, sizeof(sent)) != 0) ||
			    ((res != LED_OUT_SENT) && o_lit(sent, N_LED))) {
				violations++;
			}
		}
	}
	TC_PRINT("random frames %u: unchanged %u, limited %u, no budget %u\n", RANDOM_FRAMES,
		 unchanged, limited, no_budget);
	zassert_equal(violations, 0U, "violations");
	zassert_true(limited > 100000U, "the property test exercises the limiter");
	zassert_true(no_budget > 1000U, "and the no-budget path");
	zassert_true(unchanged > 100000U, "and the fits-unchanged path");
}

/* ---- boundaries of the fit test, exact figures ---- */

/* TC-111 (c): the fit boundary: est == avail is sent unchanged, est == avail + 1 is limited. */
ZTEST(led_out, test_tc111_c_fit_boundary_is_inclusive)
{
	struct led_rgb f = {255U, 255U, 255U}; /* one LED: sum 255 x 43200, est 43200 uA */
	enum led_out_result res;

	setup(1U, 0U, 43200U);
	res = led_out_submit(&o, &f);
	zassert_equal(res, LED_OUT_SENT, "est == avail fits");
	setup(1U, 0U, 43199U);
	res = led_out_submit(&o, &f);
	zassert_equal(res, LED_OUT_LIMITED, "est == avail + 1 does not fit");
	/* the estimate is rounded up: 1 of 255 in one channel is 14400/255 = 56.47 uA, so 57 uA */
	f = (struct led_rgb){1U, 0U, 0U};
	setup(1U, 0U, 56U);
	res = led_out_submit(&o, &f);
	zassert_equal(res, LED_OUT_NO_BUDGET, "57 uA estimate does not fit 56 uA");
	setup(1U, 0U, 57U);
	res = led_out_submit(&o, &f);
	zassert_equal(res, LED_OUT_SENT, "57 uA fits 57 uA");
}

/* TC-111 (e): the scale is the largest that fits, floor rounding, one scale for all channels. */
ZTEST(led_out, test_tc111_e_scale_is_the_largest_that_fits)
{
	struct led_rgb f[N_LED];

	/* S1 table, DEFAULT: solid white gives scale 1 and every channel floors to 0 */
	setup(N_LED, I_DARK, B_DEFAULT);
	fill(f, 255U, 255U, 255U);
	zassert_equal(led_out_submit(&o, f), LED_OUT_NO_BUDGET, "white at DEFAULT is dark");
	/* HIGH_LOCKED: solid white, S1 reports scale 58 (max channel 57) */
	setup(N_LED, I_DARK, B_HIGH_LOCKED);
	zassert_equal(led_out_submit(&o, f), LED_OUT_LIMITED, "white at HIGH_LOCKED");
	zassert_equal(led_stub.last[0].r, 57U, "max channel 57 as in S1");
	zassert_equal(led_stub.last[35].b, 57U, "every channel");
	/* HIGH: solid white 140 / max channel 139 */
	setup(N_LED, I_DARK, B_HIGH);
	zassert_equal(led_out_submit(&o, f), LED_OUT_LIMITED, "white at HIGH");
	zassert_equal(led_stub.last[0].g, 139U, "max channel 139 as in S1");
	/* solid single colour at HIGH is not limited */
	fill(f, 255U, 0U, 0U);
	zassert_equal(led_out_submit(&o, f), LED_OUT_SENT, "red at HIGH");
}

/* ---- (f) no budget ---- */

ZTEST(led_out, test_tc111_f_no_budget_cases)
{
	struct led_rgb lit[N_LED];
	struct led_rgb dark[N_LED] = {0};

	fill(lit, 0U, 0U, 1U);
	/* avail zero or below: all dark, NO_BUDGET for a lit request, SENT for a dark one */
	setup(N_LED, I_DARK, N_LED * I_DARK);
	zassert_equal(led_out_submit(&o, lit), LED_OUT_NO_BUDGET, "avail == 0");
	zassert_false(o_lit(led_stub.last, N_LED), "all dark");
	zassert_equal(led_out_submit(&o, dark), LED_OUT_SENT, "a dark request is never refused");
	setup(N_LED, I_DARK, 100U);
	zassert_equal(led_out_submit(&o, lit), LED_OUT_NO_BUDGET, "budget below the dark current");
	zassert_false(o_lit(led_stub.last, N_LED), "all dark");
	/* a lit request that floors to all dark with avail above zero */
	setup(N_LED, I_DARK, B_DEFAULT);
	fill(lit, 255U, 255U, 255U);
	zassert_equal(led_out_submit(&o, lit), LED_OUT_NO_BUDGET, "floors to all dark");
	zassert_false(o_lit(led_stub.last, N_LED), "sends all dark");
	zassert_true(led_stub.sends >= 2U, "the dark frame was sent");
}

/* ---- (g) cap change re-sends the held request ---- */

ZTEST(led_out, test_tc111_g_cap_change_resends_the_held_request)
{
	struct led_rgb f[N_LED];
	struct led_rgb want[N_LED];
	uint32_t sends;

	fill(f, 255U, 0U, 0U);
	setup(N_LED, I_DARK, B_HIGH_LOCKED);
	led_out_submit(&o, f);
	sends = led_stub.sends;
	led_out_poll(&o);
	zassert_equal(led_stub.sends, sends, "no change, no re-send");
	zassert_true(led_out_settled(&o));
	cur_budget = B_DEFAULT;
	zassert_false(led_out_settled(&o), "the LEDs still have the old current");
	led_out_poll(&o);
	zassert_true(led_out_settled(&o));
	zassert_equal(led_stub.sends, sends + 1U, "re-sent after the cap fell");
	o_scale(f, want, N_LED, o_largest_scale(f, N_LED, o_avail(B_DEFAULT, N_LED, I_DARK)));
	zassert_mem_equal(led_stub.last, want, sizeof(want), "limited to the new budget");
	led_out_poll(&o);
	zassert_equal(led_stub.sends, sends + 1U, "once");
	cur_budget = B_HIGH;
	led_out_poll(&o);
	zassert_equal(led_stub.sends, sends + 2U, "re-sent after the cap rose");
	zassert_mem_equal(led_stub.last, f, sizeof(f), "at HIGH the request fits and goes unchanged");
}

ZTEST(led_out, test_tc111_g_poll_without_a_request_sends_nothing)
{
	uint32_t sends = led_stub.sends;

	cur_budget = B_HIGH;
	led_out_poll(&o);
	zassert_equal(led_stub.sends, sends, "no request: nothing to re-send");
	zassert_false(led_out_settled(&o));
	/* but the budget of the first request is the budget now in force */
	{
		struct led_rgb f[N_LED];

		fill(f, 255U, 0U, 0U);
		led_out_submit(&o, f);
		sends = led_stub.sends;
		led_out_poll(&o);
		zassert_equal(led_stub.sends, sends, "submit took the budget of the moment");
	}
}

/* ---- (h) first frame dark ---- */

ZTEST(led_out, test_tc111_h_first_frame_is_dark)
{
	struct led_rgb f[N_LED];

	fill(f, 255U, 255U, 255U);
	setup(N_LED, I_DARK, B_HIGH);
	zassert_equal(led_stub.sends, 1U, "init sent one frame");
	zassert_equal(led_stub.first_n, N_LED, "all LEDs");
	for (size_t i = 0U; i < N_LED; i++) {
		struct led_rgb d = led_stub.first[i];

		zassert_equal(d.r | d.g | d.b, 0U, "LED %u dark", (unsigned int)i);
	}
	led_out_submit(&o, f);
	zassert_equal(led_stub.sends, 2U, "the request is the second frame");
	for (size_t i = 0U; i < N_LED; i++) {
		struct led_rgb d = led_stub.first[i];

		zassert_equal(d.r | d.g | d.b, 0U, "and the first stays dark");
	}
}

/* ---- (i) the 32 bit bound ---- */

ZTEST(led_out, test_tc111_i_init_asserts_the_32_bit_bound)
{
	struct led_out_config c = config(N_LED, I_DARK);

	zassert_equal(led_out_init(&o, &c, budget_cb, NULL, held, refbuf, outbuf), 0, "S1 values");
	/* 255 x 36 x 3 x 155 954 = 4 294 973 160 passes 32 bits (4 294 967 295) */
	c.i_ch_ua[0] = 155954U;
	c.i_ch_ua[1] = 155954U;
	c.i_ch_ua[2] = 155954U;
	zassert_equal(led_out_init(&o, &c, budget_cb, NULL, held, refbuf, outbuf), -EINVAL,
		      "sum would pass 32 bits");
	c.i_ch_ua[0] = 155953U;
	c.i_ch_ua[1] = 155953U;
	c.i_ch_ua[2] = 155953U;
	zassert_equal(led_out_init(&o, &c, budget_cb, NULL, held, refbuf, outbuf), 0,
		      "the largest value that fits");
	c = config(N_LED, I_DARK);
	c.n_led = 65535U;
	c.i_ch_ua[0] = 1U;
	c.i_ch_ua[1] = 1U;
	c.i_ch_ua[2] = 1U;
	c.i_dark_ua = 65538U; /* 65535 x 65538 passes 32 bits */
	zassert_equal(led_out_init(&o, &c, budget_cb, NULL, held, refbuf, outbuf), -EINVAL,
		      "dark current of all LEDs would pass 32 bits");
	c = config(0U, I_DARK);
	zassert_equal(led_out_init(&o, &c, budget_cb, NULL, held, refbuf, outbuf), -EINVAL, "no LED");
	c = config(N_LED, I_DARK);
	zassert_equal(led_out_init(NULL, &c, budget_cb, NULL, held, refbuf, outbuf), -EINVAL, "o");
	zassert_equal(led_out_init(&o, NULL, budget_cb, NULL, held, refbuf, outbuf), -EINVAL, "cfg");
	zassert_equal(led_out_init(&o, &c, NULL, NULL, held, refbuf, outbuf), -EINVAL, "budget fn");
	zassert_equal(led_out_init(&o, &c, budget_cb, NULL, NULL, refbuf, outbuf), -EINVAL, "held");
	zassert_equal(led_out_init(&o, &c, budget_cb, NULL, held, NULL, outbuf), -EINVAL, "reference");
	zassert_equal(led_out_init(&o, &c, budget_cb, NULL, held, refbuf, NULL), -EINVAL, "out");
}

/* ---- (j) reference frame ---- */

/* TC-111 (j): with a reference the scale is constant over a growing arc. */
ZTEST(led_out, test_tc111_j_reference_keeps_the_scale_over_a_growing_arc)
{
	struct led_rgb full[N_LED];
	struct led_rgb f[N_LED];
	uint8_t first_value = 0U;

	fill(full, 255U, 0U, 0U);
	setup(N_LED, I_DARK, B_HIGH_LOCKED);
	led_out_set_reference(&o, full);
	for (size_t k = 1U; k <= N_LED; k++) {
		(void)memset(f, 0, sizeof(f));
		for (size_t i = 0U; i < k; i++) {
			f[i] = (struct led_rgb){255U, 0U, 0U};
		}
		(void)led_out_submit(&o, f);
		zassert_true(o_est(led_stub.last, N_LED) <= o_avail(B_HIGH_LOCKED, N_LED, I_DARK),
			     "the bound holds for arc %u", (unsigned int)k);
		if (k == 1U) {
			first_value = led_stub.last[0].r;
		}
		zassert_equal(led_stub.last[0].r, first_value, "scale constant at arc %u",
			      (unsigned int)k);
	}
	zassert_true(first_value < 255U, "the full frame needed limiting");
	/* without the reference the first LED of a short arc is not limited */
	led_out_set_reference(&o, NULL);
	(void)memset(f, 0, sizeof(f));
	f[0] = (struct led_rgb){255U, 0U, 0U};
	zassert_equal(led_out_submit(&o, f), LED_OUT_SENT, "per-frame scale again");
	zassert_equal(led_stub.last[0].r, 255U, "one LED at full");
}

/* TC-111 (j): a pulse of a frame that does not fit has a constant scale, not a flat top. */
ZTEST(led_out, test_tc111_j_reference_keeps_the_scale_over_a_pulse)
{
	struct led_rgb full[N_LED];
	struct led_rgb f[N_LED];
	uint32_t s;

	fill(full, 255U, 255U, 255U);
	s = o_largest_scale(full, N_LED, o_avail(B_HIGH_LOCKED, N_LED, I_DARK));
	setup(N_LED, I_DARK, B_HIGH_LOCKED);
	led_out_set_reference(&o, full);
	for (int a = 255; a >= 5; a -= 10) {
		uint32_t want = ((uint32_t)a * s) / SCALE_STEPS;

		fill(f, (uint8_t)a, (uint8_t)a, (uint8_t)a);
		(void)led_out_submit(&o, f);
		zassert_equal(led_stub.last[7].g, want, "amplitude %d", a);
	}
}

/* TC-111 (j): a reference that fits and a frame that does not: the frame's scale counts. */
ZTEST(led_out, test_tc111_j_reference_that_fits_does_not_raise_a_frame_that_does_not)
{
	struct led_rgb small[N_LED] = {0};
	struct led_rgb big[N_LED];

	big[0] = (struct led_rgb){0U, 0U, 0U};
	fill(big, 255U, 255U, 255U);
	small[0] = (struct led_rgb){255U, 0U, 0U};
	setup(N_LED, I_DARK, B_HIGH_LOCKED);
	led_out_set_reference(&o, small);
	zassert_equal(led_out_submit(&o, big), LED_OUT_LIMITED, "limited by its own estimate");
	zassert_true(o_est(led_stub.last, N_LED) <= o_avail(B_HIGH_LOCKED, N_LED, I_DARK), "bound");
}

/* TC-111 (j): a reference that does not fit leaves a frame that fits scaled (the arc case),
 * and a dark frame is still sent as it is. */
ZTEST(led_out, test_tc111_j_reference_that_does_not_fit_scales_a_small_frame)
{
	struct led_rgb full[N_LED];
	struct led_rgb one[N_LED] = {0};
	struct led_rgb dark[N_LED] = {0};

	fill(full, 255U, 0U, 0U);
	one[0] = (struct led_rgb){255U, 0U, 0U};
	setup(N_LED, I_DARK, B_HIGH_LOCKED);
	led_out_set_reference(&o, full);
	zassert_equal(led_out_submit(&o, one), LED_OUT_LIMITED, "limited though it fits alone");
	zassert_equal(led_out_submit(&o, dark), LED_OUT_SENT, "a dark frame stays dark");
}

/* TC-111 (j): a cap change re-sends with the reference in force. */
ZTEST(led_out, test_tc111_j_resend_uses_the_reference)
{
	struct led_rgb full[N_LED];
	struct led_rgb one[N_LED] = {0};

	fill(full, 255U, 0U, 0U);
	one[0] = (struct led_rgb){255U, 0U, 0U};
	setup(N_LED, I_DARK, B_HIGH);
	led_out_set_reference(&o, full);
	zassert_equal(led_out_submit(&o, one), LED_OUT_SENT, "at HIGH everything fits");
	cur_budget = B_HIGH_LOCKED;
	led_out_poll(&o);
	zassert_true(led_stub.last[0].r < 255U, "scaled by the reference after the cap fell");
}

/* ---- (k) hue error of the status palette ---- */

static bool hue_of(const struct led_rgb *c, double *hue)
{
	double r = c->r / 255.0;
	double g = c->g / 255.0;
	double b = c->b / 255.0;
	double mx = MAX(r, MAX(g, b));
	double mn = MIN(r, MIN(g, b));
	double d = mx - mn;
	double h;

	if (d == 0.0) {
		return false;
	}
	if (mx == r) {
		h = (g - b) / d;
		if (h < 0.0) {
			h += 6.0;
		}
	} else if (mx == g) {
		h = ((b - r) / d) + 2.0;
	} else {
		h = ((r - g) / d) + 4.0;
	}
	*hue = h * 60.0;
	return true;
}

struct swatch {
	const char *name;
	struct led_rgb rgb;
};

static const struct swatch palette[] = {
	{"red", {255U, 0U, 0U}},   {"green", {0U, 255U, 0U}},      {"blue", {0U, 0U, 255U}},
	{"amber", {255U, 165U, 0U}}, {"pink", {255U, 105U, 180U}}, {"white", {255U, 255U, 255U}},
};

/* Result of one solid frame: 0 ok, 1 dark, 2 hue error above the limit, 3 white not grey. */
static int palette_check(const struct led_rgb *rgb, uint32_t budget, uint32_t i_dark, double *err)
{
	struct led_rgb f[N_LED];
	double h0;
	double h1;

	setup(N_LED, i_dark, budget);
	fill(f, rgb->r, rgb->g, rgb->b);
	(void)led_out_submit(&o, f);
	*err = 0.0;
	if (!o_lit(led_stub.last, N_LED)) {
		return 1;
	}
	if (!hue_of(rgb, &h0)) {
		const struct led_rgb *s = &led_stub.last[0];

		return ((s->r == s->g) && (s->g == s->b)) ? 0 : 3;
	}
	if (!hue_of(&led_stub.last[0], &h1)) {
		return 2;
	}
	*err = h0 > h1 ? h0 - h1 : h1 - h0;
	if (*err > 180.0) {
		*err = 360.0 - *err;
	}
	return (*err > HUE_LIMIT_DEG) ? 2 : 0;
}

/* TC-111 (k): the hue error of the status palette at each budget of the S1 table. */
ZTEST(led_out, test_tc111_k_hue_error_report_of_the_status_palette)
{
	static const uint32_t budgets[] = {B_DEFAULT, B_HIGH_LOCKED, B_HIGH};
	static const char *const names[] = {"DEFAULT", "HIGH_LOCKED", "HIGH"};
	int fails[3] = {0};

	for (size_t b = 0U; b < ARRAY_SIZE(budgets); b++) {
		for (size_t p = 0U; p < ARRAY_SIZE(palette); p++) {
			double err;
			int rc = palette_check(&palette[p].rgb, budgets[b], I_DARK, &err);

			TC_PRINT("%-11s %-6s sent %3u %3u %3u hue error %5.2f deg %s\n", names[b],
				 palette[p].name, led_stub.last[0].r, led_stub.last[0].g,
				 led_stub.last[0].b, err,
				 rc == 0 ? "ok" : (rc == 1 ? "DARK" : "FAILS"));
			if (rc != 0) {
				fails[b]++;
			}
		}
	}
	/* HIGH_LOCKED and HIGH: the whole palette is inside the limit. */
	zassert_equal(fails[1], 0, "HIGH_LOCKED palette");
	zassert_equal(fails[2], 0, "HIGH palette");
	/* DEFAULT with the S1 dark current is at the tripwire: the report says so; this assertion
	 * pins the outcome (amber, pink and white dark, the primaries at 1 of 255, S1 section 3). */
	{
		double err;

		zassert_equal(palette_check(&palette[0].rgb, B_DEFAULT, I_DARK, &err), 0, "red");
		zassert_equal(led_stub.last[0].r, 1U, "red at 1 of 255");
		zassert_equal(palette_check(&palette[3].rgb, B_DEFAULT, I_DARK, &err), 1, "amber dark");
		zassert_equal(palette_check(&palette[5].rgb, B_DEFAULT, I_DARK, &err), 1, "white dark");
	}
	zassert_true(fails[0] >= 1, "the default ring cannot show every colour at this dark current");
}

static uint32_t dark_with_margin(uint32_t d_ua)
{
	return ((d_ua * 1200U) + 999U) / 1000U; /* 20 % margin, rounded up, as in S1 */
}

/* First dark current per LED (before the margin) at which the colour fails at the budget. */
static int first_failing_dark(const struct led_rgb *rgb, uint32_t budget)
{
	for (uint32_t d = 0U; d <= 1500U; d++) {
		double err;

		if (palette_check(rgb, budget, dark_with_margin(d), &err) != 0) {
			return (int)d;
		}
	}
	return -1;
}

/* TC-111 (k): the tripwire of the S1 report (462 uA for amber, 1027 uA for the primaries at
 * DEFAULT with 20 % margin; none up to 1500 uA at HIGH_LOCKED and HIGH) is reproduced by the
 * firmware module. S1 used amber (255, 160, 0). */
ZTEST(led_out, test_tc111_k_tripwire_equals_the_s1_report)
{
	const struct led_rgb amber_s1 = {255U, 160U, 0U};

	zassert_equal(first_failing_dark(&amber_s1, B_DEFAULT), 462, "amber, DEFAULT");
	zassert_equal(first_failing_dark(&palette[0].rgb, B_DEFAULT), 1027, "red");
	zassert_equal(first_failing_dark(&palette[1].rgb, B_DEFAULT), 1027, "green");
	zassert_equal(first_failing_dark(&palette[2].rgb, B_DEFAULT), 1027, "blue");
	zassert_equal(first_failing_dark(&amber_s1, B_HIGH_LOCKED), -1, "amber, HIGH_LOCKED");
	zassert_equal(first_failing_dark(&palette[0].rgb, B_HIGH), -1, "red, HIGH");
}

/* ---- the chain of SW-006 and SW-009: edge at the pin to the frame at the lower cap ---- */

static struct power_cap_ctx pc;

static void pc_save(void *u, const struct power_cap_store *s)
{
	ARG_UNUSED(u);
	ARG_UNUSED(s);
}

static void pc_changed(void *u, enum power_level l, uint32_t b)
{
	ARG_UNUSED(u);
	ARG_UNUSED(l);
	ARG_UNUSED(b);
}

static void pc_wdt(void *u)
{
	ARG_UNUSED(u);
}

static uint32_t pc_budget(void *u)
{
	ARG_UNUSED(u);
	return power_cap_budget_ua(&pc);
}

/*
 * One scenario: the loop runs a pass every `spacing` ms from `phase`; each pass is led_out_poll,
 * then power_cap_service (the order of the glue). The level is HIGH_LOCKED and a lit frame is held.
 * The edge occurs at the pin at t_edge; the interrupt latches it `latch` ms later. Returns the
 * time from the edge to the first frame at the lower cap, or UINT32_MAX.
 */
static uint32_t chain_time(enum power_edge edge, uint32_t spacing, uint32_t phase, uint32_t latch)
{
	struct power_cap_config c = {.read_period_ms = 100U,
				     .stable_reads = 6U,
				     .reaction_ms = 100U,
				     .latch_ms = 1U,
				     .frame_ms = 50U,
				     .backoff_s = 60U,
				     .event_max = 3U,
				     .event_window_s = 600U,
				     .budget_ua = {B_DEFAULT, B_HIGH_LOCKED, B_HIGH}};
	struct power_cap_ops ops = {pc_save, pc_changed, pc_wdt, NULL};
	struct power_cap_inputs in = {.supply_ok = true, .cc_high = true};
	struct led_out_config lc = config(N_LED, I_DARK);
	struct led_rgb f[N_LED];
	uint32_t t = phase;
	uint32_t t_edge = 0U;
	uint32_t sends_at_edge = 0U;
	bool latched = false;

	led_stub_reset();
	zassert_equal(power_cap_init(&pc, &c, &ops), 0, "init");
	power_cap_set_inputs_valid(&pc, true);
	cur_budget = 0U;
	zassert_equal(led_out_init(&o, &lc, pc_budget, NULL, held, refbuf, outbuf), 0, "init");
	fill(f, 255U, 0U, 0U);
	/* raise to HIGH_LOCKED (six counted reads, at least 100 ms apart) */
	for (uint32_t k = 0U; (k < 1000U) && (power_cap_level(&pc) != POWER_LEVEL_HIGH_LOCKED); k++) {
		led_out_poll(&o);
		power_cap_service(&pc, &in, t);
		t += spacing;
	}
	zassert_equal(power_cap_level(&pc), POWER_LEVEL_HIGH_LOCKED, "precondition");
	(void)led_out_submit(&o, f);
	led_out_poll(&o);
	/* the edge happens at the pin one spacing from now, `phase` ms after a pass */
	t_edge = t + phase;
	sends_at_edge = led_stub.sends;
	for (uint32_t k = 0U; k < 400U; k++) {
		/* passes at t, t + spacing, ...; the pin level is read at the pass */
		if (t >= t_edge) {
			if (edge == POWER_EDGE_SUPPLY_OK_FALL) {
				in.supply_ok = false;
			} else {
				in.cc_high = false;
			}
		}
		if (!latched && t >= (t_edge + latch)) {
			power_cap_on_edge(&pc, edge);
			latched = true;
		}
		if (t >= t_edge) {
			led_out_poll(&o);
			if (led_stub.sends > sends_at_edge) {
				/* the frame at the lower cap */
				zassert_true(o_est(led_stub.last, N_LED) <=
						     o_avail(B_DEFAULT, N_LED, I_DARK),
					     "the frame is at the DEFAULT cap");
				return t - t_edge;
			}
		}
		power_cap_service(&pc, &in, t);
		t += spacing;
	}
	return UINT32_MAX;
}

/* TC-106 (a), TC-109 (a): edge at the pin to the frame at DEFAULT within [100] ms: latch [1]
 * + loop bound [50] = [51] ms, every phase of the loop, both edges. */
ZTEST(led_out, test_tc106_a_chain_edge_to_frame_within_reaction_bound)
{
	uint32_t worst = 0U;

	for (uint32_t phase = 0U; phase < 50U; phase++) {
		for (int e = 0; e < 2; e++) {
			enum power_edge edge = (e == 0) ? POWER_EDGE_SUPPLY_OK_FALL
							: POWER_EDGE_CC_LEAVES_HIGH;
			uint32_t d = chain_time(edge, 50U, phase, 1U);

			zassert_true(d <= 100U, "edge %d phase %u: %u ms", e, phase, d);
			zassert_true(d <= 51U, "edge %d phase %u: %u ms (latch + loop)", e, phase, d);
			worst = MAX(worst, d);
		}
	}
	TC_PRINT("worst edge-to-frame time: %u ms (bound 51, limit 100)\n", worst);
}

/* The same with a loop that is as slow as the bound lets it be at the latch: spacing 49. */
ZTEST(led_out, test_tc106_a_chain_with_shorter_spacings)
{
	for (uint32_t spacing = 5U; spacing <= 50U; spacing += 5U) {
		for (uint32_t phase = 0U; phase < spacing; phase += 3U) {
			uint32_t d = chain_time(POWER_EDGE_SUPPLY_OK_FALL, spacing, phase, 1U);

			zassert_true(d <= (spacing + 1U), "spacing %u phase %u: %u ms", spacing, phase, d);
		}
	}
}
