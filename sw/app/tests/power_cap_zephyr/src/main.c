/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Tests of the Zephyr glue of the power cap on native_sim (plan 13 S2): TC-109 (e), TC-110, TC-107
 * and TC-111 at the glue level. The GPIO controller is the native_sim emulator. The reset cause,
 * the retained store and the watchdog are fakes (power_cap_hw.h): native_sim has no watchdog node
 * and its hwinfo reports only power-on and software causes. Not shown here: the real reset-cause
 * mapping, retention over a brown-out and over a power-on reset, a real watchdog reset, the ISR
 * context (the emulator calls the edge callback from the thread that sets the input).
 */
#include <errno.h>
#include <string.h>

#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/kernel.h>
#include <zephyr/ztest.h>

#include "app_config.h"
#include "fake_restart.h"
#include "fakes.h"
#include "led_driver_stub.h"
#include "power_cap_zephyr.h"

#define PINS DT_NODELABEL(lumnal_pins)
#define PIN_CC DT_GPIO_PIN(PINS, cc_ok_1a5_gpios)
#define PIN_SUPPLY DT_GPIO_PIN(PINS, supply_ok_gpios)
#define PIN_FAULT DT_GPIO_PIN(PINS, fault_n_gpios)
#define PIN_OF(node, prop, i) DT_GPIO_PIN_BY_IDX(node, prop, i),

static const struct device *const gpio_dev = DEVICE_DT_GET(DT_NODELABEL(gpio0));

static struct power_cap_config pcfg;
static struct led_out_config lcfg;

/* `high`: the source advertises 1.5 A or more. The pin is low then (plan 34, HW-021). */
static void inputs(int high, int supply)
{
	zassert_equal(gpio_emul_input_set(gpio_dev, PIN_CC, (high == 0) ? 1 : 0), 0, "cc");
	zassert_equal(gpio_emul_input_set(gpio_dev, PIN_SUPPLY, supply), 0, "supply");
	zassert_equal(gpio_emul_input_set(gpio_dev, PIN_FAULT, 1), 0, "no fault");
}

/* The emulator accepts an input level only on a pin that is configured as an input, so the test
 * prepares the two pins itself, without interrupts, before every start of the glue. */
static void prepare_pins(void)
{
	static const int pins[] = {PIN_CC, PIN_SUPPLY, PIN_FAULT};

	for (size_t i = 0U; i < ARRAY_SIZE(pins); i++) {
		zassert_equal(gpio_pin_interrupt_configure(gpio_dev, pins[i], GPIO_INT_DISABLE), 0,
			      "int off");
		zassert_equal(gpio_pin_configure(gpio_dev, pins[i], GPIO_INPUT), 0, "input");
	}
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	prepare_pins(); /* may call the callbacks of the previous start: reset the fakes after it */
	hw_fake_reset();
	fake_restart = (struct fake_restart){0};
	led_stub_reset();
	app_power_cap_config(&pcfg);
	app_led_out_config(&lcfg);
	inputs(1, 1);
}

static void passes(uint32_t ms)
{
	for (uint32_t t = 0U; t < ms; t += 20U) {
		power_cap_zephyr_pass();
		k_msleep(20);
	}
}

static void start(void)
{
	zassert_equal(power_cap_zephyr_init(&pcfg, &lcfg), 0, "init");
}

ZTEST_SUITE(power_cap_glue, NULL, NULL, before, NULL, NULL);

/* ---- configuration from Kconfig is the owner-approved table of S1 ---- */

/* TC-111 (criterion 1, 9): the Kconfig defaults give the values of power-budgets.json. */
ZTEST(power_cap_glue, test_kconfig_values_equal_the_approved_s1_table)
{
	zassert_equal(pcfg.budget_ua[POWER_LEVEL_DEFAULT], 46400U, "DEFAULT");
	zassert_equal(pcfg.budget_ua[POWER_LEVEL_HIGH_LOCKED], 396400U, "HIGH_LOCKED");
	zassert_equal(pcfg.budget_ua[POWER_LEVEL_HIGH], 896400U, "HIGH");
	zassert_false(pcfg.high_unlocked, "HIGH stays locked until TC-213");
	zassert_equal(lcfg.n_led, 36U, "LEDs");
	zassert_equal(lcfg.i_ch_ua[0], 14400U, "red");
	zassert_equal(lcfg.i_ch_ua[1], 14400U, "green");
	zassert_equal(lcfg.i_ch_ua[2], 14400U, "blue");
	zassert_equal(lcfg.i_dark_ua, 1200U, "dark current");
	zassert_equal(pcfg.read_period_ms, 100U, "read period");
	zassert_equal(pcfg.stable_reads, 6U, "stable reads");
	zassert_equal(pcfg.reaction_ms, 100U, "reaction");
	zassert_equal(pcfg.latch_ms, 1U, "latch");
	zassert_equal(pcfg.frame_ms, 50U, "frame");
	zassert_equal(pcfg.backoff_s, 60U, "back-off");
	zassert_equal(pcfg.event_max, 3U, "events");
	zassert_equal(pcfg.event_window_s, 600U, "window");
	zassert_equal(CONFIG_LUMNAL_LOOP_MS, 20, "typical loop spacing");
	zassert_true(CONFIG_LUMNAL_LOOP_MS < pcfg.frame_ms, "loop spacing inside the frame bound");
	zassert_equal(CONFIG_LUMNAL_WDT_TIMEOUT_MS, 8000, "watchdog timeout");
}

/* TC-325 (a), SYS-048 (3): a stale devicetree label compiles with zero instances, so the node is asserted. */
ZTEST(power_cap_glue, test_tc325_pin_node_exists_under_the_product_name)
{
	zassert_true(DT_NODE_EXISTS(DT_NODELABEL(lumnal_pins)), "pin node");
	zassert_true(DT_PROP_LEN(DT_NODELABEL(lumnal_pins), unused_io_gpios) > 0, "pin count");
}

/* ---- TC-109 (e): pins, configuration order, inputs valid ---- */

/* TC-109 (e), SW-009 (5), (8): input only, CC_OK_1A5 without a pull, each unused pin pulled down. */
ZTEST(power_cap_glue, test_tc109_e_pins_are_inputs_and_unused_pins_are_pulled_down)
{
	static const int unused[] = {DT_FOREACH_PROP_ELEM(PINS, unused_io_gpios, PIN_OF)};
	gpio_flags_t f;

	start();
	zassert_equal(gpio_emul_flags_get(gpio_dev, PIN_CC, &f), 0, "CC_OK_1A5");
	zassert_true((f & GPIO_INPUT) != 0U, "CC_OK_1A5 input");
	zassert_true((f & GPIO_OUTPUT) == 0U, "CC_OK_1A5 never an output");
	zassert_true((f & (GPIO_PULL_UP | GPIO_PULL_DOWN)) == 0U, "CC_OK_1A5 without a pull");
	zassert_equal(gpio_emul_flags_get(gpio_dev, PIN_SUPPLY, &f), 0, "HOLD_OK");
	zassert_true((f & GPIO_INPUT) != 0U, "HOLD_OK input");
	zassert_true((f & GPIO_OUTPUT) == 0U, "HOLD_OK never an output");
	zassert_equal(gpio_emul_flags_get(gpio_dev, PIN_FAULT, &f), 0, "FAULT_N");
	zassert_true((f & GPIO_INPUT) != 0U, "FAULT_N input");
	zassert_true((f & GPIO_OUTPUT) == 0U, "FAULT_N never an output");
	for (size_t i = 0U; i < ARRAY_SIZE(unused); i++) {
		zassert_equal(gpio_emul_flags_get(gpio_dev, unused[i], &f), 0, "unused pin");
		zassert_true((f & GPIO_INPUT) != 0U, "GPIO%d input", unused[i]);
		zassert_true((f & GPIO_OUTPUT) == 0U, "GPIO%d never an output", unused[i]);
		zassert_true((f & GPIO_PULL_DOWN) != 0U, "GPIO%d pull-down", unused[i]);
		zassert_true((f & GPIO_PULL_UP) == 0U, "GPIO%d no pull-up", unused[i]);
	}
}

/* TC-109 (e): the inputs are not valid until the pins are configured; order of the boot calls. */
ZTEST(power_cap_glue, test_tc109_e_inputs_valid_only_after_the_boot_sequence)
{
	static const uint32_t expected[] = {HW_CALL_RESET_CAUSE, HW_CALL_STORE_READ,
					    HW_CALL_STORE_WRITE, HW_CALL_WDT_START};

	start();
	zassert_false(hw_fake.inputs_valid_at_reset_cause, "not valid at the cause read");
	zassert_false(hw_fake.inputs_valid_at_store_read, "not valid at the store read");
	zassert_false(hw_fake.inputs_valid_at_wdt_start, "not valid at the watchdog start");
	zassert_true(power_cap_zephyr_ctx()->inputs_valid, "valid after init");
	zassert_equal(hw_fake.n_order, ARRAY_SIZE(expected), "calls: %u", hw_fake.n_order);
	zassert_mem_equal(hw_fake.order, expected, sizeof(expected), "order");
}

/* TC-109 (e): a failed start leaves the inputs invalid and the level DEFAULT. */
ZTEST(power_cap_glue, test_init_errors_leave_the_inputs_invalid)
{
	struct power_cap_config bad = pcfg;
	struct led_out_config big = lcfg;

	bad.latch_ms = 90U;
	zassert_equal(power_cap_zephyr_init(&bad, &lcfg), -EINVAL, "chain does not fit");
	zassert_false(power_cap_zephyr_ctx()->inputs_valid, "invalid");
	big.n_led = POWER_CAP_ZEPHYR_MAX_LED + 1U;
	zassert_equal(power_cap_zephyr_init(&pcfg, &big), -EINVAL, "too many LEDs");
	zassert_equal(power_cap_zephyr_init(NULL, &lcfg), -EINVAL, "no cfg");
	zassert_equal(power_cap_zephyr_init(&pcfg, NULL), -EINVAL, "no led cfg");
	hw_fake.wdt_start_rc = -ENODEV;
	zassert_equal(power_cap_zephyr_init(&pcfg, &lcfg), -ENODEV, "watchdog start failed");
	zassert_false(power_cap_zephyr_ctx()->inputs_valid, "invalid without a watchdog");
	zassert_equal(power_cap_level(power_cap_zephyr_ctx()), POWER_LEVEL_DEFAULT, "DEFAULT");
}

/* TC-109 (e): a GPIO port that is not ready fails the start; a led_out that cannot start does too. */
ZTEST(power_cap_glue, test_init_fails_when_the_port_is_not_ready_or_led_out_cannot_start)
{
	struct led_out_config big = lcfg;
	bool keep = gpio_dev->state->initialized;

	gpio_dev->state->initialized = false; /* device_is_ready() is false */
	zassert_equal(power_cap_zephyr_init(&pcfg, &lcfg), -ENODEV, "port not ready");
	gpio_dev->state->initialized = keep;
	zassert_false(power_cap_zephyr_ctx()->inputs_valid, "invalid");
	big.i_ch_ua[0] = 1000000U; /* the 32-bit bound of led_out does not hold */
	zassert_equal(power_cap_zephyr_init(&pcfg, &big), -EINVAL, "led_out refuses the model");
	zassert_false(power_cap_zephyr_ctx()->inputs_valid, "invalid when led_out did not start");
}

/* ---- reset cause and retained store (through the fakes) ---- */

/* TC-107: the reset cause and the retained store reach power_cap_boot. */
ZTEST(power_cap_glue, test_tc107_reset_cause_and_store_reach_the_boot)
{
	hw_fake.cause = POWER_RESET_BROWNOUT;
	power_cap_store_clear(&hw_fake.retained);
	hw_fake.retained.event_count = 1U;
	start();
	zassert_equal(power_cap_zephyr_ctx()->store.event_count, 2U, "brown-out counted on top");
	zassert_equal(hw_fake.last_written.event_count, 2U, "and retained again");
	zassert_equal(hw_fake.store_writes, 1U, "one write at boot");
	zassert_equal(power_cap_budget_ua(power_cap_zephyr_ctx()), pcfg.budget_ua[0], "DEFAULT");
}

ZTEST(power_cap_glue, test_tc107_watchdog_reset_counts_and_three_lock)
{
	hw_fake.cause = POWER_RESET_WATCHDOG;
	for (int i = 0; i < 3; i++) {
		start();
	}
	zassert_true(power_cap_locked(power_cap_zephyr_ctx()), "locked after three");
}

/* TC-107 (c): GATE_OK_RB low at the first read: the reset is not counted. */
ZTEST(power_cap_glue, test_tc107_c_supply_low_at_first_read_is_not_counted)
{
	hw_fake.cause = POWER_RESET_BROWNOUT;
	inputs(1, 0);
	start();
	zassert_equal(power_cap_zephyr_ctx()->store.event_count, 0U, "not counted");
}

/* TC-107: a store that does not match counts one event. */
ZTEST(power_cap_glue, test_tc107_mismatched_store_counts_one_event)
{
	hw_fake.cause = POWER_RESET_OTHER;
	hw_fake.retained.magic = 0U;
	start();
	zassert_equal(power_cap_zephyr_ctx()->store.event_count, 1U, "one event");
	zassert_false(power_cap_locked(power_cap_zephyr_ctx()), "no lock");
	zassert_true(power_cap_store_valid(&hw_fake.last_written), "valid store written back");
}

/* TC-107: a power-on reset clears the store through the seam. */
ZTEST(power_cap_glue, test_tc107_power_on_clears_the_retained_store)
{
	hw_fake.cause = POWER_RESET_POWER_ON;
	hw_fake.retained.event_count = 2U;
	hw_fake.retained.locked = 1U;
	start();
	zassert_false(power_cap_locked(power_cap_zephyr_ctx()), "lock cleared");
	zassert_equal(hw_fake.last_written.event_count, 0U, "count cleared in the retained copy");
}

/* ---- edges, latch, store write from the interrupt path ---- */

/* TC-105, TC-106: falling edges only; the interrupt latches, the budget is DEFAULT at once. */
ZTEST(power_cap_glue, test_tc106_edges_latch_and_budget_is_default_before_any_pass)
{
	const struct power_cap_ctx *c;

	start();
	c = power_cap_zephyr_ctx();
	passes(1000U);
	zassert_equal(power_cap_level(c), POWER_LEVEL_HIGH_LOCKED, "raised after six reads");
	zassert_equal(power_cap_budget_ua(c), pcfg.budget_ua[POWER_LEVEL_HIGH_LOCKED], "budget");
	/* a rising edge latches nothing */
	inputs(0, 1);
	inputs(1, 1);
	zassert_equal(c->cc_seq, 1U, "one falling CC edge, the rise is not counted");
	zassert_equal(power_cap_budget_ua(c), pcfg.budget_ua[POWER_LEVEL_DEFAULT],
		      "DEFAULT at once after the CC edge");
	passes(40U);
	zassert_equal(power_cap_level(c), POWER_LEVEL_DEFAULT, "DEFAULT at the pass");
}

/* SW-006, SW-009, HW-021 (plan 34): the pin itself. A high level, which an open wire also gives, is
 * "default"; a low level raises the cap; the rise of the pin lowers the cap in the interrupt. */
ZTEST(power_cap_glue, test_tc105_a_rise_of_the_cc_pin_lowers_the_cap_at_once)
{
	const struct power_cap_ctx *c;

	zassert_equal(gpio_emul_input_set(gpio_dev, PIN_CC, 1), 0, "high: default");
	start();
	c = power_cap_zephyr_ctx();
	passes(1000U);
	zassert_equal(power_cap_level(c), POWER_LEVEL_DEFAULT, "a high pin never raises the cap");
	zassert_equal(gpio_emul_input_set(gpio_dev, PIN_CC, 0), 0, "low: 1.5 A or more");
	zassert_equal(c->cc_seq, 0U, "the fall of the pin is no loss");
	passes(1000U);
	zassert_equal(power_cap_level(c), POWER_LEVEL_HIGH_LOCKED, "a low pin raises the cap");
	zassert_equal(gpio_emul_input_set(gpio_dev, PIN_CC, 1), 0, "back to default");
	zassert_equal(c->cc_seq, 1U, "the rise is latched in the interrupt");
	zassert_equal(power_cap_budget_ua(c), pcfg.budget_ua[POWER_LEVEL_DEFAULT],
		      "DEFAULT before any pass");
}

/* TC-107, TC-109 (d): a supply fall above DEFAULT: flag and shed_seq retained from the edge. */
ZTEST(power_cap_glue, test_tc107_supply_fall_writes_the_retained_store_from_the_edge)
{
	const struct power_cap_ctx *c;
	uint32_t writes;

	start();
	c = power_cap_zephyr_ctx();
	passes(1000U);
	zassert_equal(power_cap_level(c), POWER_LEVEL_HIGH_LOCKED, "precondition");
	writes = hw_fake.store_writes;
	inputs(1, 0);
	zassert_equal(c->fall_seq, 1U, "latched");
	zassert_true(hw_fake.store_writes > writes, "the edge wrote the store");
	zassert_equal(hw_fake.last_written.supply_flag, 1U, "flag in the retained copy");
	zassert_equal(hw_fake.last_written.shed_seq, 1U, "shed edge in the retained copy");
	zassert_equal(power_cap_budget_ua(c), pcfg.budget_ua[POWER_LEVEL_DEFAULT], "DEFAULT at once");
	passes(100U);
	zassert_equal(c->store.event_count, 1U, "one event");
}

/* SW-007: the lock is logged once; the pass runs on after it (log only, no cap change). */
ZTEST(power_cap_glue, test_tc107_the_lock_is_seen_by_the_pass)
{
	hw_fake.cause = POWER_RESET_WATCHDOG;
	for (int i = 0; i < 3; i++) {
		start();
	}
	zassert_true(power_cap_locked(power_cap_zephyr_ctx()), "locked after three");
	power_cap_zephyr_pass();
	power_cap_zephyr_pass();
	passes(1000U);
	zassert_equal(power_cap_level(power_cap_zephyr_ctx()), POWER_LEVEL_DEFAULT, "stays DEFAULT");
}

/* ---- TC-110: watchdog ---- */

/* TC-110: the watchdog is fed by the pass, once per pass, never by an edge or a boot. */
ZTEST(power_cap_glue, test_tc110_only_the_loop_pass_feeds_the_watchdog)
{
	start();
	zassert_equal(hw_fake.wdt_feeds, 0U, "init does not feed");
	inputs(0, 0);
	inputs(1, 1);
	zassert_equal(hw_fake.wdt_feeds, 0U, "edges do not feed");
	power_cap_zephyr_pass();
	zassert_equal(hw_fake.wdt_feeds, 1U, "one pass, one feed");
	power_cap_zephyr_pass();
	zassert_equal(hw_fake.wdt_feeds, 2U, "two passes, two feeds");
	zassert_equal(hw_fake.wdt_feeds_in_isr, 0U, "never from an interrupt");
}

/* ---- TC-111: led_out on the cap ---- */

/* TC-111 (h), (g): first frame dark; the frame follows the cap in force. */
ZTEST(power_cap_glue, test_tc111_led_out_follows_the_cap_through_the_glue)
{
	struct led_rgb f[36];
	struct led_out_ctx *lo;
	uint32_t sends;
	uint8_t at_default;
	uint8_t at_raised;

	start();
	lo = power_cap_zephyr_led_out();
	zassert_equal(led_stub.sends, 1U, "first frame at init");
	zassert_equal(led_stub.first[0].r | led_stub.first[0].g | led_stub.first[0].b, 0U, "dark");
	for (size_t i = 0U; i < ARRAY_SIZE(f); i++) {
		f[i] = (struct led_rgb){255U, 0U, 0U};
	}
	(void)led_out_submit(lo, f);
	at_default = led_stub.last[0].r;
	zassert_true(at_default <= 1U, "red at DEFAULT is at the tripwire (1 of 255 or dark)");
	passes(1000U);
	at_raised = led_stub.last[0].r;
	zassert_true(at_raised > 100U, "re-sent at HIGH_LOCKED by the loop: %u", at_raised);
	sends = led_stub.sends;
	zassert_equal(gpio_emul_input_set(gpio_dev, PIN_FAULT, 0), 0, "limiter fault");
	passes(40U);
	zassert_true(led_stub.sends > sends, "re-sent after the edge");
	zassert_true(led_stub.last[0].r <= 1U, "back at the DEFAULT cap");
}

/* TC-109 (d), ADR-0036: FAULT_N alone falls while HOLD_OK stays high: latched and shed. */
ZTEST(power_cap_glue, test_tc109_d_a_fault_n_fall_alone_latches_and_sheds)
{
	const struct power_cap_ctx *c;

	start();
	c = power_cap_zephyr_ctx();
	passes(1000U);
	zassert_equal(power_cap_level(c), POWER_LEVEL_HIGH_LOCKED, "precondition");
	zassert_equal(gpio_emul_input_set(gpio_dev, PIN_FAULT, 0), 0, "fault");
	zassert_equal(c->fall_seq, 1U, "latched from the edge");
	zassert_equal(power_cap_budget_ua(c), pcfg.budget_ua[POWER_LEVEL_DEFAULT], "DEFAULT at once");
	passes(100U);
	zassert_equal(power_cap_level(c), POWER_LEVEL_DEFAULT, "held while the fault stays");
}

/* TC-107 (c), ADR-0036: FAULT_N low at the first read is a supply that is not good. */
ZTEST(power_cap_glue, test_tc107_c_fault_n_low_at_first_read_is_not_counted)
{
	hw_fake.cause = POWER_RESET_BROWNOUT;
	zassert_equal(gpio_emul_input_set(gpio_dev, PIN_FAULT, 0), 0, "fault");
	start();
	zassert_equal(power_cap_zephyr_ctx()->store.event_count, 0U, "not counted");
}

/* ---- the frame hook (plan 30 section 5.3, SW-011) ---- */

struct hook_record {
	uint32_t calls;
	uint32_t sends_at_call;
	uint32_t now_ms;
};

static void recording_hook(void *user, uint32_t now_ms)
{
	struct hook_record *rec = user;
	struct led_rgb f[36] = {{1U, 0U, 0U}};

	rec->calls++;
	rec->now_ms = now_ms;
	rec->sends_at_call = led_stub.sends;
	(void)led_out_submit(power_cap_zephyr_led_out(), f);
}

/* TC-111: the hook runs once per pass, before the poll sends a held frame again. */
ZTEST(power_cap_glue, test_tc111_frame_hook_runs_once_per_pass_before_the_first_poll)
{
	struct hook_record rec = {0};
	struct led_rgb red[36];
	uint32_t sends;

	start();
	for (size_t i = 0U; i < ARRAY_SIZE(red); i++) {
		red[i] = (struct led_rgb){255U, 0U, 0U};
	}
	(void)led_out_submit(power_cap_zephyr_led_out(), red);
	passes(1000U);
	power_cap_zephyr_set_frame_hook(recording_hook, &rec);
	/* the edge changes the budget: the first poll of this pass would send the red frame again */
	zassert_equal(gpio_emul_input_set(gpio_dev, PIN_FAULT, 0), 0, "limiter fault");
	sends = led_stub.sends;
	power_cap_zephyr_pass();
	zassert_equal(rec.calls, 1U, "once");
	zassert_equal(rec.sends_at_call, sends, "before the first poll");
	zassert_equal(led_stub.last[1].r, 0U, "the frame of the hook, not the red one");
	zassert_equal(rec.now_ms, k_uptime_get_32(), "the time of the pass");
	power_cap_zephyr_pass();
	zassert_equal(rec.calls, 2U, "every pass");

	power_cap_zephyr_set_frame_hook(NULL, NULL);
	sends = led_stub.sends;
	power_cap_zephyr_pass();
	zassert_equal(rec.calls, 2U, "removed");
	zassert_equal(led_stub.sends, sends, "no hook and no change: nothing is sent");
}

/* Plan 33 section 4.4: after a reset by the watchdog the device does not use the stored flow. */
ZTEST(power_cap_glue, test_watchdog_reset_is_known_after_the_start)
{
	hw_fake.cause = POWER_RESET_WATCHDOG;
	start();
	zassert_true(power_cap_zephyr_watchdog_reset());
	hw_fake.cause = POWER_RESET_POWER_ON;
	start();
	zassert_false(power_cap_zephyr_watchdog_reset());
}

/* Plan 39 section 4.4: the radio starts and makes the key at the low current. */
ZTEST(power_cap_glue, test_the_hold_of_the_start)
{
	uint32_t feeds;

	start();
	power_cap_zephyr_hold(true);
	feeds = hw_fake.wdt_feeds;
	passes(3000U);
	zassert_equal(power_cap_level(power_cap_zephyr_ctx()), POWER_LEVEL_DEFAULT);
	zassert_true(hw_fake.wdt_feeds >= (feeds + 150U), "the watchdog is fed");
	power_cap_zephyr_hold(false);
	passes(3000U);
	zassert_not_equal(power_cap_level(power_cap_zephyr_ctx()), POWER_LEVEL_DEFAULT);
	power_cap_zephyr_hold(true);
	power_cap_zephyr_pass();
	zassert_equal(power_cap_level(power_cap_zephyr_ctx()), POWER_LEVEL_DEFAULT);
}

/* ---- TC-407: the radio mode (SW-045, plan 41 section 4.3) ---- */

static uint32_t budget(void) { return power_cap_budget_ua(power_cap_zephyr_ctx()); }

static uint32_t lit(void)
{
	uint32_t sum = 0U;

	for (size_t i = 0U; i < lcfg.n_led; i++) {
		sum += led_stub.last[i].r + led_stub.last[i].g + led_stub.last[i].b;
	}
	return sum;
}

static void restart(enum power_reset_cause cause)
{
	prepare_pins();
	hw_fake.cause = cause;
	start();
	power_cap_zephyr_hold(true);
}

static bool choose(uint32_t at_least_ms, uint32_t at_most_ms)
{
	int64_t begin = k_uptime_get();
	uint32_t feeds = hw_fake.wdt_feeds;
	bool full = power_cap_zephyr_choose_radio();
	int64_t ms = k_uptime_get() - begin;

	zassert_true((ms >= at_least_ms) && (ms <= at_most_ms), "%d ms", (int)ms);
	zassert_true((at_least_ms == 0U) || (hw_fake.wdt_feeds > (feeds + 20U)), "fed");
	return full;
}

/* U1: the time of the choice, and the word of an earlier restart. */
ZTEST(power_cap_glue, test_tc407_u1_the_choice)
{
	if (!IS_ENABLED(CONFIG_LUMNAL_RADIO_LIMIT)) {
		restart(POWER_RESET_POWER_ON);
		inputs(0, 1);
		zassert_true(choose(0U, 0U), "no limit and no wait on the ESP32-C3");
		passes(3000U);
		zassert_equal(budget(), pcfg.budget_ua[POWER_LEVEL_DEFAULT]);
		zassert_equal(fake_restart.restarts, 0U);
		ztest_test_skip();
	}
	restart(POWER_RESET_POWER_ON);
	zassert_true(choose(500U, 850U));
	restart(POWER_RESET_POWER_ON);
	inputs(0, 1);
	zassert_false(choose(500U, 850U), "500 mA");
	inputs(1, 0);
	restart(POWER_RESET_POWER_ON);
	zassert_false(choose(1500U, 1550U), "no good supply");
	inputs(1, 1);
	fake_restart.weak_source = true;
	restart(POWER_RESET_OTHER);
	zassert_false(choose(500U, 850U), "an earlier restart");
	zassert_true(fake_restart.weak_source, "it stays");
	restart(POWER_RESET_POWER_ON);
	zassert_false(fake_restart.weak_source, "a power-up");
	zassert_true(choose(500U, 850U));
}

/* U3 and U7: CC_OK_1A5, HOLD_OK and FAULT_N, each alone, also during an update (held). */
ZTEST(power_cap_glue, test_tc407_u3_the_source_falls)
{
	static const int pins[] = {PIN_CC, PIN_SUPPLY, PIN_FAULT};
	struct led_rgb frame[36] = {{40U, 0U, 0U}}; /* the low budget can show it */

	Z_TEST_SKIP_IFNDEF(CONFIG_LUMNAL_RADIO_LIMIT);
	for (uint32_t run = 0U; run < 6U; run++) {
		const int pin = pins[run % 3U];

		fake_restart = (struct fake_restart){0};
		hw_fake_reset();
		inputs(1, 1);
		restart(POWER_RESET_POWER_ON);
		zassert_true(power_cap_zephyr_choose_radio());
		power_cap_zephyr_hold(run >= 3U);
		(void)led_out_submit(power_cap_zephyr_led_out(), frame);
		passes(100U);
		zassert_not_equal(lit(), 0U, "the picture of an update is not dark (U6)");
		for (uint32_t ms = 600U; ms <= 1100U; ms += 500U) {
			zassert_ok(gpio_emul_input_set(gpio_dev, pin, (pin == PIN_CC) ? 1 : 0));
			power_cap_zephyr_pass();
			zassert_equal(lit(), 0U, "dark in the first pass");
			passes(ms);
			zassert_equal(budget(), 0U);
			zassert_equal(fake_restart.restarts > 0U, ms > 1000U, "%u", run);
			zassert_equal(fake_restart.weak_source, ms > 1000U);
			inputs(1, 1);
			passes(40U);
			zassert_not_equal(lit(), 0U, "good again");
		}
	}
}

/* U4: a source that changes each 2 s. */
ZTEST(power_cap_glue, test_tc407_u4_one_restart)
{
	uint32_t restarts = 0U;

	Z_TEST_SKIP_IFNDEF(CONFIG_LUMNAL_RADIO_LIMIT);
	restart(POWER_RESET_POWER_ON);
	zassert_true(power_cap_zephyr_choose_radio());
	power_cap_zephyr_hold(false);
	for (uint32_t t = 0U; t < 600000U; t += 20U) {
		inputs(((t / 2000U) % 2U) == 0U ? 1 : 0, 1);
		power_cap_zephyr_pass();
		if (fake_restart.restarts > 0U) {
			fake_restart.restarts = 0U;
			restarts++;
			restart(POWER_RESET_OTHER);
			zassert_false(power_cap_zephyr_choose_radio());
			power_cap_zephyr_hold(false);
		}
		k_msleep(20);
	}
	zassert_equal(restarts, 1U);
	zassert_true(budget() >= pcfg.budget_ua[POWER_LEVEL_DEFAULT]);
}

ZTEST(power_cap_glue, test_tc407_a_stuck_radio)
{
	start();
	passes(100U);
	power_cap_zephyr_radio_stuck(true);
	power_cap_zephyr_pass();
	zassert_equal(budget(), 0U);
	power_cap_zephyr_radio_stuck(false);
	power_cap_zephyr_pass();
	zassert_not_equal(budget(), 0U);
	zassert_equal(fake_restart.restarts, 0U, "no loop of restarts");
}
