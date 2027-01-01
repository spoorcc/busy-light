/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Unit tests of the power cap logic on native_sim (plan 13 S2). Each test names the test case
 * it implements (TC-105 to TC-110 in docs/verification/test-cases-sw.md, deltas in the annex of
 * plan 13; TC-111 for the budget interface). The bracketed values of the requirements are test
 * parameters here, not product values; the budgets are the owner-approved table of S1.
 */
#include <errno.h>

#include <zephyr/ztest.h>

#include "power_cap.h"

#define PERIOD_MS 100U
#define READS 6U
#define BACKOFF_S 60U
#define EVENT_MAX 3U
#define WINDOW_S 600U
#define LATCH_MS 1U
#define FRAME_MS 50U
#define REACTION_MS 100U
#define B_DEFAULT 46400U
#define B_HIGH_LOCKED 396400U
#define B_HIGH 896400U

struct fake {
	uint32_t saves;
	uint32_t wdt_feeds;
	uint32_t changes;
	enum power_level last_level;
	uint32_t last_budget;
	struct power_cap_store saved;
	void (*save_hook)(void);
};

static struct fake fk;
static struct power_cap_ctx g;
static uint32_t now;

static void fk_store_save(void *user, const struct power_cap_store *s)
{
	struct fake *f = user;

	f->saved = *s;
	f->saves++;
	if (f->save_hook != NULL) {
		void (*hook)(void) = f->save_hook;

		f->save_hook = NULL; /* once */
		hook();
	}
}

static void fk_cap_changed(void *user, enum power_level level, uint32_t budget_ua)
{
	struct fake *f = user;

	f->changes++;
	f->last_level = level;
	f->last_budget = budget_ua;
}

static void fk_wdt_feed(void *user)
{
	struct fake *f = user;

	f->wdt_feeds++;
}

static struct power_cap_config cfg(void)
{
	return (struct power_cap_config){.read_period_ms = PERIOD_MS,
					 .stable_reads = READS,
					 .reaction_ms = REACTION_MS,
					 .latch_ms = LATCH_MS,
					 .frame_ms = FRAME_MS,
					 .backoff_s = BACKOFF_S,
					 .event_max = EVENT_MAX,
					 .event_window_s = WINDOW_S,
					 .budget_ua = {B_DEFAULT, B_HIGH_LOCKED, B_HIGH},
					 .high_unlocked = false};
}

static struct power_cap_ops ops(void)
{
	return (struct power_cap_ops){.store_save = fk_store_save,
				      .cap_changed = fk_cap_changed,
				      .wdt_feed = fk_wdt_feed,
				      .user = &fk};
}

static void setup_with(const struct power_cap_config *c)
{
	struct power_cap_ops o = ops();

	fk = (struct fake){0};
	now = 0U;
	zassert_equal(power_cap_init(&g, c, &o), 0, "init");
	power_cap_set_inputs_valid(&g, true);
}

static void before(void *unused)
{
	struct power_cap_config c = cfg();

	ARG_UNUSED(unused);
	setup_with(&c);
}

static struct power_cap_inputs in_ok(bool cc)
{
	return (struct power_cap_inputs){.supply_ok = true, .cc_high = cc};
}

/* n passes, PERIOD_MS apart, the first at the current time. */
static void read_n(struct power_cap_inputs in, uint32_t n)
{
	for (uint32_t i = 0U; i < n; i++) {
		power_cap_step(&g, &in, now);
		now += PERIOD_MS;
	}
}

static struct power_cap_store valid_store(void)
{
	struct power_cap_store s;

	power_cap_store_clear(&s);
	return s;
}

static void boot(enum power_reset_cause cause, bool supply_ok, struct power_cap_store s)
{
	power_cap_boot(&g, cause, supply_ok, &s);
}

ZTEST_SUITE(power_cap, NULL, NULL, before, NULL, NULL);

/* ---- init (SW-006 chain, TC-106 (d)) ---- */

/* TC-106 (d): latch + frame above the reaction bound is refused; equal is accepted. */
ZTEST(power_cap, test_tc106_d_init_rejects_chain_over_reaction)
{
	struct power_cap_config c = cfg();
	struct power_cap_ops o = ops();

	c.latch_ms = 51U;
	zassert_equal(power_cap_init(&g, &c, &o), -EINVAL, "51 + 50 > 100");
	c.latch_ms = 50U;
	zassert_equal(power_cap_init(&g, &c, &o), 0, "50 + 50 = 100 fits");
	c.frame_ms = UINT32_MAX;
	c.latch_ms = 1U;
	zassert_equal(power_cap_init(&g, &c, &o), -EINVAL, "no 32 bit wrap in the sum");
}

ZTEST(power_cap, test_init_rejects_bad_arguments)
{
	struct power_cap_config c = cfg();
	struct power_cap_ops o = ops();

	zassert_equal(power_cap_init(NULL, &c, &o), -EINVAL, "ctx");
	zassert_equal(power_cap_init(&g, NULL, &o), -EINVAL, "cfg");
	zassert_equal(power_cap_init(&g, &c, NULL), -EINVAL, "ops");
	c.stable_reads = 0U;
	zassert_equal(power_cap_init(&g, &c, &o), -EINVAL, "no stable reads");
	c = cfg();
	c.read_period_ms = 0U;
	zassert_equal(power_cap_init(&g, &c, &o), -EINVAL, "no read period");
	c = cfg();
	o.store_save = NULL;
	zassert_equal(power_cap_init(&g, &c, &o), -EINVAL, "store_save");
	o = ops();
	o.cap_changed = NULL;
	zassert_equal(power_cap_init(&g, &c, &o), -EINVAL, "cap_changed");
	o = ops();
	o.wdt_feed = NULL;
	zassert_equal(power_cap_init(&g, &c, &o), -EINVAL, "wdt_feed");
}

ZTEST(power_cap, test_init_starts_at_default_with_a_valid_store)
{
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "level");
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "budget");
	zassert_false(power_cap_locked(&g), "not locked");
	zassert_true(power_cap_store_valid(&g.store), "valid store");
}

ZTEST(power_cap, test_store_valid_needs_both_magic_words)
{
	struct power_cap_store s = valid_store();

	zassert_true(power_cap_store_valid(&s), "clear store is valid");
	s.magic ^= 1U;
	zassert_false(power_cap_store_valid(&s), "magic");
	s = valid_store();
	s.magic_inv ^= 1U;
	zassert_false(power_cap_store_valid(&s), "magic_inv");
	zassert_false(power_cap_store_valid(NULL), "null");
}

/* ---- TC-105 (SW-005) ---- */

/* TC-105 (a): HIGH_LOCKED at the sixth equal counted read, not before (boundary 5 and 6). */
ZTEST(power_cap, test_tc105_a_raise_at_sixth_equal_read)
{
	read_n(in_ok(true), READS - 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "no raise at read 5");
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "budget at read 5");
	read_n(in_ok(true), 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "raise at read 6");
	zassert_equal(power_cap_budget_ua(&g), B_HIGH_LOCKED, "budget at read 6");
	zassert_equal(fk.changes, 1U, "one cap_changed call");
	zassert_equal(fk.last_level, POWER_LEVEL_HIGH_LOCKED, "level reported");
	zassert_equal(fk.last_budget, B_HIGH_LOCKED, "budget reported");
}

/* TC-105 (b): a change at read 5 restarts the count. */
ZTEST(power_cap, test_tc105_b_change_restarts_count)
{
	read_n(in_ok(true), 4U);
	read_n(in_ok(false), 1U);
	read_n(in_ok(true), READS - 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "the count restarted");
	read_n(in_ok(true), 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "six new equal reads");
}

/* TC-105 (c): GATE_OK_RB low during the count restarts it. */
ZTEST(power_cap, test_tc105_c_supply_low_restarts_count)
{
	struct power_cap_inputs low = in_ok(true);

	read_n(in_ok(true), 4U);
	low.supply_ok = false;
	read_n(low, 1U);
	read_n(in_ok(true), READS - 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "count restarted by the supply");
	read_n(in_ok(true), 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "after a new full count");
}

/* TC-105 (d): a CC edge gives DEFAULT at once at the getter; the level follows at the next step
 * and the count restarts. */
ZTEST(power_cap, test_tc105_d_cc_edge_latches_and_recounts)
{
	read_n(in_ok(true), READS);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "precondition");
	power_cap_on_edge(&g, POWER_EDGE_CC_LEAVES_HIGH);
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "DEFAULT at the getter before any step");
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "level changes at the step");
	read_n(in_ok(true), 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "DEFAULT at the next step");
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "getter follows the level");
	zassert_equal(fk.last_level, POWER_LEVEL_DEFAULT, "cap_changed at the step");
	read_n(in_ok(true), READS - 2U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "needs a new count");
	read_n(in_ok(true), 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "raised after a new count");
}

/* TC-105 (d), supply edge: same latch, and the count restarts. */
ZTEST(power_cap, test_tc105_d_supply_edge_latches_and_recounts)
{
	read_n(in_ok(true), READS);
	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "DEFAULT at the getter");
	read_n(in_ok(true), 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "DEFAULT at the step");
}

/* TC-105 (e): a default reading never raises. */
ZTEST(power_cap, test_tc105_e_default_never_raises)
{
	read_n(in_ok(false), 50U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "level");
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "budget");
	zassert_equal(fk.changes, 0U, "no change reported");
}

/* TC-105 (g): GATE_OK_RB low gives DEFAULT with CC high; inputs not valid give DEFAULT. */
ZTEST(power_cap, test_tc105_g_unknown_states_give_default)
{
	struct power_cap_inputs low = in_ok(true);

	low.supply_ok = false;
	read_n(low, 20U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "supply low with CC high");
	power_cap_set_inputs_valid(&g, false);
	read_n(in_ok(true), 20U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "inputs not valid");
	power_cap_set_inputs_valid(&g, true);
	read_n(in_ok(true), READS);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "valid again: a new count");
}

/* TC-105 (g) and TC-109 (e): becoming not valid lowers the level at the next step. */
ZTEST(power_cap, test_tc109_e_inputs_not_valid_lower_the_level)
{
	read_n(in_ok(true), READS);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "precondition");
	power_cap_set_inputs_valid(&g, false);
	read_n(in_ok(true), 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "DEFAULT");
}

/* SW-005 as changed by D145: the count goes on during a hold, and only the raise waits. */
ZTEST(power_cap, test_the_hold)
{
	read_n(in_ok(true), READS);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "precondition");
	power_cap_hold(&g, true);
	read_n(in_ok(true), 3U * READS);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT);
	zassert_true(power_cap_reads_stable(&g));
	power_cap_hold(&g, false);
	read_n(in_ok(true), 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "at once");
	power_cap_hold(&g, true);
	read_n(in_ok(true), 1U);
	read_n(in_ok(false), 1U);
	power_cap_hold(&g, false);
	read_n(in_ok(true), READS - 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "a new count after a change");
	read_n(in_ok(true), 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED);
}

/* ---- TC-407: the radio mode (SW-045, plan 41 section 4.3) ---- */

#define WEAK_MS 1000U

static void setup_radio(void)
{
	struct power_cap_config c = cfg();

	c.radio_limit = true;
	c.weak_ms = WEAK_MS;
	setup_with(&c);
}

/* The mode is full. held: the level stays DEFAULT. */
static void setup_full(bool held)
{
	setup_radio();
	power_cap_hold(&g, held);
	read_n(in_ok(true), READS);
	zassert_true(power_cap_choose_radio(&g, false));
}

static struct power_cap_inputs bad(uint32_t kind)
{
	return (struct power_cap_inputs){.supply_ok = kind != 1U, .cc_high = kind != 0U};
}

/* U1 */
ZTEST(power_cap, test_tc407_u1_the_choice)
{
	struct power_cap_config c = cfg();

	setup_full(true);
	setup_radio();
	zassert_false(power_cap_choose_radio(&g, false), "no reading");
	read_n(in_ok(true), READS - 1U);
	zassert_false(power_cap_choose_radio(&g, false), "not stable");
	read_n(in_ok(true), 1U);
	zassert_false(power_cap_choose_radio(&g, true), "an earlier restart");
	power_cap_on_edge(&g, POWER_EDGE_CC_LEAVES_HIGH);
	zassert_false(power_cap_choose_radio(&g, false), "an edge now");
	for (uint32_t kind = 0U; kind < 2U; kind++) {
		setup_radio();
		read_n(bad(kind), 3U * READS);
		zassert_false(power_cap_choose_radio(&g, false), "%u", kind);
		zassert_equal(power_cap_reads_stable(&g), kind == 0U);
		zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "limited: the LEDs are on");
	}
	setup_radio();
	g.store.locked = 1U;
	read_n(in_ok(true), READS);
	zassert_false(power_cap_choose_radio(&g, false), "a lock");
	setup_radio();
	g.store.backoff_remaining_s = BACKOFF_S;
	read_n(in_ok(true), READS);
	zassert_false(power_cap_choose_radio(&g, false), "a back-off");
	setup_with(&c);
	read_n(in_ok(true), READS);
	zassert_false(power_cap_choose_radio(&g, false), "a board without this rule");
}

/* U2: each row of the table of plan 41 section 4.3. */
ZTEST(power_cap, test_tc407_u2_the_budget)
{
	struct power_cap_inputs stuck = in_ok(true);
	struct power_cap_config c = cfg();

	stuck.radio_stuck = true;
	setup_full(true);
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "held, full, good");
	for (uint32_t kind = 0U; kind < 2U; kind++) {
		read_n(bad(kind), 1U);
		zassert_equal(power_cap_budget_ua(&g), 0U, "full and weak %u", kind);
		read_n(in_ok(true), 1U);
		zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "good again");
	}
	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	zassert_equal(power_cap_budget_ua(&g), 0U, "before the next step");
	setup_full(false);
	zassert_equal(power_cap_budget_ua(&g), B_HIGH_LOCKED);
	power_cap_on_edge(&g, POWER_EDGE_CC_LEAVES_HIGH);
	zassert_equal(power_cap_budget_ua(&g), 0U);
	setup_full(false);
	g.store.locked = 1U;
	read_n(in_ok(true), 1U);
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "full with a lock, good source");
	setup_full(false);
	read_n(stuck, 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED);
	zassert_equal(power_cap_budget_ua(&g), 0U, "the radio does not stop");
	read_n(in_ok(true), 1U);
	zassert_equal(power_cap_budget_ua(&g), B_HIGH_LOCKED);
	setup_radio();
	stuck.cc_high = false;
	read_n(stuck, 1U);
	zassert_equal(power_cap_budget_ua(&g), 0U, "limited and stuck");
	c.radio_limit = true;
	c.weak_ms = WEAK_MS;
	c.high_unlocked = true;
	setup_with(&c);
	read_n(in_ok(true), READS);
	zassert_true(power_cap_choose_radio(&g, false));
	zassert_equal(power_cap_budget_ua(&g), B_HIGH);
}

/* U3, with a pass each 1 ms. */
ZTEST(power_cap, test_tc407_u3_a_fall_of_the_source)
{
	static const uint32_t falls[] = {20U, 600U, 999U, 1001U};

	for (uint32_t run = 0U; run < (4U * ARRAY_SIZE(falls)); run++) {
		uint32_t fall = falls[run % ARRAY_SIZE(falls)];
		struct power_cap_inputs in = bad((run / ARRAY_SIZE(falls)) % 2U);
		bool wanted = false;

		setup_full(run >= (2U * ARRAY_SIZE(falls)));
		for (uint32_t t = 0U; t < fall; t++) {
			power_cap_step(&g, &in, now);
			now++;
			zassert_equal(power_cap_budget_ua(&g), 0U);
			zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT);
			wanted |= power_cap_restart_wanted(&g);
		}
		zassert_equal(wanted, fall > WEAK_MS, "run %u", run);
		in = in_ok(true);
		power_cap_step(&g, &in, now);
		zassert_false(power_cap_restart_wanted(&g));
		zassert_not_equal(power_cap_budget_ua(&g), 0U);
	}
	/* the clock starts again at 0 */
	setup_full(false);
	now = UINT32_MAX - 500U;
	read_n(in_ok(true), 1U);
	read_n(bad(0U), 10U);
	zassert_false(power_cap_restart_wanted(&g));
	read_n(bad(0U), 1U);
	zassert_true(power_cap_restart_wanted(&g));
	/* limited: never */
	setup_radio();
	read_n(in_ok(true), READS);
	read_n(bad(0U), 50U);
	zassert_false(power_cap_restart_wanted(&g));
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT);
}

ZTEST(power_cap, test_tc407_the_configuration)
{
	struct power_cap_config c = cfg();
	struct power_cap_ops o = ops();

	c.radio_limit = true;
	zassert_equal(power_cap_init(&g, &c, &o), -EINVAL, "no time");
}

/* TC-105 (h): HIGH_LOCKED until the unlock flag; HIGH only with it. */
ZTEST(power_cap, test_tc105_h_high_only_when_unlocked)
{
	struct power_cap_config c = cfg();

	read_n(in_ok(true), 3U * READS);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "locked level");
	c.high_unlocked = true;
	setup_with(&c);
	read_n(in_ok(true), READS);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH, "HIGH");
	zassert_equal(power_cap_budget_ua(&g), B_HIGH, "HIGH budget");
}

/* TC-105 (i): a read period of 50 ms keeps the count at six. */
ZTEST(power_cap, test_tc105_i_read_period_is_a_parameter)
{
	struct power_cap_config c = cfg();
	struct power_cap_inputs in = in_ok(true);

	c.read_period_ms = 50U;
	setup_with(&c);
	for (uint32_t i = 0U; i < READS - 1U; i++) {
		power_cap_step(&g, &in, now);
		now += 50U;
	}
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "five reads");
	power_cap_step(&g, &in, now);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "six reads");
	zassert_equal(now, 250U, "six reads 50 ms apart take 250 ms");
}

/* TC-105 (j): a sample at every pass; reads are counted only [100] ms apart. */
ZTEST(power_cap, test_tc105_j_samples_every_pass_counts_at_read_period)
{
	struct power_cap_inputs in = in_ok(true);
	uint32_t t = 0U;

	while (t < 499U) {
		power_cap_step(&g, &in, t);
		t += 20U;
	}
	zassert_equal(t, 500U, "passes at 0, 20, ... 480");
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "no raise before 500 ms");
	power_cap_step(&g, &in, 499U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "499 ms is one ms short");
	power_cap_step(&g, &in, 500U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "500 ms after the first read");
}

/* TC-105 (j): a low sample between counted reads restarts the count (no counted read needed). */
ZTEST(power_cap, test_tc105_j_sub_period_glitch_restarts_count)
{
	struct power_cap_inputs hi = in_ok(true);
	struct power_cap_inputs lo = in_ok(false);

	for (uint32_t t = 0U; t <= 400U; t += 100U) {
		power_cap_step(&g, &hi, t);
	}
	power_cap_step(&g, &lo, 410U); /* a glitch 10 ms after the fifth counted read */
	power_cap_step(&g, &hi, 420U);
	power_cap_step(&g, &hi, 520U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "the glitch restarted the count");
	for (uint32_t t = 620U; t <= 920U; t += 100U) {
		power_cap_step(&g, &hi, t);
	}
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "six reads after the glitch");
}

/* The time counter wraps: the unsigned difference still counts. */
ZTEST(power_cap, test_tc105_j_clock_wrap)
{
	struct power_cap_inputs in = in_ok(true);
	uint32_t t = UINT32_MAX - 250U;

	for (uint32_t i = 0U; i < READS - 1U; i++) {
		power_cap_step(&g, &in, t);
		t += PERIOD_MS;
	}
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "five reads over the wrap");
	power_cap_step(&g, &in, t);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "sixth read after the wrap");
}

/*
 * TC-105 (k) worst case: with passes at most [50] ms apart, the level is HIGH_LOCKED within [850]
 * ms of the rising edge of GATE_OK_RB (SW-005 (1)). The adversary picks each spacing so that a
 * pass does not count unless it must.
 */
static uint32_t raise_time_with_spacing(uint32_t phase_ms, uint32_t spacing_ms)
{
	struct power_cap_config c = cfg();
	struct power_cap_inputs lo = {.supply_ok = false, .cc_high = true};
	struct power_cap_inputs hi = in_ok(true);
	uint32_t t = 0U;
	uint32_t edge_ms;

	setup_with(&c);
	/* supply low for a while, passes every spacing */
	for (; t < 200U; t += spacing_ms) {
		power_cap_step(&g, &lo, t);
	}
	/* the rising edge happens phase_ms after the last pass */
	edge_ms = t - spacing_ms + phase_ms;
	t = edge_ms + (spacing_ms - phase_ms);
	for (uint32_t guard = 0U; guard < 2000U; guard++) {
		power_cap_step(&g, &hi, t);
		if (power_cap_level(&g) == POWER_LEVEL_HIGH_LOCKED) {
			return t - edge_ms;
		}
		t += spacing_ms;
	}
	return UINT32_MAX;
}

ZTEST(power_cap, test_tc105_k_constant_spacings_all_phases_within_850_ms)
{
	uint32_t worst = 0U;

	for (uint32_t spacing = 1U; spacing <= FRAME_MS; spacing++) {
		for (uint32_t phase = 0U; phase < spacing; phase++) {
			uint32_t d = raise_time_with_spacing(phase, spacing);

			zassert_true(d <= 850U, "spacing %u phase %u: %u ms", spacing, phase, d);
			worst = MAX(worst, d);
		}
	}
	TC_PRINT("worst constant-spacing raise time: %u ms\n", worst);
}

ZTEST(power_cap, test_tc105_k_adversarial_spacing_within_850_ms)
{
	struct power_cap_inputs lo = {.supply_ok = false, .cc_high = true};
	struct power_cap_inputs hi = in_ok(true);
	uint32_t worst = 0U;

	for (uint32_t first = 1U; first <= FRAME_MS; first++) {
		uint32_t t = 0U;
		uint32_t last_counted;
		uint32_t edge_ms;
		struct power_cap_config c = cfg();

		setup_with(&c);
		power_cap_step(&g, &lo, 0U);
		edge_ms = 0U; /* the rising edge is just after this pass */
		t = first; /* first pass with the supply high */
		last_counted = t;
		power_cap_step(&g, &hi, t);
		for (uint32_t guard = 0U; guard < 200U; guard++) {
			uint32_t d = FRAME_MS;

			if (power_cap_level(&g) == POWER_LEVEL_HIGH_LOCKED) {
				break;
			}
			/* stay one ms short of a counted read while the spacing allows it */
			if ((last_counted + PERIOD_MS - 1U) > t && ((last_counted + PERIOD_MS - 1U) - t) < d) {
				d = (last_counted + PERIOD_MS - 1U) - t;
			}
			t += d;
			power_cap_step(&g, &hi, t);
			if ((t - last_counted) >= PERIOD_MS) {
				last_counted = t;
			}
		}
		zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "raised");
		zassert_true((t - edge_ms) <= 850U, "first pass %u: %u ms", first, t - edge_ms);
		worst = MAX(worst, t - edge_ms);
	}
	TC_PRINT("worst adversarial raise time: %u ms (bound candidate 795, limit 850)\n", worst);
}

/* ---- TC-106 (SW-006) ---- */

/* TC-106 (a): after the edge the getter returns DEFAULT before any step, for either edge. */
ZTEST(power_cap, test_tc106_a_getter_default_at_once_after_each_edge)
{
	enum power_edge edges[] = {POWER_EDGE_SUPPLY_OK_FALL, POWER_EDGE_CC_LEAVES_HIGH};

	for (size_t i = 0U; i < ARRAY_SIZE(edges); i++) {
		struct power_cap_config c = cfg();

		setup_with(&c);
		read_n(in_ok(true), READS);
		zassert_equal(power_cap_budget_ua(&g), B_HIGH_LOCKED, "precondition");
		power_cap_on_edge(&g, edges[i]);
		zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "edge %u", (unsigned int)i);
	}
}

/* ---- TC-107 (SW-007) ---- */

/* TC-107 (a): a counted brown-out holds DEFAULT for the back-off time. */
ZTEST(power_cap, test_tc107_a_backoff_blocks_raise)
{
	struct power_cap_inputs in = in_ok(true);

	boot(POWER_RESET_BROWNOUT, true, valid_store());
	zassert_equal(g.store.event_count, 1U, "counted");
	zassert_equal(g.store.backoff_remaining_s, BACKOFF_S, "back-off started");
	for (uint32_t t = 0U; t < (BACKOFF_S * 1000U) - PERIOD_MS; t += PERIOD_MS) {
		power_cap_step(&g, &in, now);
		now += PERIOD_MS;
	}
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "no raise inside the back-off");
	for (uint32_t i = 0U; i < 3U * READS; i++) {
		power_cap_step(&g, &in, now);
		now += PERIOD_MS;
	}
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "raise after the back-off");
}

/* TC-107 (b): [3] counted resets inside the window lock DEFAULT until power-up. */
ZTEST(power_cap, test_tc107_b_three_resets_lock)
{
	struct power_cap_store s = valid_store();

	for (uint32_t i = 0U; i < EVENT_MAX; i++) {
		zassert_false(power_cap_locked(&g), "not locked before the third");
		power_cap_boot(&g, POWER_RESET_BROWNOUT, true, &s);
		s = g.store;
	}
	zassert_true(power_cap_locked(&g), "locked");
	read_n(in_ok(true), 3U * BACKOFF_S * 10U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "DEFAULT until power-up");
	boot(POWER_RESET_POWER_ON, true, s);
	zassert_false(power_cap_locked(&g), "power-up clears the lock");
	zassert_equal(g.store.event_count, 0U, "and the count");
}

/* TC-107 (b): a reset after the window starts a new window. */
ZTEST(power_cap, test_tc107_b_window_expires)
{
	struct power_cap_store s = valid_store();

	s.event_count = 2U;
	s.window_elapsed_s = WINDOW_S + 1U;
	boot(POWER_RESET_BROWNOUT, true, s);
	zassert_equal(g.store.event_count, 1U, "old events forgotten");
	zassert_false(power_cap_locked(&g), "not locked");
	zassert_equal(g.store.window_elapsed_s, 0U, "a new window");
}

/* TC-107 (b): a reset at exactly the window length is still inside it. */
ZTEST(power_cap, test_tc107_b_window_boundary)
{
	struct power_cap_store s = valid_store();

	s.event_count = 2U;
	s.window_elapsed_s = WINDOW_S;
	boot(POWER_RESET_BROWNOUT, true, s);
	zassert_true(power_cap_locked(&g), "third event at 600 s locks");
}

/* TC-107 (c): GATE_OK_RB low at the first read is not counted. */
ZTEST(power_cap, test_tc107_c_supply_low_not_counted)
{
	boot(POWER_RESET_BROWNOUT, false, valid_store());
	zassert_equal(g.store.event_count, 0U, "not counted");
	zassert_equal(g.store.backoff_remaining_s, 0U, "no back-off");
}

/* TC-107 (d): a set retained flag is not counted and is cleared after use. */
ZTEST(power_cap, test_tc107_d_flag_not_counted_and_cleared)
{
	struct power_cap_store s = valid_store();

	s.supply_flag = 1U;
	boot(POWER_RESET_BROWNOUT, true, s);
	zassert_equal(g.store.event_count, 0U, "not counted");
	zassert_equal(g.store.supply_flag, 0U, "cleared after use");
}

/* TC-107 (g): a stale flag is cleared when GATE_OK_RB reads high again; a later reset counts. */
ZTEST(power_cap, test_tc107_g_stale_flag_cleared)
{
	struct power_cap_store s;

	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	zassert_equal(g.store.supply_flag, 1U, "flag set by the edge");
	read_n(in_ok(false), 1U);
	zassert_equal(g.store.supply_flag, 1U, "kept at the step that handles the edge");
	read_n(in_ok(false), 1U);
	zassert_equal(g.store.supply_flag, 0U, "cleared when the supply is ok again");
	s = g.store;
	boot(POWER_RESET_BROWNOUT, true, s);
	zassert_equal(g.store.event_count, 1U, "a later real brown-out counts");
}

/* TC-107 (g): the flag stays while GATE_OK_RB reads low. */
ZTEST(power_cap, test_tc107_g_flag_stays_while_supply_low)
{
	struct power_cap_inputs low = in_ok(false);

	low.supply_ok = false;
	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	read_n(low, 3U);
	zassert_equal(g.store.supply_flag, 1U, "flag kept");
}

/* TC-107 (h): stored time is elapsed time: a clock restart at 0 keeps the remaining back-off. */
ZTEST(power_cap, test_tc107_h_elapsed_time_survives_clock_restart)
{
	struct power_cap_store s = valid_store();
	struct power_cap_inputs in = in_ok(true);

	s.event_count = 1U;
	s.backoff_remaining_s = 30U;
	boot(POWER_RESET_BROWNOUT, false, s); /* not counted, store kept */
	zassert_equal(g.store.backoff_remaining_s, 30U, "remaining time restored");
	now = 0U;
	for (uint32_t t = 0U; t < 29U * 1000U; t += PERIOD_MS) {
		power_cap_step(&g, &in, now);
		now += PERIOD_MS;
	}
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "still inside the remaining 30 s");
	for (uint32_t i = 0U; i < 40U; i++) {
		power_cap_step(&g, &in, now);
		now += PERIOD_MS;
	}
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "raised after the remaining time");
}

/* TC-107 (i) and SW-010: watchdog resets count like brown-outs. */
ZTEST(power_cap, test_tc107_i_watchdog_reset_counts)
{
	struct power_cap_store s = valid_store();

	for (uint32_t i = 0U; i < EVENT_MAX; i++) {
		power_cap_boot(&g, POWER_RESET_WATCHDOG, true, &s);
		s = g.store;
	}
	zassert_true(power_cap_locked(&g), "three watchdog resets lock DEFAULT");
}

/* TC-107: a software reset or other cause with a valid store is not an event. */
ZTEST(power_cap, test_tc107_other_reset_not_counted)
{
	boot(POWER_RESET_OTHER, true, valid_store());
	zassert_equal(g.store.event_count, 0U, "not counted");
}

/* TC-107 (new): the edge handler against the counters, the flag, shed_seq and store_save. */
ZTEST(power_cap, test_tc107_edge_values_against_counters_flag_and_shed)
{
	/* a fall edge at DEFAULT */
	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	zassert_equal(g.fall_seq, 1U, "fall counter");
	zassert_equal(g.cc_seq, 0U, "cc counter");
	zassert_equal(g.store.supply_flag, 1U, "flag set");
	zassert_equal(g.store.shed_seq, 0U, "no shed edge at DEFAULT");
	zassert_equal(fk.saves, 1U, "store_save called");
	zassert_equal(fk.saved.supply_flag, 1U, "the flag is in the saved store");
	/* a fall edge above DEFAULT */
	before(NULL);
	read_n(in_ok(true), READS);
	fk.saves = 0U;
	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	zassert_equal(g.store.shed_seq, 1U, "shed edge above DEFAULT");
	zassert_equal(fk.saved.shed_seq, 1U, "shed_seq in the saved store");
	zassert_equal(fk.saves, 1U, "one save");
	/* a CC edge */
	before(NULL);
	read_n(in_ok(true), READS);
	fk.saves = 0U;
	power_cap_on_edge(&g, POWER_EDGE_CC_LEAVES_HIGH);
	zassert_equal(g.cc_seq, 1U, "cc counter");
	zassert_equal(g.fall_seq, 0U, "fall counter");
	zassert_equal(g.store.supply_flag, 0U, "a CC edge sets no flag");
	zassert_equal(g.store.shed_seq, 0U, "a CC edge is no shed edge");
	zassert_equal(fk.saves, 0U, "a CC edge calls no store_save");
}

/* TC-107 (new): a CC edge followed by a brown-out reset counts as one event. */
ZTEST(power_cap, test_tc107_cc_edge_then_brownout_counts_once)
{
	read_n(in_ok(true), READS);
	power_cap_on_edge(&g, POWER_EDGE_CC_LEAVES_HIGH);
	boot(POWER_RESET_BROWNOUT, true, g.store);
	zassert_equal(g.store.event_count, 1U, "the reset counts, the CC edge does not");
}

/* TC-107 (new): a fall edge above DEFAULT is an event: back-off after one. */
ZTEST(power_cap, test_tc107_shed_edge_is_an_event_with_backoff)
{
	read_n(in_ok(true), READS);
	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	read_n(in_ok(true), 1U);
	zassert_equal(g.store.event_count, 1U, "one event");
	zassert_equal(g.store.shed_counted, 1U, "counted once");
	zassert_equal(g.store.backoff_remaining_s, BACKOFF_S, "back-off");
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "DEFAULT");
	read_n(in_ok(true), 5U);
	zassert_equal(g.store.event_count, 1U, "not counted again by later steps");
	read_n(in_ok(true), 3U * READS);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "no raise inside the back-off");
}

/* TC-107 (new): three fall edges above DEFAULT lock, with no reset between. */
ZTEST(power_cap, test_tc107_three_shed_edges_lock_without_reset)
{
	struct power_cap_inputs ok = in_ok(true);
	uint32_t raises = 0U;

	for (uint32_t i = 0U; i < EVENT_MAX; i++) {
		/* wait for the back-off, raise, then lose the supply */
		for (uint32_t guard = 0U; guard < 1000U; guard++) {
			power_cap_step(&g, &ok, now);
			now += 1000U; /* coarse steps keep the test short: the count needs 6 reads */
			if (power_cap_level(&g) == POWER_LEVEL_HIGH_LOCKED) {
				break;
			}
		}
		zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "raised %u", i);
		raises++;
		power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
		power_cap_step(&g, &ok, now);
		now += PERIOD_MS;
	}
	zassert_equal(raises, EVENT_MAX, "three raises");
	zassert_equal(g.store.event_count, EVENT_MAX, "three events");
	zassert_true(power_cap_locked(&g), "locked");
	read_n(in_ok(true), 10U * READS);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "DEFAULT for good");
}

/* TC-107 (new): a fall edge at DEFAULT is not an event; nor is a CC edge. */
ZTEST(power_cap, test_tc107_edges_at_default_are_no_events)
{
	read_n(in_ok(false), 2U);
	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	power_cap_on_edge(&g, POWER_EDGE_CC_LEAVES_HIGH);
	read_n(in_ok(false), 2U);
	zassert_equal(g.store.event_count, 0U, "no event");
	zassert_equal(g.store.shed_seq, 0U, "no shed edge");
}

/* TC-107 (new): several shed edges found at one step are added together; the lock follows. */
ZTEST(power_cap, test_tc107_events_found_at_one_step_are_added_together)
{
	read_n(in_ok(true), READS);
	for (uint32_t i = 0U; i < EVENT_MAX; i++) {
		power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	}
	zassert_equal(g.store.shed_seq, EVENT_MAX, "all three seen above DEFAULT");
	read_n(in_ok(true), 1U);
	zassert_equal(g.store.event_count, EVENT_MAX, "added together");
	zassert_true(power_cap_locked(&g), "locked after the addition");
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "DEFAULT in the same step");
}

/* TC-107 (new): an edge above DEFAULT then a reset with no step: one event at boot. */
ZTEST(power_cap, test_tc107_shed_edge_then_reset_counts_once)
{
	read_n(in_ok(true), READS);
	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	/* the reset arrives before the next step; the retained store is what the edge left */
	boot(POWER_RESET_BROWNOUT, true, fk.saved);
	zassert_equal(g.store.event_count, 1U, "one event: the edge, not the reset again");
	zassert_equal(g.store.shed_counted, g.store.shed_seq, "edge counted");
	zassert_equal(g.store.supply_flag, 0U, "flag cleared after use");
	zassert_equal(g.store.backoff_remaining_s, BACKOFF_S, "back-off");
}

/* TC-107 (new): the same with GATE_OK_RB low at the first read: the edge still counts. */
ZTEST(power_cap, test_tc107_shed_edge_then_reset_with_supply_low_counts_the_edge)
{
	read_n(in_ok(true), READS);
	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	boot(POWER_RESET_BROWNOUT, false, fk.saved);
	zassert_equal(g.store.event_count, 1U, "the edge counts, the reset does not");
}

/* TC-107 (new): an edge at DEFAULT, then a reset: no event. */
ZTEST(power_cap, test_tc107_default_edge_then_reset_is_no_event)
{
	read_n(in_ok(false), 2U);
	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	boot(POWER_RESET_BROWNOUT, true, fk.saved);
	zassert_equal(g.store.event_count, 0U, "no event");
}

/* TC-107 (new): a power-on reset clears shed_seq and shed_counted with the rest. */
ZTEST(power_cap, test_tc107_power_on_clears_both_counters)
{
	struct power_cap_store s = valid_store();

	s.shed_seq = 5U;
	s.shed_counted = 2U;
	s.event_count = 2U;
	s.locked = 1U;
	s.supply_flag = 1U;
	boot(POWER_RESET_POWER_ON, true, s);
	zassert_equal(g.store.shed_seq, 0U, "shed_seq");
	zassert_equal(g.store.shed_counted, 0U, "shed_counted");
	zassert_equal(g.store.event_count, 0U, "count");
	zassert_false(power_cap_locked(&g), "lock");
	zassert_equal(g.store.supply_flag, 0U, "flag");
	zassert_true(power_cap_store_valid(&g.store), "valid again");
	zassert_equal(fk.saves, 1U, "saved");
}

/* TC-107 (new): a store that does not match counts one event, never a lock; a torn store. */
ZTEST(power_cap, test_tc107_mismatched_store_counts_one_event_and_never_locks)
{
	struct power_cap_store s = valid_store();

	s.event_count = 2U;
	s.magic_inv ^= 0x100U; /* torn: the second word was not written */
	boot(POWER_RESET_BROWNOUT, true, s);
	zassert_equal(g.store.event_count, 1U, "one event, the old count is not trusted");
	zassert_false(power_cap_locked(&g), "not a lock");
	zassert_true(power_cap_store_valid(&g.store), "valid store written back");
	zassert_equal(g.store.backoff_remaining_s, BACKOFF_S, "back-off");
	/* a software reset with a bad store: an image swap looks like this */
	before(NULL);
	s = valid_store();
	s.magic = 0U;
	boot(POWER_RESET_OTHER, true, s);
	zassert_equal(g.store.event_count, 1U, "one event");
	zassert_false(power_cap_locked(&g), "not a lock");
}

/* TC-107 (new): a bad store with GATE_OK_RB low at the first read is not counted. */
ZTEST(power_cap, test_tc107_mismatched_store_with_supply_low_not_counted)
{
	struct power_cap_store s = {0};

	boot(POWER_RESET_BROWNOUT, false, s);
	zassert_equal(g.store.event_count, 0U, "not counted");
	zassert_true(power_cap_store_valid(&g.store), "valid store written back");
}

/* TC-107 (new): the reset loop reaches the lock, through the real save and boot path. */
ZTEST(power_cap, test_tc107_reset_loop_reaches_the_lock)
{
	for (uint32_t i = 0U; i < EVENT_MAX; i++) {
		struct power_cap_config c = cfg();
		struct power_cap_store retained = fk.saved;

		if (i == 0U) {
			retained = valid_store();
		}
		setup_with(&c); /* a new image run: fresh context, the retained store comes from RAM */
		power_cap_boot(&g, POWER_RESET_BROWNOUT, true, &retained);
		power_cap_set_inputs_valid(&g, true);
		read_n(in_ok(true), 3U);
	}
	zassert_true(power_cap_locked(&g), "the third reset locks");
}

/* TC-107 (new): events more than the window apart do not add up. */
ZTEST(power_cap, test_tc107_events_in_separate_windows_do_not_lock)
{
	struct power_cap_inputs ok = in_ok(false);

	boot(POWER_RESET_BROWNOUT, true, valid_store());
	boot(POWER_RESET_BROWNOUT, true, g.store);
	zassert_equal(g.store.event_count, 2U, "two events");
	for (uint32_t t = 0U; t <= (WINDOW_S + 2U) * 1000U; t += 1000U) {
		power_cap_step(&g, &ok, t);
	}
	boot(POWER_RESET_BROWNOUT, true, g.store);
	zassert_equal(g.store.event_count, 1U, "window over: count restarts");
	zassert_false(power_cap_locked(&g), "not locked");
}

/* TC-107: a call of power_cap_on_edge inside an ops callback during a step (the interrupt). */
static void isr_fall(void)
{
	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
}

ZTEST(power_cap, test_tc107_edge_inside_a_save_during_a_step)
{
	/* the level is above DEFAULT; the loop saves the store for a stale-flag clear; the
	 * interrupt fires inside that save: its writes must survive and the step must not raise */
	read_n(in_ok(true), READS);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "precondition");
	g.store.supply_flag = 1U; /* stale flag: the next step clears it and saves */
	fk.save_hook = isr_fall;
	read_n(in_ok(true), 1U);
	zassert_equal(g.store.supply_flag, 1U, "the interrupt's flag was not overwritten");
	zassert_equal(g.store.shed_seq, 1U, "the interrupt's shed_seq was not lost");
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "getter DEFAULT: the edge is pending");
	read_n(in_ok(true), 1U);
	zassert_equal(g.store.event_count, 1U, "counted once at the next step");
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "DEFAULT");
}

/* TC-106: an edge between the snapshot and the raise stops the raise. */
ZTEST(power_cap, test_tc106_edge_before_the_raise_stops_it)
{
	read_n(in_ok(true), READS - 1U); /* the sixth counted read raises */
	g.store.supply_flag = 1U;        /* stale flag: the step saves before it decides */
	fk.save_hook = isr_fall;
	read_n(in_ok(true), 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "no raise with an edge pending");
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "budget DEFAULT");
	zassert_equal(g.store.shed_seq, 0U, "level was DEFAULT: not a shed edge");
	read_n(in_ok(true), READS - 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "a new count is needed");
	read_n(in_ok(true), 1U);
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "raised after a new count");
}

/* ---- cap_changed ---- */

/* The callback fires for a level change by a step or a boot, never for an edge. */
ZTEST(power_cap, test_cap_changed_on_step_not_on_edge)
{
	read_n(in_ok(true), READS);
	zassert_equal(fk.changes, 1U, "raise");
	power_cap_on_edge(&g, POWER_EDGE_CC_LEAVES_HIGH);
	zassert_equal(fk.changes, 1U, "not for an edge");
	read_n(in_ok(false), 1U);
	zassert_equal(fk.changes, 2U, "lower at the step");
	zassert_equal(fk.last_level, POWER_LEVEL_DEFAULT, "level");
	zassert_equal(fk.last_budget, B_DEFAULT, "budget");
	read_n(in_ok(false), 5U);
	zassert_equal(fk.changes, 2U, "no change, no call");
}

/* ---- TC-108 (SW-008): no new mechanism; the host procedure of the annex ---- */

/* TC-108 (a): CC toggles every 400 ms for 10 s: DEFAULT at every step. */
ZTEST(power_cap, test_tc108_a_toggle_every_400_ms_stays_default)
{
	bool cc = true;

	for (uint32_t t = 0U; t < 10000U; t += PERIOD_MS) {
		struct power_cap_inputs in = in_ok(cc);

		power_cap_step(&g, &in, t);
		zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "t=%u", t);
		if ((t % 400U) == 300U) {
			if (cc) {
				power_cap_on_edge(&g, POWER_EDGE_CC_LEAVES_HIGH);
			}
			cc = !cc;
		}
	}
}

/* TC-108 (b): CC toggles every 600 ms: never above HIGH_LOCKED; DEFAULT at each falling edge. */
ZTEST(power_cap, test_tc108_b_toggle_every_600_ms)
{
	bool cc = true;
	bool raised_once = false;

	for (uint32_t t = 0U; t < 12000U; t += PERIOD_MS) {
		struct power_cap_inputs in;

		if ((t % 1200U) == 0U) {
			cc = true;
		} else if ((t % 1200U) == 600U) {
			cc = false;
			power_cap_on_edge(&g, POWER_EDGE_CC_LEAVES_HIGH);
			zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "t=%u latch", t);
		} else {
			/* unchanged */
		}
		in = in_ok(cc);
		power_cap_step(&g, &in, t);
		zassert_true(power_cap_level(&g) <= POWER_LEVEL_HIGH_LOCKED, "never above");
		if (!cc) {
			zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "t=%u low", t);
		}
		raised_once = raised_once || (power_cap_level(&g) == POWER_LEVEL_HIGH_LOCKED);
	}
	zassert_true(raised_once, "the 600 ms high phase is long enough for six reads");
}

/* TC-108 (c): a burst of 10 toggles at 50 ms spacing, then stable high. */
ZTEST(power_cap, test_tc108_c_burst_then_stable)
{
	uint32_t t = 0U;
	bool cc = true;

	for (uint32_t i = 0U; i < 10U; i++) {
		struct power_cap_inputs in = in_ok(cc);

		power_cap_step(&g, &in, t);
		zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "burst %u", i);
		cc = !cc;
		t += 50U;
	}
	/* the burst ends high after ten toggles: the value is cc == true */
	zassert_true(cc, "stable high follows");
	for (uint32_t i = 0U; i < READS - 1U; i++) {
		struct power_cap_inputs in = in_ok(true);

		power_cap_step(&g, &in, t);
		t += PERIOD_MS;
		zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "read %u", i + 1U);
	}
	{
		struct power_cap_inputs in = in_ok(true);

		power_cap_step(&g, &in, t);
	}
	zassert_equal(power_cap_level(&g), POWER_LEVEL_HIGH_LOCKED, "only after six equal reads");
}

/* TC-108 (d): an input that does not settle for 5 s or more: DEFAULT at every step. */
ZTEST(power_cap, test_tc108_d_unsettled_input_stays_default)
{
	bool cc = true;

	for (uint32_t t = 0U; t < 6000U; t += 50U) {
		struct power_cap_inputs in = in_ok(cc);

		power_cap_step(&g, &in, t);
		zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "t=%u", t);
		cc = !cc; /* changes at every pass, 50 ms */
	}
}

/* ---- TC-109 (SW-009) ---- */

/* TC-109 (d): a limiter fault (the supply fall above DEFAULT): DEFAULT at once, one event. */
ZTEST(power_cap, test_tc109_d_limiter_fault_sheds_and_counts_one_event)
{
	struct power_cap_inputs low = in_ok(true);

	read_n(in_ok(true), READS);
	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "DEFAULT at once");
	low.supply_ok = false;
	read_n(low, 3U);
	zassert_equal(g.store.event_count, 1U, "one event");
	zassert_equal(power_cap_level(&g), POWER_LEVEL_DEFAULT, "level");
}

/* TC-109: an edge sheds at once and never feeds the watchdog. */
ZTEST(power_cap, test_tc109_edge_sheds_and_does_not_feed)
{
	read_n(in_ok(true), READS);
	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	power_cap_on_edge(&g, POWER_EDGE_CC_LEAVES_HIGH);
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "DEFAULT at once");
	zassert_equal(fk.wdt_feeds, 0U, "the edge does not feed the watchdog");
}

/* ---- TC-110 (SW-010) ---- */

/* TC-110: the watchdog is fed only by power_cap_service. */
ZTEST(power_cap, test_tc110_only_service_feeds_watchdog)
{
	struct power_cap_inputs in = in_ok(true);

	power_cap_step(&g, &in, now);
	zassert_equal(fk.wdt_feeds, 0U, "step does not feed");
	power_cap_service(&g, &in, now + PERIOD_MS);
	zassert_equal(fk.wdt_feeds, 1U, "service feeds once");
	power_cap_on_edge(&g, POWER_EDGE_SUPPLY_OK_FALL);
	power_cap_boot(&g, POWER_RESET_WATCHDOG, true, &g.store);
	zassert_equal(fk.wdt_feeds, 1U, "neither edge nor boot feeds");
}

/* TC-110: after the restart of a hang the cap is DEFAULT (budget getter). */
ZTEST(power_cap, test_tc110_cap_is_default_after_the_restart)
{
	struct power_cap_store retained;

	read_n(in_ok(true), READS);
	zassert_equal(power_cap_budget_ua(&g), B_HIGH_LOCKED, "before the hang");
	retained = g.store;
	setup_with(&(struct power_cap_config){.read_period_ms = PERIOD_MS,
					      .stable_reads = READS,
					      .reaction_ms = REACTION_MS,
					      .latch_ms = LATCH_MS,
					      .frame_ms = FRAME_MS,
					      .backoff_s = BACKOFF_S,
					      .event_max = EVENT_MAX,
					      .event_window_s = WINDOW_S,
					      .budget_ua = {B_DEFAULT, B_HIGH_LOCKED, B_HIGH}});
	power_cap_boot(&g, POWER_RESET_WATCHDOG, true, &retained);
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "DEFAULT after the restart");
	read_n(in_ok(true), 3U * READS);
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "and for the back-off");
}

/* TC-110: three forced hangs in the window lock DEFAULT. */
ZTEST(power_cap, test_tc110_three_hangs_lock)
{
	struct power_cap_store s = valid_store();

	for (uint32_t i = 0U; i < 3U; i++) {
		power_cap_boot(&g, POWER_RESET_WATCHDOG, true, &s);
		s = g.store;
	}
	zassert_true(power_cap_locked(&g), "locked");
}

/* Saturation: a retained count at the 32-bit maximum does not wrap to a small number. */
ZTEST(power_cap, test_event_count_saturates_and_locks)
{
	struct power_cap_store s = valid_store();

	s.event_count = UINT32_MAX;
	boot(POWER_RESET_BROWNOUT, true, s);
	zassert_equal(g.store.event_count, UINT32_MAX, "saturated, not wrapped to zero");
	zassert_true(power_cap_locked(&g), "locked");
}

/* An edge value outside the enum changes nothing (the defensive branch of power_cap_on_edge). */
ZTEST(power_cap, test_unknown_edge_is_ignored)
{
	uint32_t saves = fk.saves;

	power_cap_on_edge(&g, (enum power_edge)7);
	zassert_equal(g.fall_seq, 0U, "no fall counted");
	zassert_equal(g.cc_seq, 0U, "no CC edge counted");
	zassert_equal(fk.saves, saves, "no store write");
	zassert_equal(power_cap_budget_ua(&g), B_DEFAULT, "budget unchanged");
}
