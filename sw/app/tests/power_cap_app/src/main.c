/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Tests of the power cap application layer (ADR-0040, plan 30) through fake role ports. Each fake
 * records its calls into one shared record, so the boot order, the failure paths and the pass are
 * tested without GPIO, interrupts or the Zephyr drivers. The domain logic is tested in the power_cap
 * and led_out suites; the target wiring is tested in the power_cap_zephyr suite. Requirements SW-007,
 * SW-009, SW-010 and SW-011 (plan 13 S2).
 */
#include <errno.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "app/power_cap_app.h"
#include "led_driver_stub.h"

#define NCALLS 48U
#define NEVENTS 8U

enum call {
	C_DISARM = 1,
	C_CONFIGURE,
	C_READ_CC,
	C_READ_SUPPLY,
	C_RESET_CAUSE,
	C_STORE_READ,
	C_STORE_WRITE,
	C_WDT_START,
	C_ARM,
	C_WDT_FEED,
	C_NOW
};

struct rec_event {
	enum app_event ev;
	uint32_t a;
	uint32_t b;
};

struct fake_ports {
	uint32_t calls[NCALLS];
	uint32_t n;
	/* inputs of the test */
	bool cc;
	bool supply;
	enum power_reset_cause cause;
	struct power_cap_store retained;
	int configure_rc;
	int wdt_rc;
	int arm_rc;
	uint32_t now;
	/* records */
	struct supply_event_sink sink;
	bool armed;
	uint32_t store_writes;
	struct power_cap_store last_written;
	uint32_t feeds;
	uint32_t n_events;
	struct rec_event events[NEVENTS];
};

static struct fake_ports f;
static struct power_cap_app app;
static struct power_cap_ports ports;
static struct power_cap_config cfg;
static struct led_out_config lcfg;

static void record(enum call c)
{
	if (f.n < NCALLS) {
		f.calls[f.n++] = (uint32_t)c;
	}
}

/* ---- supply state port ---- */

static int fx_prepare(void *user)
{
	ARG_UNUSED(user);
	record(C_CONFIGURE);
	return f.configure_rc;
}

static bool fx_advertised_high(void *user)
{
	ARG_UNUSED(user);
	record(C_READ_CC);
	return f.cc;
}

static bool fx_supply_good(void *user)
{
	ARG_UNUSED(user);
	record(C_READ_SUPPLY);
	return f.supply;
}

static int fx_arm(void *user, const struct supply_event_sink *sink)
{
	ARG_UNUSED(user);
	record(C_ARM);
	if (f.arm_rc != 0) {
		return f.arm_rc;
	}
	f.sink = *sink;
	f.armed = true;
	return 0;
}

static void fx_disarm(void *user)
{
	ARG_UNUSED(user);
	record(C_DISARM);
	f.armed = false;
}

/* ---- power-state port ---- */

static enum power_reset_cause fx_reset_cause(void *user)
{
	ARG_UNUSED(user);
	record(C_RESET_CAUSE);
	return f.cause;
}

static void fx_load(void *user, struct power_cap_store *out)
{
	ARG_UNUSED(user);
	record(C_STORE_READ);
	*out = f.retained;
}

static void fx_save(void *user, const struct power_cap_store *s)
{
	ARG_UNUSED(user);
	record(C_STORE_WRITE);
	f.last_written = *s;
	f.retained = *s;
	f.store_writes++;
}

/* ---- device-services port ---- */

static int fx_wdt_start(void *user)
{
	ARG_UNUSED(user);
	record(C_WDT_START);
	return f.wdt_rc;
}

static void fx_wdt_feed(void *user)
{
	ARG_UNUSED(user);
	record(C_WDT_FEED);
	f.feeds++;
}

static uint32_t fx_now(void *user)
{
	ARG_UNUSED(user);
	record(C_NOW);
	return f.now;
}

/* ---- logging utility ---- */

static void fx_log(enum app_event ev, uint32_t a, uint32_t b)
{
	if (f.n_events < NEVENTS) {
		f.events[f.n_events] = (struct rec_event){ev, a, b};
	}
	f.n_events++;
}

static uint32_t count_events(enum app_event ev)
{
	uint32_t n = 0U;

	for (uint32_t i = 0U; (i < f.n_events) && (i < NEVENTS); i++) {
		if (f.events[i].ev == ev) {
			n++;
		}
	}
	return n;
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	(void)memset(&f, 0, sizeof(f));
	(void)memset(&app, 0, sizeof(app)); /* no state from an earlier test */
	f.cc = true;
	f.supply = true;
	f.cause = POWER_RESET_POWER_ON;
	power_cap_store_clear(&f.retained);
	led_stub_reset();

	ports = (struct power_cap_ports){
		.supply = {
			.user = NULL,
			.prepare = fx_prepare,
			.advertised_high = fx_advertised_high,
			.supply_good = fx_supply_good,
			.arm = fx_arm,
			.disarm = fx_disarm,
		},
		.state = {
			.user = NULL,
			.reset_cause = fx_reset_cause,
			.load = fx_load,
			.save = fx_save,
		},
		.device = {
			.user = NULL,
			.wdt_start = fx_wdt_start,
			.wdt_feed = fx_wdt_feed,
			.now_ms = fx_now,
		},
		.log = fx_log,
	};
	cfg = (struct power_cap_config){
		.read_period_ms = 100U,
		.stable_reads = 6U,
		.reaction_ms = 100U,
		.latch_ms = 1U,
		.frame_ms = 50U,
		.backoff_s = 60U,
		.event_max = 3U,
		.event_window_s = 600U,
		.budget_ua = {46400U, 396400U, 896400U},
		.high_unlocked = false,
	};
	lcfg = (struct led_out_config){
		.i_ch_ua = {14400U, 14400U, 14400U},
		.i_dark_ua = 1200U,
		.n_led = 36U,
	};
}

ZTEST_SUITE(power_cap_app, NULL, NULL, before, NULL, NULL);

/* SW-007, SW-009: the boot order of the application through the ports. */
ZTEST(power_cap_app, test_boot_order_and_started_event)
{
	static const uint32_t expected[] = {C_DISARM,     C_CONFIGURE,   C_READ_SUPPLY, C_RESET_CAUSE,
					    C_STORE_READ, C_STORE_WRITE, C_WDT_START,  C_ARM};

	zassert_equal(power_cap_app_init(&app, &ports, &cfg, &lcfg), 0, "init");
	zassert_equal(f.n, ARRAY_SIZE(expected), "calls: %u", f.n);
	for (uint32_t i = 0U; (i < f.n) && (i < ARRAY_SIZE(expected)); i++) {
		zassert_equal(f.calls[i], expected[i], "call %u", i);
	}
	zassert_true(app.pc.inputs_valid, "inputs valid after init");
	zassert_true(f.armed, "edges armed");
	zassert_equal(led_stub.sends, 1U, "first frame is the dark frame (SW-011)");
	zassert_equal(f.n_events, 1U, "one event at start");
	zassert_equal(f.events[0].ev, APP_EVENT_STARTED, "started");
	zassert_equal(f.events[0].a, (uint32_t)POWER_RESET_POWER_ON, "reset cause");
	zassert_equal(f.events[0].b, 0U, "not locked");
}

/* The application refuses a null pointer or too many LEDs before it touches any port. */
ZTEST(power_cap_app, test_bad_arguments_are_refused_before_any_port_call)
{
	struct led_out_config big = lcfg;

	big.n_led = POWER_CAP_APP_MAX_LED + 1U;
	zassert_equal(power_cap_app_init(NULL, &ports, &cfg, &lcfg), -EINVAL, "no app");
	zassert_equal(power_cap_app_init(&app, NULL, &cfg, &lcfg), -EINVAL, "no ports");
	zassert_equal(power_cap_app_init(&app, &ports, NULL, &lcfg), -EINVAL, "no cfg");
	zassert_equal(power_cap_app_init(&app, &ports, &cfg, NULL), -EINVAL, "no led cfg");
	zassert_equal(power_cap_app_init(&app, &ports, &cfg, &big), -EINVAL, "too many LEDs");
	zassert_equal(f.n, 0U, "no port call");
}

/* The log port is optional: a NULL log starts the application and reports nothing. */
ZTEST(power_cap_app, test_missing_log_port_is_allowed)
{
	ports.log = NULL;
	zassert_equal(power_cap_app_init(&app, &ports, &cfg, &lcfg), 0, "init");
	zassert_true(app.pc.inputs_valid, "inputs valid");
	zassert_equal(f.n_events, 0U, "no event reaches the log");
	power_cap_app_pass(&app);
	zassert_equal(f.n_events, 0U, "no event in the pass either");
}

/* A pin configuration error stops the start before the watchdog and the edges. */
ZTEST(power_cap_app, test_configure_failure_stops_before_watchdog_and_edges)
{
	f.configure_rc = -ENODEV;
	zassert_equal(power_cap_app_init(&app, &ports, &cfg, &lcfg), -ENODEV, "rc");
	zassert_equal(f.n, 2U, "disarm, then configure: %u", f.n);
	zassert_equal(f.calls[0], C_DISARM, "disarm first");
	zassert_equal(f.calls[1], C_CONFIGURE, "configure second");
	zassert_false(f.armed, "not armed");
	zassert_false(app.pc.inputs_valid, "inputs stay invalid (SW-009)");
	zassert_equal(f.n_events, 0U, "no event");
}

/* A watchdog that does not start is reported with its error code and the inputs stay invalid. */
ZTEST(power_cap_app, test_watchdog_failure_is_reported_and_inputs_stay_invalid)
{
	f.wdt_rc = -ENODEV;
	zassert_equal(power_cap_app_init(&app, &ports, &cfg, &lcfg), -ENODEV, "rc");
	zassert_false(f.armed, "edges not armed without a watchdog (SW-010)");
	zassert_false(app.pc.inputs_valid, "inputs invalid");
	zassert_equal(f.n_events, 1U, "one event");
	zassert_equal(f.events[0].ev, APP_EVENT_WDT_START_FAILED, "event");
	zassert_equal((int)f.events[0].a, -ENODEV, "error code");
}

/* An edge that cannot be armed fails the start with the inputs invalid and no STARTED event.
 * The start disarms after the failure (the adapter may have installed some edges), and nothing
 * feeds the watchdog, so it resets into a known state (ADR-0040 failure contract, RV-039). */
ZTEST(power_cap_app, test_arm_failure_fails_the_start)
{
	f.arm_rc = -EIO;
	zassert_equal(power_cap_app_init(&app, &ports, &cfg, &lcfg), -EIO, "rc");
	zassert_false(app.pc.inputs_valid, "inputs invalid");
	zassert_equal(count_events(APP_EVENT_STARTED), 0U, "no started event");
	zassert_false(f.armed, "edges disarmed after a failed arm");
	zassert_equal(f.calls[f.n - 1U], C_DISARM, "disarm last");
	zassert_equal(f.feeds, 0U, "watchdog not fed");
}

/* led_out refuses a model whose sums could pass 32 bits: the start fails (SW-011).
 * ADR-0040 failure contract (owner decision 3, RV-039): the watchdog stays running and is not
 * fed, so the device resets about 8 s later; the edges are disarmed before the start returns. */
ZTEST(power_cap_app, test_led_out_refusal_fails_the_start)
{
	struct led_out_config big = lcfg;

	big.i_ch_ua[0] = 1000000U;
	zassert_equal(power_cap_app_init(&app, &ports, &cfg, &big), -EINVAL, "rc");
	zassert_false(app.pc.inputs_valid, "inputs invalid when led_out did not start");
	zassert_false(f.armed, "edges disarmed when led_out did not start");
	zassert_equal(f.calls[f.n - 1U], C_DISARM, "disarm is the last port call");
	zassert_equal(f.feeds, 0U, "watchdog not fed on a failed start");
	zassert_equal(count_events(APP_EVENT_STARTED), 0U, "no started event");
}

/* SW-010: the pass reads both inputs, takes the time and feeds the watchdog once. */
ZTEST(power_cap_app, test_pass_reads_inputs_and_feeds_watchdog_once)
{
	static const uint32_t expected[] = {C_READ_CC, C_READ_SUPPLY, C_NOW, C_WDT_FEED};

	zassert_equal(power_cap_app_init(&app, &ports, &cfg, &lcfg), 0, "init");
	f.n = 0U;
	f.now = 500U;
	power_cap_app_pass(&app);
	zassert_equal(f.n, ARRAY_SIZE(expected), "calls: %u", f.n);
	for (uint32_t i = 0U; (i < f.n) && (i < ARRAY_SIZE(expected)); i++) {
		zassert_equal(f.calls[i], expected[i], "call %u", i);
	}
	zassert_equal(f.feeds, 1U, "one feed");
}

/* SW-009: an edge from the supply port reaches the domain and latches; it does not feed or read. */
ZTEST(power_cap_app, test_edges_from_the_supply_port_latch_in_the_domain)
{
	zassert_equal(power_cap_app_init(&app, &ports, &cfg, &lcfg), 0, "init");
	zassert_true(f.armed, "armed");
	f.n = 0U;
	f.sink.on_edge(f.sink.ctx, POWER_EDGE_CC_LEAVES_HIGH);
	zassert_equal(app.pc.cc_seq, 1U, "CC edge latched");
	f.sink.on_edge(f.sink.ctx, POWER_EDGE_SUPPLY_OK_FALL);
	zassert_equal(app.pc.fall_seq, 1U, "supply fall latched");
	zassert_equal(f.last_written.supply_flag, 1U, "retained flag written from the edge");
	zassert_equal(f.n, 1U, "the supply fall makes one store write and nothing else (n=%u)", f.n);
	zassert_equal(f.calls[0], C_STORE_WRITE, "store write");
	zassert_equal(f.feeds, 0U, "an edge never feeds the watchdog");
}

/* SW-011: the cap changes through the loop; the log port sees the new level and budget. */
ZTEST(power_cap_app, test_cap_change_reaches_the_log_port)
{
	struct led_rgb full[36];
	uint8_t at_default;

	zassert_equal(power_cap_app_init(&app, &ports, &cfg, &lcfg), 0, "init");
	for (size_t i = 0U; i < ARRAY_SIZE(full); i++) {
		full[i] = (struct led_rgb){255U, 0U, 0U};
	}
	(void)led_out_submit(&app.lo, full);
	at_default = led_stub.last[0].r;
	for (uint32_t t = 0U; t < 1000U; t += 20U) {
		f.now = t;
		power_cap_app_pass(&app);
	}
	zassert_equal(power_cap_level(&app.pc), POWER_LEVEL_HIGH_LOCKED, "raised after six reads");
	zassert_true(count_events(APP_EVENT_CAP_CHANGED) >= 1U, "a cap event");
	zassert_true(led_stub.last[0].r > at_default, "the held frame is sent again, brighter");
}

/* SW-007: a third reset in the window locks the cap; the lock is reported once per start. */
ZTEST(power_cap_app, test_lock_is_reported_once)
{
	f.cause = POWER_RESET_WATCHDOG;
	for (int i = 0; i < 3; i++) {
		zassert_equal(power_cap_app_init(&app, &ports, &cfg, &lcfg), 0, "init %d", i);
	}
	zassert_equal(f.events[f.n_events - 1U].b, 1U, "started with the lock");
	power_cap_app_pass(&app);
	power_cap_app_pass(&app);
	zassert_equal(count_events(APP_EVENT_LOCKED), 1U, "locked event once");
	zassert_equal(power_cap_level(&app.pc), POWER_LEVEL_DEFAULT, "stays at DEFAULT");
}

/* SW-006: a domain config that cannot meet the reaction bound is refused by power_cap; only the
 * disarm of the old edges has run, and nothing is armed or sent. */
ZTEST(power_cap_app, test_bad_domain_config_stops_after_disarm)
{
	cfg.reaction_ms = 1U;
	zassert_equal(power_cap_app_init(&app, &ports, &cfg, &lcfg), -EINVAL, "rc");
	zassert_equal(f.n, 1U, "only the disarm: %u", f.n);
	zassert_equal(f.calls[0], C_DISARM, "disarm first");
	zassert_false(f.armed, "not armed");
	zassert_false(app.pc.inputs_valid, "inputs stay invalid");
	zassert_equal(led_stub.sends, 0U, "no frame sent");
}
