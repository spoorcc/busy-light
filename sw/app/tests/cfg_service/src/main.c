/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The save of settings in steps of the main loop (SW-023, SW-024, SW-025; TC-371 to TC-373): one
 * case for each row of the table in plan 33, section 4.3.
 */
#include <errno.h>
#include <string.h>
#include <zephyr/ztest.h>

#include "cfg/cfg_service.h"
#include "fake_flash.h"

#define PASS_MS 10U
#define FILLER 9U

static struct fake_flash f;
static uint32_t now;
static uint8_t big[CFG_PAYLOAD_MAX];

/* One pass of the main loop, with the limits of SW-024. */
static void step(void)
{
	uint32_t writes = f.writes;
	uint32_t erases = f.erases;
	uint32_t work = f.work;

	now += PASS_MS;
	cfg_service_step(now);
	zassert_true((f.writes - writes) <= 1U, "two writes in a pass");
	zassert_true((f.work - work) <= CFG_PIECE, "a write above 64 bytes");
	zassert_equal(f.erases, erases, "an erase in operation");
	zassert_false(f.misuse);
}

static void run_ms(uint32_t ms)
{
	for (uint32_t i = 0U; i < (ms / PASS_MS); i++) {
		step();
	}
}

/* Steps until the state is not CFG_PENDING. The time that it took. */
static uint32_t settle(void)
{
	uint32_t from = now;

	while ((cfg_service_state(CFG_SETTINGS) == CFG_PENDING) && ((now - from) < 60000U)) {
		step();
	}
	return now - from;
}

static int restart(void)
{
	fake_power_on(&f);
	return cfg_service_init(CFG_SETTINGS, &f.api);
}

static int set(const char *name)
{
	return cfg_service_set(CFG_SETTINGS, CFG_ID_FLOW, name, strlen(name));
}

static void expect(const char *name)
{
	char got[33] = {0};
	int n = cfg_service_get(CFG_SETTINGS, CFG_ID_FLOW, got, sizeof(got) - 1U);

	if (name == NULL) {
		zassert_equal(n, -ENOENT, "%d %s", n, got);
	} else {
		zassert_equal(n, (int)strlen(name), "%d", n);
		zassert_mem_equal(got, name, strlen(name));
	}
}

static bool in_flash(const char *text)
{
	for (uint32_t i = 0U; i < (FAKE_SIZE - strlen(text)); i++) {
		if (memcmp(&f.mem[i], text, strlen(text)) == 0) {
			return true;
		}
	}
	return false;
}

static void before(void *fixture)
{
	ARG_UNUSED(fixture);
	fake_init(&f, 0x13579BU);
	now = 0xFFFFF000U; /* the clock goes through 0 in each test */
	zassert_equal(cfg_service_init(CFG_SETTINGS, &f.api), -ENOENT);
	zassert_equal(cfg_service_init(CFG_CONNECTION, NULL), -EIO); /* only its own tests use it */
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
}

ZTEST(cfg_service, test_save_and_start)
{
	uint32_t writes = f.writes;

	expect(NULL);
	zassert_ok(set("level-gauge"));
	expect("level-gauge");
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_PENDING);
	run_ms(200U);
	zassert_equal(f.writes, writes, "nothing before 200 ms");
	zassert_true(settle() <= 100U);
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	zassert_ok(restart());
	expect("level-gauge");
	zassert_equal(f.erases, 0U);
	run_ms(3000U);
	zassert_equal(f.writes, 0U, "no save without a change");
}

ZTEST(cfg_service, test_equal_value)
{
	zassert_ok(set("a"));
	(void)settle();
	zassert_ok(set("a"));
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	/* back to the saved value before the save: no write */
	uint32_t writes = f.writes;

	zassert_ok(set("b"));
	step();
	zassert_ok(set("a"));
	(void)settle();
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	zassert_equal(f.writes, writes);
	/* deleted */
	zassert_ok(cfg_service_set(CFG_SETTINGS, CFG_ID_FLOW, NULL, 0U));
	(void)settle();
	zassert_ok(restart());
	expect(NULL);
}

/* At the latest 2 s after the first change. */
ZTEST(cfg_service, test_changes_all_the_time)
{
	char name[2] = "a";
	uint32_t writes = f.writes;
	uint32_t first = 0U;

	for (uint32_t t = 0U; t < 10000U; t += 100U) {
		name[0] = (char)('a' + ((t / 100U) % 26U));
		zassert_ok(set(name));
		run_ms(100U);
		if ((first == 0U) && (f.writes != writes)) {
			first = t + 100U;
		}
	}
	zassert_true((first > 1900U) && (first <= 2100U), "%u", first);
	(void)settle();
	zassert_ok(restart());
	expect(name);
}

/* A change in each step of a save. */
ZTEST(cfg_service, test_change_during_a_save)
{
	(void)memset(big, 0x33, sizeof(big));
	for (uint32_t steps = 20U; steps < 50U; steps++) {
		before(NULL);
		zassert_ok(cfg_service_set(CFG_SETTINGS, FILLER, big, 600U));
		zassert_ok(set("one"));
		run_ms(steps * PASS_MS);
		zassert_ok(set("two"));
		zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_PENDING);
		expect("two");
		uint32_t t = settle();

		zassert_true(t <= 800U, "%u: %u ms", steps, t);
		zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
		zassert_ok(restart());
		expect("two");
		zassert_equal(cfg_service_get(CFG_SETTINGS, FILLER, big, sizeof(big)), 600);
	}
}

/* One error in each call of a save, or one bit that is not written: the next attempt is good. */
ZTEST(cfg_service, test_one_error)
{
	for (uint32_t call = 1U; call <= 8U; call++) {
		before(NULL);
		zassert_ok(set("old"));
		(void)settle();
		zassert_ok(set("new"));
		run_ms(200U);
		f.fail_call = f.calls + call;
		uint32_t t = settle();

		zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
		zassert_equal(t >= 1000U, call <= 5U, "call %u: %u ms", call, t);
		zassert_ok(restart());
		expect("new");
	}
	before(NULL);
	f.drop_at = 32U + 32U + 16U;
	zassert_ok(set("new"));
	zassert_true(settle() >= 1000U);
	zassert_ok(restart());
	expect("new");
}

ZTEST(cfg_service, test_three_errors_then_a_change)
{
	zassert_ok(set("old"));
	(void)settle();
	for (uint32_t i = 0U; i < 2U; i++) {
		f.bad_write = true;
		zassert_ok(set("new"));
		uint32_t t = settle();

		zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_FAILED);
		zassert_true((t >= 2000U) && (t <= 2600U), "%u ms", t);
		uint32_t writes = f.writes;

		run_ms(5000U);
		zassert_equal(f.writes, writes, "it does not try for ever");
		expect("new");
	}
	/* the same value again counts as a change here */
	f.bad_write = false;
	zassert_ok(set("new"));
	step();
	(void)settle();
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	zassert_ok(restart());
	expect("new");
}

ZTEST(cfg_service, test_full)
{
	uint32_t n = 0U;

	(void)memset(big, 0x44, sizeof(big));
	while (cfg_service_state(CFG_SETTINGS) == CFG_SAVED) {
		n++;
		(void)memcpy(big, &n, sizeof(n));
		zassert_ok(cfg_service_set(CFG_SETTINGS, FILLER, big, CFG_PAYLOAD_MAX - 40U));
		(void)settle();
	}
	zassert_equal(n, 14U);
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_FULL);
	zassert_equal(set("x"), -EAGAIN);
	expect(NULL);
	zassert_ok(cfg_service_set(CFG_SETTINGS, FILLER, big, CFG_PAYLOAD_MAX - 40U),
		   "equal: no change");
	zassert_ok(restart());
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	zassert_ok(set("x"));
	zassert_equal(cfg_service_set(CFG_SETTINGS, FILLER + 1U, big, 100U), -ENOSPC);
	(void)settle();
	/* full again, then a wipe */
	while (cfg_service_state(CFG_SETTINGS) == CFG_SAVED) {
		n++;
		(void)memcpy(big, &n, sizeof(n));
		zassert_ok(cfg_service_set(CFG_SETTINGS, FILLER, big, CFG_PAYLOAD_MAX - 40U));
		(void)settle();
	}
	zassert_ok(cfg_service_wipe(CFG_SETTINGS));
	(void)settle();
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_WIPED);
}

/* A change at the last place, in each step: refused, or saved. */
ZTEST(cfg_service, test_change_at_the_last_place)
{
	static struct fake_flash full;

	(void)memset(big, 0x55, sizeof(big));
	for (uint32_t n = 1U; n <= 13U; n++) {
		(void)memcpy(big, &n, sizeof(n));
		zassert_ok(cfg_service_set(CFG_SETTINGS, FILLER, big, CFG_PAYLOAD_MAX - 40U));
		(void)settle();
	}
	zassert_equal(f.erases, CFG_SECTORS);
	full = f;
	for (uint32_t steps = 0U; steps < 70U; steps++) {
		/* the same state again: 13 saves */
		before(NULL);
		for (uint32_t n = 1U; n <= 13U; n++) {
			(void)memcpy(big, &n, sizeof(n));
			zassert_ok(
			    cfg_service_set(CFG_SETTINGS, FILLER, big, CFG_PAYLOAD_MAX - 40U));
			(void)settle();
		}
		zassert_mem_equal(f.mem, full.mem, sizeof(f.mem));
		zassert_ok(set("last"));
		run_ms(steps * PASS_MS);
		int rc = set("more");

		zassert_true((rc == 0) || (rc == -EAGAIN));
		(void)settle();
		zassert_not_equal(cfg_service_state(CFG_SETTINGS), CFG_FAILED);
		zassert_ok(restart());
		expect((rc == 0) ? "more" : "last");
	}
}

/* A wipe in each step of a save, and in RETRY and FAILED. */
static void wipe_and_check(void)
{
	zassert_ok(cfg_service_wipe(CFG_SETTINGS));
	expect(NULL);
	zassert_equal(set("late"), -ESHUTDOWN);
	(void)settle();
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_WIPED);
	zassert_equal(set("late"), -ESHUTDOWN);
	zassert_ok(cfg_service_wipe(CFG_SETTINGS));
	uint32_t writes = f.writes;

	run_ms(3000U);
	zassert_equal(f.writes, writes);
	zassert_equal(restart(), -ENOENT);
	expect(NULL);
	zassert_false(in_flash("secret"));
	zassert_ok(set("after"));
	(void)settle();
	zassert_ok(restart());
	expect("after");
}

ZTEST(cfg_service, test_wipe_at_each_step)
{
	for (uint32_t steps = 0U; steps < 40U; steps++) {
		before(NULL);
		zassert_ok(set("secret1"));
		(void)settle();
		zassert_ok(set("secret2"));
		run_ms(steps * PASS_MS);
		wipe_and_check();
	}
}

ZTEST(cfg_service, test_wipe_after_errors)
{
	zassert_ok(set("secret1"));
	f.bad_write = true;
	run_ms(500U);
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_PENDING); /* RETRY */
	f.bad_write = false;
	wipe_and_check();

	f.bad_write = true;
	zassert_ok(set("secret2"));
	(void)settle();
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_FAILED);
	f.bad_write = false;
	wipe_and_check();
}

/* Rule 11: the first part goes alone, and the last part only after the check. */
ZTEST(cfg_service, test_order_of_the_parts)
{
	static const uint8_t blank[64] = {[0 ... 63] = 0xFF};
	uint32_t at = 32U;

	zassert_ok(set("abc"));
	while (f.mem[at] == 0xFFU) {
		step();
	}
	zassert_mem_equal(&f.mem[at], "LMNS", 4U);
	zassert_mem_equal(&f.mem[at + 32U], blank, 32U);
	step();
	zassert_mem_equal(&f.mem[at + 32U], "LMN1", 4U);
	f.mem[at + 32U + 16U] ^= 1U; /* a wrong bit before the check */
	(void)settle();
	zassert_mem_equal(&f.mem[at + 64U], blank, 32U, "no last part");
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	zassert_ok(restart());
	expect("abc");
}

/* A failed save is not a failed wipe: the caller sees CFG_PENDING until the wipe is in force. */
ZTEST(cfg_service, test_wipe_directly_after_a_failed_save)
{
	f.bad_write = true;
	zassert_ok(set("secret"));
	(void)settle();
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_FAILED);
	f.bad_write = false;
	zassert_ok(cfg_service_wipe(CFG_SETTINGS));
	for (uint32_t i = 0U; (i < 100U) && (cfg_service_state(CFG_SETTINGS) != CFG_WIPED); i++) {
		zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_PENDING);
		step();
	}
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_WIPED);
}

ZTEST(cfg_service, test_value_that_looks_like_an_image)
{
	zassert_equal(set("LMN1"), -EINVAL);
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	expect(NULL);
}

/* A sector that never erases is only a message; the store works. */
ZTEST(cfg_service, test_stuck_sector)
{
	(void)memset(&f.mem[5U * CFG_SECTOR_SIZE], 0, 64U);
	fake_power_on(&f);
	f.bad_erase = BIT(5);
	zassert_equal(cfg_service_init(CFG_SETTINGS, &f.api), -ENOENT);
	zassert_ok(set("a"));
	(void)settle();
	zassert_ok(restart());
	expect("a");
}

/* A wipe tries again more than three times, until there is no place. */
ZTEST(cfg_service, test_wipe_without_a_place)
{
	zassert_ok(set("secret"));
	(void)settle();
	f.bad_write = true;
	zassert_ok(cfg_service_wipe(CFG_SETTINGS));
	uint32_t t = settle();

	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_FAILED);
	zassert_true((t >= 8000U) && (t < 10000U), "%u", t);
	run_ms(3000U);
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_FAILED);
	zassert_ok(restart(), "the wipe was not reported");
	expect("secret");
}

ZTEST(cfg_service, test_locked_and_not_clean)
{
	zassert_ok(set("secret"));
	(void)settle();
	for (uint32_t kind = 0U; kind < 2U; kind++) {
		if (kind == 0U) {
			fake_power_on(&f);
			f.bad_read = BIT(3);
			zassert_equal(cfg_service_init(CFG_SETTINGS, &f.api), -EIO);
		} else {
			zassert_equal(cfg_service_init(CFG_SETTINGS, NULL), -EIO);
		}
		zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_LOCKED);
		expect(NULL);
		zassert_equal(set("x"), -EROFS);
		zassert_equal(cfg_service_wipe(CFG_SETTINGS), -EROFS);
		run_ms(3000U);
	}
	zassert_ok(restart());
	expect("secret");

	zassert_ok(cfg_service_wipe(CFG_SETTINGS));
	(void)settle();
	/* the wipe is behind the settings, in sector 0: the start must erase it */
	fake_power_on(&f);
	f.bad_erase = BIT(0);
	zassert_equal(cfg_service_init(CFG_SETTINGS, &f.api), -ENOTEMPTY);
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_UNCLEAN);
	expect(NULL);
	zassert_equal(set("x"), -EROFS);
	zassert_equal(cfg_service_wipe(CFG_SETTINGS), -EROFS);
	run_ms(3000U);
	zassert_equal(restart(), -ENOENT);
	zassert_false(in_flash("secret"));
}

/* Rule 14: only the correct records stay, and the next change saves them. */
ZTEST(cfg_service, test_damaged_records)
{
	size_t size = 0U;
	uint32_t at = 0U;
	size_t len = 0U;
	static struct cfg_store st;
	static uint8_t slot[CFG_SLOT_MAX];
	static uint8_t payload[CFG_PAYLOAD_MAX];

	zassert_equal(cfg_store_start(&st, &f.api, payload, &len), -ENOENT);
	(void)memcpy(&slot[CFG_HEAD],
		     "\x01\x00\x03\x00"
		     "abc\0"
		     "\x02\x00\xFF\x00"
		     "xxxx",
		     16U);
	zassert_ok(cfg_store_begin(&st, slot, 16U, false, &at, &size));
	zassert_ok(f.api.write(&f, at, slot, size));
	zassert_ok(restart());
	expect("abc");
	zassert_ok(set("abc"));
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	zassert_ok(set("abd"));
	zassert_ok(set("abc"));
	(void)settle();
	zassert_true(f.writes > 0U, "the payload in the flash is not this one");
	zassert_ok(restart());
	expect("abc");
}

/* ---- two areas (SW-024, SW-029; plan 38, M1) ---- */

static struct fake_flash g;

/* One pass, with the limits of SW-024 for both areas together. True: a write of the second. */
static bool step_both(void)
{
	uint32_t first = f.writes;
	uint32_t second = g.writes;
	uint32_t work = f.work + g.work;

	now += PASS_MS;
	cfg_service_step(now);
	zassert_true(((f.writes - first) + (g.writes - second)) <= 1U, "two writes in a pass");
	zassert_true(((f.work + g.work) - work) <= CFG_PIECE, "a write above 64 bytes");
	return g.writes != second;
}

static void settle_both(void)
{
	for (uint32_t i = 0U; (i < 1000U) && ((cfg_service_state(CFG_SETTINGS) == CFG_PENDING) ||
					      (cfg_service_state(CFG_CONNECTION) == CFG_PENDING));
	     i++) {
		(void)step_both();
	}
}

static void second_area(void)
{
	fake_init(&g, 0x2468U);
	zassert_equal(cfg_service_init(CFG_CONNECTION, &g.api), -ENOENT);
	(void)memset(big, 0x66, sizeof(big));
}

ZTEST(cfg_service, test_two_areas_change_together)
{
	uint32_t from;

	second_area();
	zassert_ok(set("abc"));
	zassert_ok(cfg_service_set(CFG_CONNECTION, CFG_ID_CONNECTION, big, 1900U));
	zassert_equal(cfg_service_get(CFG_SETTINGS, CFG_ID_CONNECTION, big, sizeof(big)), -ENOENT);
	from = now;
	while (cfg_service_state(CFG_SETTINGS) == CFG_PENDING) {
		(void)step_both();
	}
	zassert_true((now - from) < 500U, "the short one does not wait for the long one");
	settle_both();
	zassert_equal(cfg_service_state(CFG_CONNECTION), CFG_SAVED);
	zassert_ok(restart());
	fake_power_on(&g);
	zassert_ok(cfg_service_init(CFG_CONNECTION, &g.api));
	expect("abc");
	zassert_equal(cfg_service_get(CFG_CONNECTION, CFG_ID_CONNECTION, big, sizeof(big)), 1900);
}

/* A power cut after each pass: each area has its old or its new value. */
ZTEST(cfg_service, test_two_areas_and_a_power_cut)
{
	uint32_t old = 0U;
	uint32_t new = 0U;

	for (uint32_t passes = 0U; passes < 130U; passes++) {
		before(NULL);
		second_area();
		zassert_ok(set("old"));
		(void)memset(big, 'o', sizeof(big));
		zassert_ok(cfg_service_set(CFG_CONNECTION, CFG_ID_CONNECTION, big, 1000U));
		settle_both();
		zassert_ok(set("new"));
		(void)memset(big, 'n', sizeof(big));
		zassert_ok(cfg_service_set(CFG_CONNECTION, CFG_ID_CONNECTION, big, 1900U));
		for (uint32_t i = 0U; i < passes; i++) {
			(void)step_both();
		}
		zassert_ok(restart());
		fake_power_on(&g);
		zassert_ok(cfg_service_init(CFG_CONNECTION, &g.api));
		int n = cfg_service_get(CFG_CONNECTION, CFG_ID_CONNECTION, big, sizeof(big));
		char name[4] = {0};

		zassert_true((n == 1000) || (n == 1900), "%d", n);
		old += (n == 1000) ? 1U : 0U;
		new += (n == 1900) ? 1U : 0U;
		for (int i = 0; i < n; i++) {
			zassert_equal(big[i], (n == 1000) ? 'o' : 'n', "a mixture");
		}
		zassert_equal(cfg_service_get(CFG_SETTINGS, CFG_ID_FLOW, name, 3U), 3);
		zassert_true((strcmp(name, "old") == 0) || (strcmp(name, "new") == 0));
	}
	zassert_true((old > 0U) && (new > 0U));
}

ZTEST(cfg_service, test_the_areas_do_not_share_errors_or_a_wipe)
{
	second_area();
	zassert_ok(set("abc"));
	zassert_ok(cfg_service_set(CFG_CONNECTION, CFG_ID_CONNECTION, "secret", 6U));
	g.bad_write = true;
	settle_both();
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	zassert_equal(cfg_service_state(CFG_CONNECTION), CFG_FAILED);
	g.bad_write = false;
	zassert_ok(cfg_service_wipe(CFG_CONNECTION));
	settle_both();
	zassert_equal(cfg_service_state(CFG_CONNECTION), CFG_WIPED);
	zassert_ok(set("abd"));
	settle_both();
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	zassert_equal(cfg_service_init(CFG_CONNECTION, NULL), -EIO);
	expect("abd");
	zassert_ok(set("abe"));
	settle_both();
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	zassert_equal(cfg_service_state(CFG_CONNECTION), CFG_LOCKED);
}

/* Plan 39 N15 */
ZTEST(cfg_service, test_more_records_together)
{
	struct cfg_change c[] = {{CFG_ID_WIFI, "home", 4U}, {CFG_ID_WEB_PASSWORD, "hash", 4U}};
	char got[8] = {0};
	uint32_t cuts = 0U;
	uint32_t first;

	zassert_ok(set("flow"));
	(void)settle();
	first = f.work;
	zassert_ok(cfg_service_set_all(CFG_SETTINGS, c, 2U));
	(void)settle();
	/* a power cut at each moment of the save: both records or none */
	for (uint32_t cut = 1U; cut <= (f.work - first); cut += 7U) {
		struct fake_flash all = f;
		bool wifi;
		bool password;

		fake_init(&f, 500U + cut);
		zassert_equal(cfg_service_init(CFG_SETTINGS, &f.api), -ENOENT);
		zassert_ok(set("flow"));
		(void)settle();
		f.cut_at = f.work + cut;
		zassert_ok(cfg_service_set_all(CFG_SETTINGS, c, 2U));
		run_ms(500U);
		(void)restart();
		expect("flow");
		wifi = cfg_service_get(CFG_SETTINGS, CFG_ID_WIFI, got, sizeof(got)) == 4;
		password =
		    cfg_service_get(CFG_SETTINGS, CFG_ID_WEB_PASSWORD, got, sizeof(got)) == 4;
		zassert_equal(wifi, password, "cut %u", cut);
		cuts += wifi ? 0U : 1U;
		f = all;
		f.api.user = &f;
	}
	zassert_true(cuts > 10U);
	zassert_ok(restart());
	/* the second one is refused: the first is as before, and there is nothing to save */
	c[0].from = "away";
	c[1].from = "LMN1";
	zassert_equal(cfg_service_set_all(CFG_SETTINGS, c, 2U), -EINVAL);
	zassert_equal(cfg_service_get(CFG_SETTINGS, CFG_ID_WIFI, got, sizeof(got)), 4);
	zassert_mem_equal(got, "home", 4U);
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	/* equal values are no change; one other value is one */
	c[0].from = "home";
	c[1].from = "hash";
	zassert_ok(cfg_service_set_all(CFG_SETTINGS, c, 2U));
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	c[1].from = "hasH";
	zassert_ok(cfg_service_set_all(CFG_SETTINGS, c, 2U));
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_PENDING);
}

ZTEST_SUITE(cfg_service, NULL, NULL, before, NULL, NULL);
