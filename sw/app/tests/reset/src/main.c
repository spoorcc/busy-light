/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-391 (SYS-041, SYS-017, SYS-019; ADR-0039, ADR-0049; plan 39 section 4.7, N9): both resets,
 * with a power cut in each unit of work of the flash, and with stores that are full, locked or
 * damaged. The store and the records are real.
 */
#include <errno.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "cfg/cfg_records.h"
#include "fake_flash.h"
#include "reset.h"

#define OLD "ABCDEFGHJKLMNPQR" /* the passphrase on the label */
#define SECRET "topsecret-"    /* in each value that must go */
#define TEXT_MAX 32U
#define LAST_NUMBER 0xF0000000U /* SEQUENCE_MAX of cfg_store.c */

static struct fake_flash settings, identity, connection;

/* One supply: when it goes, it goes for the three areas. */
static bool off(void) { return settings.off || identity.off || connection.off; }
static int all_read(void *user, uint32_t at, void *to, size_t len)
{
	struct fake_flash *f = user;

	return off() ? -EIO : f->api.read(f, at, to, len);
}
static int all_write(void *user, uint32_t at, const void *from, size_t len)
{
	struct fake_flash *f = user;

	return off() ? -EIO : f->api.write(f, at, from, len);
}
static int all_erase(void *user, uint32_t at, size_t len)
{
	struct fake_flash *f = user;

	return off() ? -EIO : f->api.erase(f, at, len);
}
static const struct cfg_flash areas[] = {{all_read, all_write, all_erase, &settings},
					 {all_read, all_write, all_erase, &identity},
					 {all_read, all_write, all_erase, &connection}};
static const struct app_flash flash = {&areas[0], &areas[1], &areas[2]};
static uint8_t slot[CFG_SLOT_MAX];
static uint8_t room[CFG_SLOT_MAX];
static uint32_t passes, recorded;
/* The settings have no copy of the passphrase, and the store of the identity has no number left, so
 * it is erased before it takes the new image. */
static bool one_copy;

static void pass(void) { passes++; }
static void is_recorded(void) { recorded++; }
static const struct reset_tools tools = {slot, pass, is_recorded};

/* ---- one area ---- */

static size_t fill(uint8_t *p, size_t len, uint16_t id, const char *text)
{
	int rc = cfg_records_set(p, len, id, text, strlen(text));

	zassert_true(rc > 0, "%d", rc);
	return (size_t)rc;
}

static void store(struct fake_flash *f, size_t len)
{
	struct cfg_store s;
	uint8_t *p = &room[CFG_HEAD];
	uint8_t kept[256];
	size_t old;

	zassert_true(len <= sizeof(kept));
	(void)memcpy(kept, p, len);
	(void)cfg_store_start(&s, &f->api, p, &old);
	(void)memcpy(p, kept, len);
	if (one_copy && (f == &identity)) {
		s.sequence = LAST_NUMBER - 1U;
	}
	zassert_ok(cfg_store_put(&s, room, len));
}

static void store_settings(void)
{
	uint8_t *p = &room[CFG_HEAD];
	size_t len = fill(p, 0U, CFG_ID_FLOW, SECRET "flow");

	len = fill(p, len, CFG_ID_WIFI, SECRET "wifi");
	len = fill(p, len, CFG_ID_WEB_PASSWORD, SECRET "web");
	len = fill(p, len, CFG_ID_MARK_KEY, SECRET "mark");
	len = fill(p, len, CFG_ID_DEVICE_NAME, SECRET "name");
	len = fill(p, len, CFG_ID_NEW_TOKEN, SECRET "token");
	if (!one_copy) {
		len = fill(p, len, CFG_ID_FALLBACK_PASSPHRASE, OLD);
	}
	store(&settings, len);
}

static void store_identity(void)
{
	uint8_t *p = &room[CFG_HEAD];
	size_t len = fill(p, 0U, CFG_ID_PRIVATE_KEY, SECRET "key");

	len = fill(p, len, CFG_ID_CERTIFICATE, SECRET "cert");
	len = fill(p, len, CFG_ID_PUSH_TOKEN, SECRET "push");
	len = fill(p, len, CFG_ID_PASSPHRASE, OLD);
	store(&identity, len);
}

/* A device in use: more than one image in each area. */
static void in_use(void)
{
	fake_init(&settings, 1U);
	fake_init(&identity, 2U);
	fake_init(&connection, 3U);
	for (uint32_t i = 0U; i < 3U; i++) {
		store_settings();
		store_identity();
		store(&connection, fill(&room[CFG_HEAD], 0U, CFG_ID_CONNECTION, SECRET "jenkins"));
	}
	recorded = 0U;
}

/* "": no such record. */
static const char *value(struct fake_flash *f, uint16_t id)
{
	static char text[TEXT_MAX];
	struct cfg_store s;
	size_t len = 0U;

	(void)memset(text, 0, sizeof(text));
	(void)cfg_store_start(&s, &f->api, &room[CFG_HEAD], &len);
	(void)cfg_records_get(&room[CFG_HEAD], len, id, text, sizeof(text) - 1U);
	return text;
}

static bool in_flash(const struct fake_flash *f, const char *text)
{
	for (size_t i = 0U; i < (sizeof(f->mem) - strlen(text)); i++) {
		if (memcmp(&f->mem[i], text, strlen(text)) == 0) {
			return true;
		}
	}
	return false;
}

/* ---- what must be true after a reset ---- */

static void expect_passphrase(void)
{
	bool there = strcmp(value(&identity, CFG_ID_PASSPHRASE), OLD) == 0;

	there |= strcmp(value(&settings, CFG_ID_FALLBACK_PASSPHRASE), OLD) == 0;
	zassert_true(there, "the passphrase of the label is lost");
}

static void expect_setup(void)
{
	zassert_str_equal(value(&settings, CFG_ID_FLOW), SECRET "flow");
	zassert_str_equal(value(&settings, CFG_ID_DEVICE_NAME), SECRET "name");
	zassert_str_equal(value(&settings, CFG_ID_WIFI), "");
	zassert_str_equal(value(&settings, CFG_ID_WEB_PASSWORD), "");
	zassert_str_equal(value(&settings, CFG_ID_MARK_KEY), "");
	zassert_str_equal(value(&settings, CFG_ID_RESET), "");
	zassert_false(in_flash(&settings, SECRET "wifi"));
	zassert_false(in_flash(&settings, SECRET "web"));
	zassert_false(in_flash(&settings, SECRET "mark"));
	zassert_str_equal(value(&identity, CFG_ID_PUSH_TOKEN), SECRET "push");
	zassert_str_equal(value(&connection, CFG_ID_CONNECTION), SECRET "jenkins");
	expect_passphrase();
}

static void expect_factory(void)
{
	zassert_false(in_flash(&settings, SECRET));
	zassert_false(in_flash(&identity, SECRET));
	zassert_false(in_flash(&connection, SECRET));
	zassert_str_equal(value(&settings, CFG_ID_RESET), "");
	zassert_str_equal(value(&identity, CFG_ID_PASSPHRASE), OLD);
	expect_passphrase();
}

static int reset(enum reset_kind kind) { return reset_complete(&flash, kind, &tools); }

static void before(void *unused)
{
	ARG_UNUSED(unused);
	one_copy = false;
	in_use();
}

ZTEST(reset, test_nothing_to_do)
{
	uint32_t writes = settings.writes;

	zassert_ok(reset(RESET_NONE));
	zassert_equal(settings.writes, writes);
	zassert_equal(recorded, 0U);
	zassert_str_equal(value(&settings, CFG_ID_WIFI), SECRET "wifi");
	for (size_t i = 0U; i < sizeof(slot); i++) {
		zassert_equal(slot[i], 0U, "no secret stays in the buffer");
	}
}

ZTEST(reset, test_setup_again)
{
	zassert_ok(reset(RESET_SETUP));
	expect_setup();
	zassert_equal(recorded, 1U);
	zassert_ok(reset(RESET_SETUP), "again");
	expect_setup();
}

ZTEST(reset, test_the_factory_reset)
{
	zassert_ok(reset(RESET_FACTORY));
	expect_factory();
	zassert_true(passes > 5U, "the watchdog");
	zassert_ok(reset(RESET_FACTORY), "again");
	expect_factory();
}

/* The power goes in one unit of one area. The word is gone when the flash has the reset, and the
 * next start completes it. With weak bits also: they read as 0 or 1 by chance. */
static struct {
	uint32_t old; /* starts after a cut that found the old settings, */
	uint32_t new; /* and those that did a part of the reset */
} after;

static void with_cuts(struct fake_flash *area, enum reset_kind kind, bool weak, uint32_t step)
{
	bool more = true;

	for (uint32_t at = weak ? 1U : 0U; more; at += step) {
		in_use();
		area->weak_bits = weak;
		area->cut_at = area->work + at;
		(void)reset(kind);
		more = area->off;
		fake_power_on(&settings);
		fake_power_on(&identity);
		fake_power_on(&connection);
		expect_passphrase();
		/* the word stays until the flash has the reset, if the power did not go */
		zassert_ok(reset(RESET_NONE), "unit %u", at);
		if (strcmp(value(&settings, CFG_ID_WIFI), "") != 0) {
			after.old++;
			zassert_equal(recorded, 0U, "unit %u: the reset is forgotten", at);
			zassert_str_equal(value(&settings, CFG_ID_WIFI), SECRET "wifi");
			zassert_str_equal(value(&connection, CFG_ID_CONNECTION), SECRET "jenkins");
			expect_passphrase();
			continue;
		}
		after.new ++;
		if (kind == RESET_SETUP) {
			expect_setup();
		} else {
			expect_factory();
		}
		zassert_false(settings.misuse || identity.misuse || connection.misuse);
	}
}

static void with_all_cuts(struct fake_flash *area, enum reset_kind kind)
{
	(void)memset(&after, 0, sizeof(after));
	with_cuts(area, kind, false, 1U);
	with_cuts(area, kind, true, 3U);
	zassert_true(after.new > 100U, "%u", after.new);
}

ZTEST(reset, test_cuts_in_setup_again)
{
	with_all_cuts(&settings, RESET_SETUP);
	zassert_true(after.old > 0U);
}
ZTEST(reset, test_cuts_in_the_settings) { with_all_cuts(&settings, RESET_FACTORY); }
ZTEST(reset, test_cuts_in_the_identity) { with_all_cuts(&identity, RESET_FACTORY); }
ZTEST(reset, test_cuts_with_one_copy_of_the_passphrase)
{
	one_copy = true;
	with_all_cuts(&identity, RESET_FACTORY);
}
ZTEST(reset, test_cuts_in_the_connection) { with_all_cuts(&connection, RESET_FACTORY); }

/* The stronger of the two counts: the one of the button, or the one that did not complete. */
ZTEST(reset, test_two_resets)
{
	uint8_t *p = &room[CFG_HEAD];
	static const uint8_t kinds[] = {RESET_SETUP, RESET_FACTORY, 77U};

	for (size_t i = 0U; i < ARRAY_SIZE(kinds); i++) {
		size_t len;

		in_use();
		len = fill(p, 0U, CFG_ID_WIFI, SECRET "wifi");
		len = (size_t)cfg_records_set(p, len, CFG_ID_RESET, &kinds[i], 1U);
		store(&settings, len);
		zassert_ok(reset(RESET_SETUP));
		zassert_str_equal(value(&settings, CFG_ID_WIFI), "");
		if (kinds[i] == (uint8_t)RESET_SETUP) {
			zassert_str_equal(value(&connection, CFG_ID_CONNECTION), SECRET "jenkins");
		} else {
			expect_factory();
		}
	}
}

/* A locked store: "setup again" changes nothing, and the factory reset is the way out. */
ZTEST(reset, test_a_locked_store)
{
	settings.bad_read = 0xFFU;
	zassert_equal(reset(RESET_SETUP), -EIO);
	zassert_equal(recorded, 0U);
	settings.bad_read = 0U;
	zassert_str_equal(value(&settings, CFG_ID_WIFI), SECRET "wifi");
	settings.fail_call = settings.calls + 1U; /* the reads of the start only */
	settings.fail_count = 3U;
	zassert_ok(reset(RESET_FACTORY));
	fake_power_on(&settings);
	expect_factory();
}

/* The sector of an old image cannot be erased: each start tries again, and nothing says "done". */
ZTEST(reset, test_a_sector_that_cannot_be_erased)
{
	settings.bad_erase = 0xFFU;
	zassert_equal(reset(RESET_FACTORY), -ENOTEMPTY);
	zassert_equal(recorded, 1U);
	zassert_equal(reset(RESET_NONE), -ENOTEMPTY, "the flash remembers it");
	expect_passphrase();
	settings.bad_erase = 0U;
	zassert_ok(reset(RESET_NONE));
	expect_factory();
	in_use();
	connection.bad_erase = 0xFFU;
	zassert_equal(reset(RESET_FACTORY), -ENOTEMPTY);
	zassert_equal(reset(RESET_NONE), -ENOTEMPTY);
	zassert_false(in_flash(&identity, SECRET), "the other areas are clean");
	zassert_false(in_flash(&settings, SECRET));
	connection.bad_erase = 0U;
	zassert_ok(reset(RESET_NONE));
	expect_factory();
}

ZTEST(reset, test_the_flash_of_the_identity_is_damaged)
{
	(void)memset(identity.mem, 0, sizeof(identity.mem));
	zassert_ok(reset(RESET_FACTORY));
	expect_factory(); /* from the second copy */
	/* and when both are gone the start makes a new one */
	fake_init(&settings, 1U);
	fake_init(&identity, 2U);
	zassert_ok(reset(RESET_FACTORY));
	zassert_str_equal(value(&identity, CFG_ID_PASSPHRASE), "");
}

ZTEST(reset, test_areas_that_cannot_be_opened)
{
	const struct app_flash no_settings = {NULL, &identity.api, &connection.api};
	const struct app_flash only_settings = {&settings.api, NULL, NULL};
	const struct app_flash no_connection = {&settings.api, &identity.api, NULL};

	zassert_ok(reset_complete(&no_settings, RESET_NONE, &tools));
	zassert_equal(reset_complete(&no_settings, RESET_FACTORY, &tools), -ENOTEMPTY);
	/* the old identity and the old login can come back: it is not complete */
	zassert_equal(reset_complete(&only_settings, RESET_FACTORY, &tools), -ENOTEMPTY);
	zassert_false(in_flash(&settings, SECRET));
	zassert_str_equal(value(&settings, CFG_ID_FALLBACK_PASSPHRASE), OLD);
	zassert_equal(reset_complete(&no_connection, RESET_NONE, &tools), -ENOTEMPTY);
	zassert_ok(reset_complete(&flash, RESET_NONE, &tools), "the next start does the rest");
	zassert_false(in_flash(&identity, SECRET));
	zassert_false(in_flash(&connection, SECRET));
}

ZTEST_SUITE(reset, NULL, NULL, before, NULL, NULL);
