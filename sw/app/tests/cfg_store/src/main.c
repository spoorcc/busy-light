/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The settings store against power cuts and flash errors (SW-023, SW-025; TC-371 and TC-373). The
 * rule numbers are those of plan 33, section 4.2.
 */
#include <errno.h>
#include <string.h>
#include <zephyr/ztest.h>

#include "crc32.h"
#include "fake_flash.h"

#define RANDOM_STARTS 20000U
#define SECTOR(n) ((n) * CFG_SECTOR_SIZE)

static struct fake_flash f;
static struct fake_flash saved;
static struct cfg_store st;
static uint8_t image[CFG_SLOT_MAX];
static uint8_t payload[CFG_PAYLOAD_MAX];
static uint8_t want[CFG_PAYLOAD_MAX];
static uint32_t last_at;

/* The settings number `id`: the number, then a filler. */
static size_t settings(uint8_t *p, int id, size_t len)
{
	(void)memset(p, 0x40 + (id % 64), len);
	(void)memcpy(p, &id, sizeof(id));
	return len;
}

static bool write_part(size_t from, size_t to)
{
	for (size_t i = from; i < to; i += CFG_PIECE) {
		if (f.api.write(&f, last_at + i, &image[i], MIN(CFG_PIECE, to - i)) != 0) {
			return false;
		}
	}
	return memcmp(&f.mem[last_at + from], &image[from], to - from) == 0;
}

/* As cfg_service writes: the first part, the image, a comparison, the last part. */
static int put(size_t len, bool wipe)
{
	size_t size = 0U;
	int rc = cfg_store_begin(&st, image, len, wipe, &last_at, &size);

	if (rc != 0) {
		return rc;
	}
	if (!write_part(0U, CFG_ALIGN) || !write_part(CFG_ALIGN, size - CFG_ALIGN) ||
	    !write_part(size - CFG_ALIGN, size)) {
		cfg_store_failed(&st);
		return -EIO;
	}
	return 0;
}

static int save(int id, size_t len) { return put(settings(&image[CFG_HEAD], id, len), false); }
static int wipe(void) { return put(0U, true); }

static int start(void)
{
	size_t len = 77U;
	int rc = cfg_store_start(&st, &f.api, payload, &len);
	int id = 0;

	zassert_false(f.misuse, "a call outside the rules of the flash");
	if (rc != 0) {
		zassert_equal(len, 0U);
		return rc;
	}
	(void)memcpy(&id, payload, sizeof(id));
	(void)settings(want, id, len);
	zassert_mem_equal(payload, want, len, "settings are mixed");
	return id;
}

static int restart(void)
{
	fake_power_on(&f);
	return start();
}

static bool holds(int id)
{
	for (uint32_t i = 0U; i < (FAKE_SIZE - 16U); i++) {
		(void)settings(want, id, 32U);
		if (memcmp(&f.mem[i], &want[4], 8U) == 0) {
			return true;
		}
	}
	return false;
}

/* An image of any content, for flash that another firmware wrote. */
static void craft(uint32_t at, uint32_t number, uint8_t format, uint8_t flags, int id, size_t len)
{
	size_t size = (len + 47U) & ~(size_t)31U;
	uint32_t crc;

	(void)memset(image, 0, size);
	(void)memcpy(image, "LMN1", 4U);
	(void)memcpy(&image[4], &number, 4U);
	image[8] = (uint8_t)len;
	image[9] = (uint8_t)(len >> 8);
	image[10] = format;
	image[11] = flags;
	if (len > 0U) {
		(void)settings(&image[12], id, len);
	}
	crc = crc32_of(image, size - 4U);
	(void)memcpy(&image[size - 4U], &crc, 4U);
	(void)memcpy(&f.mem[at], "LMNS", 4U);
	(void)memcpy(&f.mem[at + 32U], image, size);
	(void)memcpy(&f.mem[at + 32U + size], "LMNC", 4U);
}

static void before(void *fixture)
{
	ARG_UNUSED(fixture);
	fake_init(&f, 0x2468ACEU);
	f.weak_bits = true;
	zassert_equal(start(), -ENOENT);
	zassert_equal(st.blank, 0xFFU);
	zassert_equal(f.erases, CFG_SECTORS, "a new device has no marks");
}

ZTEST(cfg_store, test_golden_bytes)
{
	/* by hand from plan 33, section 4.1; the CRC from Python zlib.crc32 */
	static const uint8_t mark[8] = {'L', 'M', 'N', 'E', 0xFF, 0xFF, 0xFF, 0xFF};
	static const uint8_t start_word[8] = {'L', 'M', 'N', 'S', 0xFF, 0xFF, 0xFF, 0xFF};
	static const uint8_t done_word[8] = {'L', 'M', 'N', 'C', 0xFF, 0xFF, 0xFF, 0xFF};
	static const uint8_t first[32] = {'L', 'M', 'N', '1', 1, 0,   0,    0,	  8,	0,   1,
					  0,   1,   0,	 3,   0, 'a', 'b',  'c',  0,	0,   0,
					  0,   0,   0,	 0,   0, 0,   0xEF, 0x4E, 0x3E, 0xCA};

	zassert_equal(restart(), -ENOENT); /* no damaged sector: the first number is 1 */
	(void)memcpy(&image[CFG_HEAD], &first[12], 8U);
	zassert_ok(put(8U, false));
	zassert_equal(last_at, 32U);
	zassert_mem_equal(f.mem, mark, sizeof(mark));
	zassert_mem_equal(&f.mem[32], start_word, sizeof(start_word));
	zassert_mem_equal(&f.mem[64], first, sizeof(first));
	zassert_mem_equal(&f.mem[96], done_word, sizeof(done_word));
}

ZTEST(cfg_store, test_place_of_the_saves)
{
	zassert_ok(save(1, 300U));
	zassert_ok(save(2, 300U));
	zassert_equal(last_at, 32U + 384U);
	zassert_equal(restart(), 2);
	zassert_equal(f.erases, 0U);
	zassert_ok(save(3, CFG_PAYLOAD_MAX));
	zassert_equal(last_at, 32U + 768U);
	zassert_ok(save(4, CFG_PAYLOAD_MAX));
	zassert_equal(last_at, SECTOR(1U) + 32U);
	zassert_ok(save(5, CFG_PAYLOAD_MAX));
	zassert_equal(last_at, SECTOR(1U) + 32U + CFG_SLOT_MAX);
	zassert_equal(restart(), 5);
}

ZTEST(cfg_store, test_begin_limits)
{
	zassert_equal(put(2U, false), -EINVAL);
	zassert_equal(put(CFG_PAYLOAD_MAX + 4U, false), -EINVAL);
	zassert_equal(put(4U, true), -EINVAL);
	zassert_ok(put(0U, false), "settings without a record");
}

/* Rules 9 and 10. */
ZTEST(cfg_store, test_room)
{
	int n = 0;

	while (cfg_store_room(&st)) {
		n++;
		zassert_ok(save(n, CFG_PAYLOAD_MAX));
	}
	zassert_equal(n, 14, "seven sectors with two images");
	zassert_equal(save(99, CFG_PAYLOAD_MAX), -ENOSPC);
	zassert_ok(wipe(), "the last blank sector is for a wipe");
	zassert_equal(restart(), -ENOENT);
	zassert_false(holds(n));

	/* after a start with old settings: five sectors */
	zassert_ok(save(1, CFG_PAYLOAD_MAX));
	zassert_ok(save(2, CFG_PAYLOAD_MAX));
	zassert_ok(save(3, CFG_PAYLOAD_MAX));
	zassert_ok(save(4, CFG_PAYLOAD_MAX));
	zassert_equal(restart(), 4);
	for (n = 0; cfg_store_room(&st); n++) {
		zassert_ok(save(100 + n, CFG_PAYLOAD_MAX));
	}
	zassert_true(n >= 10, "%d", n);
	zassert_equal(restart(), 100 + n - 1);
	zassert_true(cfg_store_room(&st));
}

/* TC-371: a cut in each byte of a save, and then in the starts after it. */
static void cut_everywhere(int old, size_t len)
{
	bool more = true;

	saved = f;
	for (uint32_t at = 0U; more; at++) {
		struct cfg_store st0 = st;
		int got;

		f = saved;
		f.api.user = &f;
		f.seed += at * 7919U;
		f.cut_at = at;
		more = (save(500, len) != 0);
		for (uint32_t i = 0U; i < 3U; i++) {
			fake_power_on(&f);
			f.cut_at = fake_random(&f) % 400U;
			(void)start();
		}
		got = restart();
		zassert_true((got == 500) || (more && (got == old)), "cut %u: %d", at, got);
		zassert_ok(save(501, 40U));
		zassert_equal(restart(), 501);
		zassert_equal(restart(), 501);
		st = st0;
	}
}

ZTEST(cfg_store, test_cut_in_each_byte)
{
	cut_everywhere(-ENOENT, 40U);
	f = saved;
	zassert_ok(save(1, 300U));
	cut_everywhere(1, 300U); /* behind the last image */
	f = saved;
	zassert_ok(save(2, CFG_PAYLOAD_MAX));
	cut_everywhere(2, CFG_PAYLOAD_MAX); /* in the next sector */
}

/* TC-371, TC-373: random saves, wipes, cuts and errors. `allowed` are the settings that the next
 * start can give: the last complete save, and each later one that did not end well. */
enum faults { NO_FAULTS, WRONG_BITS, ERRORS };

static int allowed[64];
static uint32_t n_allowed;

/* SW-025: after a wipe the area has the marks and one slot with the flag, and nothing else. */
static void no_settings(uint32_t seed, uint32_t start_number)
{
	uint32_t others = 0U;

	for (uint32_t i = 0U; i < FAKE_SIZE; i++) {
		uint32_t in = i % CFG_SECTOR_SIZE;
		uint8_t blank = (in < 4U) ? (uint8_t) "LMNE"[in] : 0xFFU;

		others += ((f.mem[i] != blank) || (f.weak[i] != 0U)) ? 1U : 0U;
	}
	zassert_true(others <= 96U, "seed %u start %u: %u bytes", seed, start_number, others);
}

static void random_faults(enum faults kind)
{
	uint32_t b = fake_random(&f);

	if (kind == WRONG_BITS) {
		f.flip_at = b % FAKE_SIZE;
		f.flip_at -=
		    ((b & 0x10000U) != 0U) ? (f.flip_at % CFG_SECTOR_SIZE) - (b >> 20) % 160U : 0U;
		f.flip_after = (b >> 17) % 8U;
		f.flip_count = 1U;
	} else {
		f.bad_read = ((b & 1U) != 0U) ? (uint8_t)BIT((b >> 8) % 8U) : 0U;
		f.bad_erase = ((b & 2U) != 0U) ? (uint8_t)BIT((b >> 12) % 8U) : 0U;
		f.silent_erase = ((b & 4U) != 0U) ? (uint8_t)BIT((b >> 16) % 8U) : 0U;
		f.fail_call = (b >> 20) % 3000U;
	}
}

static void no_faults(void)
{
	f.fail_call = 0U;
	f.bad_read = 0U;
	f.bad_erase = 0U;
	f.silent_erase = 0U;
	f.flip_at = FAKE_NEVER;
}

static uint32_t least_blank = CFG_SECTORS;
static uint32_t cuts;

static void random_run(uint32_t seed, uint32_t starts, uint32_t wipes, enum faults kind)
{
	bool in_force = false;
	int id = 0;

	fake_init(&f, seed);
	f.weak_bits = true;
	allowed[0] = -ENOENT;
	n_allowed = 1U;
	for (uint32_t k = 0U; k < starts; k++) {
		bool faults = (kind != NO_FAULTS) && ((fake_random(&f) % 4U) == 0U);
		bool fill = (fake_random(&f) % 8U) == 0U;
		bool found = false;
		int got;

		fake_power_on(&f);
		if ((fake_random(&f) % 3U) == 0U) {
			f.cut_at =
			    fake_random(&f) % (((fake_random(&f) % 2U) == 0U) ? 200U : 3000U);
		}
		if (faults) {
			random_faults(kind);
		}
		got = start();
		if (f.off) {
			cuts++;
			continue;
		}
		if ((got == -EIO) || (got == -ENOTEMPTY)) {
			zassert_true(faults, "seed %u start %u: locked", seed, k);
			zassert_equal(save(1, 40U), -EROFS);
			zassert_false(cfg_store_room(&st));
			continue;
		}
		for (uint32_t i = 0U; i < n_allowed; i++) {
			found = found || (allowed[i] == got);
		}
		zassert_true(found, "seed %u start %u: %d, not %d", seed, k, got, allowed[0]);
		if (in_force) {
			no_settings(seed, k);
			in_force = false;
		}
		if (kind != ERRORS) {
			/* A complete start decides: a save that a cut stopped is there or not. */
			allowed[0] = got;
			n_allowed = 1U;
		}
		no_faults();
		for (uint32_t j = fill ? 40U : (fake_random(&f) % 8U); (j > 0U) && !f.off; j--) {
			uint32_t r = fake_random(&f);
			size_t len = 4U + (4U * ((r >> 8) % (((r & 1U) != 0U) ? 483U : 30U)));

			if ((r & (fill ? 0x3FU : 1U)) == 1U) {
				f.cut_at = f.work + ((((r >> 6) % 3U) == 0U) ? ((r >> 8) % 2100U)
									     : ((r >> 8) % 128U));
			}
			if ((kind == ERRORS) && ((fake_random(&f) % 6U) == 0U)) {
				f.fail_call = f.calls + 1U + (fake_random(&f) % 4U);
			}
			if (n_allowed >= (ARRAY_SIZE(allowed) - 2U)) {
				break;
			}
			if ((fake_random(&f) % 100U) < (fill ? 3U : wipes) ||
			    (fill && !cfg_store_room(&st))) {
				if (fill && ((r & 2U) != 0U)) {
					cfg_store_failed(&st); /* it takes the last blank sector */
				}
				in_force = (wipe() == 0);
				in_force = in_force || (wipe() == 0); /* the service tries again */
				if (in_force) {
					n_allowed = 0U;
				}
				allowed[n_allowed++] = -ENOENT;
				least_blank = MIN(least_blank, POPCOUNT(st.blank));
				break;
			}
			if (!cfg_store_room(&st)) {
				break;
			}
			id++;
			if (save(id, fill ? CFG_PAYLOAD_MAX : len) == 0) {
				n_allowed = 0U;
			}
			allowed[n_allowed++] = id;
		}
		cuts += f.off ? 1U : 0U;
	}
}

ZTEST(cfg_store, test_random_cuts)
{
	for (uint32_t i = 1U; i <= 10U; i++) {
		random_run(i * 2654435761U, RANDOM_STARTS, i * 4U, NO_FAULTS);
	}
	zassert_equal(least_blank, 0U, "the area was full");
	zassert_true(cuts >= 100000U, "SW-023: %u cuts", cuts);
}

ZTEST(cfg_store, test_random_cuts_and_errors)
{
	for (uint32_t i = 1U; i <= 4U; i++) {
		random_run(i * 40503U, RANDOM_STARTS / 8U, i * 8U, ERRORS);
	}
}

/* One wrong bit in one read of a start: at most one start without the store. */
ZTEST(cfg_store, test_random_cuts_and_wrong_bits)
{
	for (uint32_t i = 1U; i <= 4U; i++) {
		random_run(i * 7873U, RANDOM_STARTS / 8U, i * 8U, WRONG_BITS);
	}
}

/* Rule 1: a damaged header does not hide the image behind it. */
ZTEST(cfg_store, test_damaged_header)
{
	zassert_ok(save(1, 40U));
	zassert_ok(save(2, 40U));
	saved = f;
	for (uint32_t b = 0U; b < (8U * 32U); b++) {
		f = saved;
		f.api.user = &f;
		f.mem[64U + (b / 8U)] ^= (uint8_t)BIT(b % 8U);
		zassert_equal(restart(), 2, "bit %u", b);
		zassert_true(f.erases >= 1U, "a damaged sector does not stay");
		zassert_equal(f.mem[32U], 0xFF);
		zassert_ok(save(3, 40U));
		zassert_equal(restart(), 3);
	}
}

/* Rule 3: a sector that reads as blank after a cut erase. */
ZTEST(cfg_store, test_blank_without_a_mark)
{
	zassert_ok(save(1, 40U));
	(void)memset(&f.mem[SECTOR(3U)], 0xFF, CFG_SECTOR_SIZE);
	zassert_equal(restart(), 1);
	zassert_equal(f.erases, 1U);
	zassert_equal(restart(), 1);
	zassert_equal(f.erases, 0U);
	f.mem[SECTOR(3U) + 31U] = 0U; /* the mark was made invalid */
	zassert_equal(restart(), 1);
	zassert_equal(f.erases, 1U);
}

/* Rule 4. */
ZTEST(cfg_store, test_unreadable_sector_locks)
{
	zassert_ok(save(1, 40U));
	zassert_ok(wipe());
	for (uint32_t i = 0U; i < CFG_SECTORS; i++) {
		fake_power_on(&f);
		f.bad_read = (uint8_t)BIT(i);
		zassert_equal(start(), -EIO);
		zassert_equal(f.erases + f.writes, 0U);
		zassert_equal(save(5, 40U), -EROFS);
		zassert_equal(wipe(), -EROFS);
	}
	zassert_equal(restart(), -ENOENT);
	zassert_false(holds(1));
}

/* Each read fails one time, one after the other: no effect. */
ZTEST(cfg_store, test_one_read_error)
{
	zassert_ok(save(1, 40U));
	zassert_ok(save(2, 300U));
	zassert_equal(restart(), 2);
	for (uint32_t i = 1U, n = f.calls; i <= n; i++) {
		fake_power_on(&f);
		f.fail_call = i;
		zassert_equal(start(), 2, "call %u", i);
	}
}

/* Three errors, one after the other, from each call on. Before the first erase or write: locked and
 * nothing changes. Later: the start goes on without the sector. */
static void three_errors(int expected)
{
	uint32_t n;

	saved = f;
	(void)restart();
	n = f.calls;
	for (uint32_t i = 1U; i <= n; i++) {
		int got;

		f = saved;
		f.api.user = &f;
		fake_power_on(&f);
		f.fail_call = i;
		f.fail_count = 3U;
		got = start();
		zassert_true((got == expected) || (got == -EIO), "call %u: %d", i, got);
		if (got == -EIO) {
			zassert_equal(f.erases + f.writes, 0U, "call %u", i);
		}
		zassert_equal(restart(), expected, "call %u", i);
	}
}

ZTEST(cfg_store, test_three_read_errors)
{
	zassert_ok(save(1, 40U));
	zassert_ok(save(2, 300U));
	three_errors(2);
	f = saved;
	f.api.user = &f;
	f.mem[last_at + 60U] ^= 1U; /* a damaged sector and a sector to clean */
	(void)memset(&f.mem[SECTOR(5U)], 0x5A, 200U);
	three_errors(1);
}

/* Rule 5, with a sector that never erases: the cut image in it reads as damaged and later as good.
 */
ZTEST(cfg_store, test_number_of_a_damaged_image)
{
	zassert_ok(save(1, 40U));
	f.cut_at = f.work + 32U + 63U; /* the last byte of the image */
	zassert_equal(save(2, 40U), -EIO);
	uint32_t at = last_at + 32U + 63U;
	uint8_t good = image[32U + 63U];

	f.weak_bits = false;
	f.mem[at] = (uint8_t)~good;
	for (int i = 3; i < 5; i++) {
		fake_power_on(&f);
		f.bad_erase = BIT(0);
		zassert_equal(start(), (i == 3) ? 1 : 3);
		zassert_ok(save(i, 40U));
	}
	f.mem[at] = good;
	zassert_equal(restart(), 4);
}

ZTEST(cfg_store, test_highest_number)
{
	craft(32U, 0xF0000000U, 1U, 0U, 7, 40U);
	zassert_equal(restart(), 7);
	zassert_false(cfg_store_room(&st));
	zassert_equal(save(8, 40U), -ENOSPC);
	craft(32U + 128U, 0xF0000001U, 1U, 0U, 9, 40U);
	zassert_equal(restart(), 7, "a number above the limit is not good");
}

/* Rule 7: the image reads as good in the scan and wrongly later. */
ZTEST(cfg_store, test_wrong_at_the_second_read)
{
	zassert_ok(save(1, 40U));
	zassert_ok(save(2, 40U));
	fake_power_on(&f);
	f.flip_at = last_at + 50U;
	f.flip_after = 1U;
	zassert_equal(start(), 1);
	zassert_ok(save(3, 40U));
	zassert_true(last_at >= CFG_SECTOR_SIZE);
	zassert_equal(restart(), 3);
}

ZTEST(cfg_store, test_no_candidate_reads_correctly)
{
	zassert_ok(save(1, 40U));
	fake_power_on(&f);
	f.flip_at = last_at + 50U;
	f.flip_after = 1U;
	zassert_equal(start(), -EIO);
	zassert_equal(f.erases + f.writes, 0U);
	zassert_equal(restart(), 1);
}

/* Rule 2: 0 is not a number. */
ZTEST(cfg_store, test_number_zero)
{
	craft(SECTOR(2U) + 32U, 0U, 1U, 0U, 7, 40U);
	zassert_equal(restart(), -ENOENT);
	zassert_false(holds(7));
}

/* All settings were deleted. */
ZTEST(cfg_store, test_empty_settings)
{
	size_t len = 77U;

	zassert_ok(save(1, 40U));
	zassert_ok(put(0U, false));
	fake_power_on(&f);
	zassert_equal(cfg_store_start(&st, &f.api, payload, &len), 0);
	zassert_equal(len, 0U);
	zassert_equal(f.erases, 0U);
}

/* Rule 7: a flash that gives a wrong bit at each load. */
static int read_wrong_payload(void *user, uint32_t at, void *to, size_t len)
{
	int rc = f.api.read(user, at, to, len);

	if (len == 44U) { /* only the load reads this size */
		((uint8_t *)to)[0] ^= 1U;
	}
	return rc;
}

ZTEST(cfg_store, test_four_wrong_candidates)
{
	struct cfg_flash wrong;
	size_t len = 0U;

	for (int i = 1; i <= 5; i++) {
		zassert_ok(save(i, 44U));
	}
	fake_power_on(&f);
	wrong = f.api;
	wrong.read = read_wrong_payload;
	zassert_equal(cfg_store_start(&st, &wrong, payload, &len), -EIO);
	zassert_equal(f.erases + f.writes, 0U);
	zassert_equal(restart(), 5);
}

/* Rule 12: the image before the last one stays in another sector. */
ZTEST(cfg_store, test_second_good_image)
{
	zassert_ok(save(1, CFG_PAYLOAD_MAX));
	zassert_ok(save(2, CFG_PAYLOAD_MAX));
	zassert_ok(save(3, 40U));
	zassert_equal(last_at, SECTOR(1U) + 32U);
	zassert_equal(restart(), 3);
	f.mem[last_at + 45U] ^= 4U;
	zassert_equal(restart(), 2);
}

ZTEST(cfg_store, test_stuck_sector)
{
	for (uint32_t kind = 0U; kind < 2U; kind++) {
		before(NULL);
		zassert_ok(save(1, CFG_PAYLOAD_MAX));
		(void)memset(&f.mem[SECTOR(4U)], 0x11, 100U);
		(void)memset(&f.mem[SECTOR(6U)], 0x11, 100U);
		fake_power_on(&f);
		*((kind == 0U) ? &f.bad_erase : &f.silent_erase) = BIT(4);
		zassert_equal(start(), 1);
		zassert_equal(st.stuck, BIT(4));
		zassert_equal(st.blank, 0xEEU);
		for (int i = 2; cfg_store_room(&st); i++) {
			zassert_ok(save(i, CFG_PAYLOAD_MAX));
			zassert_not_equal(last_at / CFG_SECTOR_SIZE, 4U);
		}
	}
}

/* SYS-029: after a return from a newer firmware. */
ZTEST(cfg_store, test_newer_format)
{
	zassert_ok(save(1, 40U));
	craft(SECTOR(2U) + 32U, 50U, 2U, 0U, 77, 40U);
	craft(SECTOR(3U) + 32U, 40U, 2U, 0U, 66, 40U);
	zassert_equal(restart(), 1);
	zassert_true(holds(77), "the newer firmware finds its settings");
	zassert_false(holds(66));
	zassert_ok(save(2, 40U));
	zassert_equal(restart(), 2, "a number above that of the newer format");
	craft(SECTOR(5U) + 32U, 200U, 2U, 1U, 0, 0U); /* a wipe of the newer format */
	zassert_equal(restart(), -ENOENT);
	zassert_false(holds(77) || holds(1) || holds(2));
}

ZTEST(cfg_store, test_random_bytes)
{
	for (uint32_t run = 0U; run < 300U; run++) {
		for (uint32_t i = 0U; i < FAKE_SIZE; i++) {
			f.mem[i] = (uint8_t)fake_random(&f);
		}
		for (uint32_t a = 0U; a < FAKE_SIZE; a += 32U * (1U + (fake_random(&f) % 40U))) {
			(void)memcpy(&f.mem[a], "LMN1", 4U);
			f.mem[a + 9U] &= 0x0FU;
			f.mem[a + 8U] &= 0xFCU;
		}
		zassert_equal(restart(), -ENOENT);
		zassert_equal(st.blank, 0xFFU);
	}
}

/* ---- TC-373 ---- */

/* Old settings in four sectors, and in the sector of the image with the flag. */
static void make_old(void)
{
	before(NULL);
	for (int i = 1; i <= 7; i++) {
		zassert_ok(save(i, CFG_PAYLOAD_MAX - 136U));
	}
}

static void no_old_bytes(uint32_t at)
{
	for (int i = 1; i <= 7; i++) {
		zassert_false(holds(i), "cut %u: settings %d", at, i);
	}
}

ZTEST(cfg_store, test_wipe_with_a_cut_in_the_start)
{
	bool more = true;

	make_old();
	zassert_ok(wipe());
	zassert_equal(last_at / CFG_SECTOR_SIZE, 3U, "behind old settings");
	saved = f;
	for (uint32_t at = 0U; more; at++) {
		f = saved;
		f.api.user = &f;
		f.seed += at * 7919U;
		fake_power_on(&f);
		f.cut_at = at;
		(void)start();
		more = f.off;
		for (uint32_t i = 0U; i < 3U; i++) {
			fake_power_on(&f);
			f.cut_at = fake_random(&f) % 700U;
			(void)start();
		}
		zassert_equal(restart(), -ENOENT, "cut %u", at);
		no_old_bytes(at);
		zassert_ok(save(9, 40U));
		zassert_equal(restart(), 9);
	}
}

/* Rule 16: the image with the flag is one that a cut stopped. It is good now and damaged later. */
ZTEST(cfg_store, test_half_written_wipe)
{
	bool more = true;

	make_old();
	cfg_store_failed(&st); /* so the wipe goes to a blank sector */
	zassert_ok(wipe());
	uint32_t crc = last_at + 63U;
	(void)memset(&f.mem[last_at + 64U], 0xFF, 32U); /* the cut came before the last part */

	f.weak_bits = false;
	saved = f;
	for (uint32_t at = 0U; more; at++) {
		int got;

		f = saved;
		f.api.user = &f;
		fake_power_on(&f);
		f.cut_at = at;
		(void)start();
		more = f.off;
		f.mem[crc] ^= (f.mem[crc] == saved.mem[crc]) ? 0x10U : 0U;
		got = restart();
		zassert_true((got == 7) || (got == -ENOENT), "cut %u: %d", at, got);
	}
}

/* No blank sector is left: the newest settings stay until the new image is there. */
static void wipe_in_the_last_blank_sector(int first)
{
	/* with a first image in a later sector, the last blank sector is sector `first` - 1 */
	st.sector = (uint8_t)((first + 7) % 8);
	while (cfg_store_room(&st)) {
		zassert_ok(save((int)st.sequence + 1, CFG_PAYLOAD_MAX));
	}
	zassert_equal(last_at / CFG_SECTOR_SIZE, (uint32_t)((first + 6) % 8));
	int newest = (int)st.sequence;

	cfg_store_failed(&st); /* so the wipe takes the last blank sector */
	zassert_ok(wipe());
	zassert_equal(st.blank, 0U);
	uint32_t crc = last_at + 63U;
	(void)memset(&f.mem[last_at + 64U], 0xFF, 32U); /* the cut came before the last part */
	bool more = true;

	f.weak_bits = false;
	saved = f;
	for (uint32_t at = 0U; more; at++) {
		int got;

		f = saved;
		f.api.user = &f;
		fake_power_on(&f);
		f.cut_at = at;
		(void)start();
		more = f.off;
		f.mem[crc] ^= (f.mem[crc] == saved.mem[crc]) ? 0x10U : 0U;
		got = restart();
		zassert_true((got == newest) || (got == -ENOENT), "cut %u: %d, not %d", at, got,
			     newest);
	}
}

ZTEST(cfg_store, test_wipe_in_the_last_blank_sector)
{
	for (int first = 0; first < 8; first++) {
		before(NULL);
		wipe_in_the_last_blank_sector(first);
	}
}

/* ---- One case for each part that the random runs do not need ---- */

/* The state of `saved`, with the power on. */
static void again(void)
{
	f = saved;
	f.api.user = &f;
	fake_power_on(&f);
}

/* Rule 3: an erase that a cut stopped does not leave a correct mark. */
ZTEST(cfg_store, test_mark_before_an_erase)
{
	static const uint8_t ready[8] = {'L', 'M', 'N', 'E', 0xFF, 0xFF, 0xFF, 0xFF};

	(void)memset(&f.mem[SECTOR(2U) + 64U], 0x5A, 100U);
	zassert_mem_equal(&f.mem[SECTOR(2U)], ready, sizeof(ready));
	f.weak_bits = false;
	saved = f;
	for (uint32_t i = 0U; i < 256U; i++) {
		again();
		f.seed += i * 7919U;
		f.cut_at = 28U + (i % FAKE_ERASE_UNITS);
		(void)start();
		zassert_true(f.off);
		zassert_not_equal(memcmp(&f.mem[SECTOR(2U)], ready, sizeof(ready)), 0);
	}
}

/* Rule 3: each part of a slot counts. */
ZTEST(cfg_store, test_damaged_first_or_last_part)
{
	zassert_ok(save(1, 40U));
	zassert_ok(save(2, 40U));
	saved = f;
	for (uint32_t i = 0U; i < 2U; i++) {
		again();
		f.mem[last_at + ((i == 0U) ? 0U : 96U)] &= 0x0FU;
		zassert_equal(start(), 2);
		zassert_equal(f.erases, 1U);
		zassert_equal(f.mem[32U], 0xFF, "sector 0 is blank again");
		zassert_equal(restart(), 2);
		zassert_equal(f.erases, 0U);
	}
}

/* Rule 12: no copy is possible. Nothing gets lost, and the store takes no change. */
ZTEST(cfg_store, test_copy_not_possible)
{
	while (cfg_store_room(&st)) {
		zassert_ok(save((int)st.sequence + 1, CFG_PAYLOAD_MAX));
	}
	int id = (int)st.sequence;

	f.mem[last_at + CFG_SLOT_MAX - 32U] = 0U; /* its last part */
	(void)memset(&f.mem[SECTOR(7U) + 64U], 0x5A, 64U);
	fake_power_on(&f);
	f.bad_write = true;
	zassert_equal(start(), id);
	zassert_false(cfg_store_room(&st));
	zassert_equal(save(99, 40U), -ENOSPC);
	zassert_equal(wipe(), -ENOSPC);
	zassert_equal(restart(), id);
	zassert_true(cfg_store_room(&st));
}

/* The same with the last image alone in the first sector. */
ZTEST(cfg_store, test_copy_not_possible_from_the_first_sector)
{
	craft(32U, 60U, 1U, 0U, 100, 40U);
	(void)memset(&f.mem[32U + 96U], 0xFF, 32U);
	for (uint32_t i = 1U; i < CFG_SECTORS; i++) {
		craft(SECTOR(i) + 32U, 40U + i, 1U, 0U, (int)i, 40U);
	}
	fake_power_on(&f);
	f.bad_write = true;
	zassert_equal(start(), 100);
	zassert_false(cfg_store_room(&st));
	zassert_equal(restart(), 100);
}

/* Rule 11 for the copy: one bit of it stays 1. */
ZTEST(cfg_store, test_copy_is_checked)
{
	zassert_ok(save(1, 40U));
	f.mem[last_at + 96U] = 0U;
	saved = f;
	(void)start();
	uint32_t first = st.sector;

	again();
	f.drop_at = SECTOR(first) + 64U + 20U;
	zassert_equal(start(), 1);
	zassert_not_equal(st.sector, first);
	zassert_equal(restart(), 1);
}

/* Rule 11: a save after one that failed. */
ZTEST(cfg_store, test_place_after_a_failure)
{
	zassert_ok(save(1, 40U));
	f.drop_at = 32U + 128U + 32U + 20U;
	zassert_equal(save(2, 40U), -EIO);
	zassert_ok(save(3, 40U));
	zassert_equal(last_at, SECTOR(1U) + 32U);
	zassert_equal(restart(), 3);
}

/* Rule 5, with a sector that never erases. The number of the image in it is above the skip, or not
 * readable at that start. */
ZTEST(cfg_store, test_number_in_a_stuck_sector)
{
	for (uint32_t i = 0U; i < 2U; i++) {
		before(NULL);
		zassert_ok(save(1, 40U));
		uint32_t number = st.sequence + ((i == 0U) ? 18U : 2U);
		uint32_t at = SECTOR(0U) + 32U + 128U;
		uint32_t hidden = at + 32U + ((i == 0U) ? 63U : 0U);

		craft(at, number, 1U, 0U, 66, 40U);
		(void)memset(&f.mem[at + 96U], 0xFF, 32U);
		f.mem[hidden] ^= 0x80U;
		fake_power_on(&f);
		f.bad_erase = BIT(0);
		zassert_equal(start(), 1);
		zassert_ok(save(3, 40U));
		f.mem[hidden] ^= 0x80U;
		zassert_equal(restart(), 3, "case %u", i);
	}
}

/* Rules 2, 3 and 7: one wrong bit in one read has no effect. */
ZTEST(cfg_store, test_one_wrong_bit)
{
	zassert_ok(save(1, 40U));
	zassert_ok(save(2, 40U));
	saved = f;
	for (uint32_t b = 0U; b < (last_at + 160U); b++) {
		for (uint32_t n = 0U; n < 5U; n++) {
			again();
			f.flip_at = b;
			f.flip_after = n;
			f.flip_count = 1U;
			zassert_equal(start(), 2, "byte %u, read %u", b, n);
			zassert_equal(restart(), 2);
		}
	}
}

/* Rule 16: settings of a newer format after a wipe. The image with the flag goes last. */
ZTEST(cfg_store, test_newer_format_after_a_wipe)
{
	bool more = true;

	craft(SECTOR(4U) + 32U, 40U, 1U, 0U, 5, 40U);
	craft(SECTOR(1U) + 32U, 50U, 1U, 1U, 0, 0U);
	craft(SECTOR(2U) + 32U, 60U, 2U, 0U, 77, 40U);
	saved = f;
	for (uint32_t at = 0U; more; at++) {
		again();
		f.cut_at = at;
		(void)start();
		more = f.off;
		zassert_equal(restart(), -ENOENT, "cut %u", at);
		zassert_true(holds(77));
		zassert_false(holds(5));
	}
}

/* Rules 13, 16 and 18: the last save of the newer firmware was cut. */
ZTEST(cfg_store, test_newer_format_in_a_damaged_sector)
{
	for (uint32_t i = 0U; i < 2U; i++) {
		before(NULL);
		if (i == 0U) {
			zassert_ok(save(1, 40U));
		}
		craft(SECTOR(5U) + 32U, 50U, 2U, 0U, 77, 40U);
		f.mem[SECTOR(5U) + 32U + 128U] = 0U;
		zassert_equal(restart(), (i == 0U) ? 1 : -ENOENT);
		zassert_true(holds(77));
		zassert_ok(save(2, 40U));
		zassert_equal(restart(), 2);
		zassert_true(holds(77));
	}
}

/* Rule 12: no sector is blank. The settings of a newer format go as the last ones. */
ZTEST(cfg_store, test_copy_keeps_the_newer_format)
{
	craft(SECTOR(0U) + 32U, 60U, 2U, 0U, 77, 40U);
	for (uint32_t i = 1U; i < CFG_SECTORS; i++) {
		craft(SECTOR(i) + 32U, 40U + i, 1U, 0U, (int)i, 40U);
	}
	f.mem[SECTOR(7U) + 32U + 96U] = 0U; /* the last part */
	zassert_equal(restart(), 7);
	zassert_true(holds(77));
}

/* Rule 17, also with settings of a newer format above the flag. */
ZTEST(cfg_store, test_stuck_sector_with_a_newer_format)
{
	craft(SECTOR(4U) + 32U, 40U, 1U, 0U, 5, 40U);
	craft(SECTOR(1U) + 32U, 50U, 1U, 1U, 0, 0U);
	craft(SECTOR(2U) + 32U, 60U, 2U, 0U, 77, 40U);
	for (uint32_t i = 0U; i < 3U; i++) {
		fake_power_on(&f);
		f.bad_erase = BIT(4);
		zassert_equal(start(), -ENOTEMPTY);
	}
	zassert_equal(restart(), -ENOENT);
	zassert_false(holds(5));
	zassert_true(holds(77));
}

/* 4.4: a start erases each sector at most one time, also with errors. */
ZTEST(cfg_store, test_number_of_erases)
{
	for (uint32_t bad = 0U; bad < 256U; bad++) {
		before(NULL);
		for (uint32_t i = 0U; i < CFG_SECTORS; i++) {
			craft(SECTOR(i) + 32U, 40U + i, 1U, (i == 7U) ? 1U : 0U, (int)i,
			      (i == 7U) ? 0U : 40U);
		}
		f.mem[SECTOR(7U) + 96U] = 0U;
		saved = f;
		again();
		f.bad_erase = (uint8_t)bad;
		(void)start();
		zassert_true(f.erases <= CFG_SECTORS, "bad 0x%02x: %u", bad, f.erases);
		again();
		f.bad_write = true;
		f.silent_erase = (uint8_t)bad;
		(void)start();
		zassert_true(f.erases <= CFG_SECTORS, "bad 0x%02x: %u", bad, f.erases);
	}
}

/* Rule 12: a wipe that was reported stays, also if a later copy of it is only half written. */
ZTEST(cfg_store, test_reported_wipe_without_a_blank_sector)
{
	bool more = true;

	for (uint32_t i = 2U; i < CFG_SECTORS; i++) {
		craft(SECTOR(i) + 32U, 40U + i, 1U, 0U, (int)i, 40U);
	}
	craft(SECTOR(0U) + 32U, 40U, 1U, 0U, 1, 40U);
	craft(SECTOR(0U) + 160U, 60U, 1U, 1U, 0, 0U);
	craft(SECTOR(1U) + 32U, 61U, 1U, 1U, 0, 0U);
	(void)memset(&f.mem[SECTOR(1U) + 96U], 0xFF, 32U);
	f.weak_bits = false;
	saved = f;
	for (uint32_t at = 0U; more; at++) {
		again();
		f.cut_at = at;
		(void)start();
		more = f.off;
		if (memcmp(&f.mem[SECTOR(1U)], &saved.mem[SECTOR(1U)], 128U) == 0) {
			f.mem[SECTOR(1U) + 95U] ^= 0x10U;
		}
		zassert_equal(restart(), -ENOENT, "cut %u", at);
	}
}

/* Rule 17, and one error that the start can correct. */
ZTEST(cfg_store, test_errors_in_the_start_after_a_wipe)
{
	uint32_t n;

	make_old();
	zassert_ok(wipe());
	saved = f;
	zassert_equal(restart(), -ENOENT);
	n = f.calls;
	for (uint32_t i = 1U; i <= n; i++) {
		int got;

		f = saved;
		f.api.user = &f;
		fake_power_on(&f);
		f.fail_call = i;
		got = start();
		zassert_true((got == -ENOENT) || (got == -ENOTEMPTY), "call %u: %d", i, got);
		if (got == -ENOENT) {
			no_old_bytes(i);
		} else {
			zassert_equal(save(8, 40U), -EROFS);
		}
		zassert_equal(restart(), -ENOENT, "call %u", i);
		no_old_bytes(i);
	}
}

ZTEST(cfg_store, test_a_sector_never_erases_after_a_wipe)
{
	make_old();
	zassert_ok(wipe());
	for (uint32_t i = 0U; i < 5U; i++) {
		fake_power_on(&f);
		f.bad_erase = BIT(0);
		zassert_equal(start(), -ENOTEMPTY);
		zassert_false(cfg_store_room(&st));
	}
	zassert_equal(restart(), -ENOENT);
	no_old_bytes(0U);
}

ZTEST(cfg_store, test_no_place_for_the_new_image)
{
	for (uint32_t kind = 0U; kind < 2U; kind++) {
		make_old();
		zassert_ok(wipe());
		fake_power_on(&f);
		*((kind == 0U) ? &f.bad_write : &f.silent_write) = true;
		zassert_equal(start(), -ENOTEMPTY);
		zassert_equal(st.blank, 0U);
		zassert_equal(restart(), -ENOENT);
		no_old_bytes(kind);
	}
}

/* ---- cfg_store_put (plan 36 N3b, SW-027) ---- */

static int put_all(int id, size_t len)
{
	return cfg_store_put(&st, image, settings(&image[CFG_HEAD], id, len));
}

ZTEST(cfg_store, test_put_writes_a_slot_that_a_start_finds)
{
	zassert_equal(start(), -ENOENT);
	for (int id = 1; id < 40; id++) {
		size_t len = (id % 2 == 0) ? CFG_PAYLOAD_MAX : 600U;

		zassert_ok(put_all(id, len), "%d", id);
		zassert_equal(restart(), id);
	}
	zassert_equal(cfg_store_put(&st, image, CFG_PAYLOAD_MAX + 4U), -EINVAL);
	st.closed = true;
	zassert_equal(put_all(41, 600U), -EROFS);
}

/* The power goes at each moment of a second save: the first settings or the second ones. */
ZTEST(cfg_store, test_put_and_a_power_cut)
{
	uint32_t before_put;
	uint32_t all;
	uint32_t old = 0U;
	uint32_t new = 0U;

	zassert_equal(start(), -ENOENT);
	zassert_ok(put_all(1, 600U));
	saved = f;
	before_put = f.work;
	zassert_ok(put_all(2, 600U));
	all = f.work;
	for (uint32_t cut = before_put; cut < all; cut++) {
		int id;

		f = saved;
		f.api.user = &f;
		f.seed += cut;
		zassert_equal(start(), 1);
		f.cut_at = f.work + (cut - before_put);
		zassert_true(put_all(2, 600U) < 0, "cut %u", cut);
		id = restart();
		zassert_true((id == 1) || (id == 2), "cut %u: %d", cut, id);
		old += (id == 1) ? 1U : 0U;
		new += (id == 2) ? 1U : 0U;
	}
	/* the fake flash can complete a write that the cut stopped, so also an early cut can give 2
	 */
	zassert_true((old > new) && (new >= CFG_ALIGN), "%u, %u", old, new);
}

ZTEST(cfg_store, test_put_tries_another_sector)
{
	uint32_t calls;
	uint32_t good = 0U;

	zassert_equal(start(), -ENOENT);
	zassert_ok(put_all(1, 600U));
	saved = f;
	calls = f.calls;
	zassert_ok(put_all(2, 600U));
	calls = f.calls - calls;
	/* One bad call at each place: a write goes to another sector, a read is tried again. Three
	 * bad calls stop a read, and sometimes the write of both tries. */
	for (uint32_t i = 0U; i < (2U * calls); i++) {
		bool one = (i % 2U) == 0U;
		int rc;
		int id;

		f = saved;
		f.api.user = &f;
		zassert_equal(start(), 1);
		f.fail_call = f.calls + 1U + (i / 2U);
		f.fail_count = one ? 1U : 3U;
		rc = put_all(2, 600U);
		id = restart();
		zassert_true((rc == 0) || (!one && (rc == -EIO)), "call %u: %d", i, rc);
		zassert_true((id == 2) || ((id == 1) && (rc != 0)), "call %u: %d", i, id);
		good += (rc == 0) ? 1U : 0U;
	}
	zassert_true(good > calls);
	/* a byte that does not keep its value: the comparison sees it */
	for (uint32_t at = 0U; at < 700U; at += 9U) {
		f = saved;
		f.api.user = &f;
		zassert_equal(start(), 1);
		f.drop_at = ((uint32_t)st.sector * CFG_SECTOR_SIZE) + st.end + at;
		zassert_ok(put_all(2, 600U));
		f.drop_at = FAKE_NEVER;
		zassert_equal(restart(), 2, "byte %u", at);
	}
	/* no sector takes a write */
	f = saved;
	f.api.user = &f;
	zassert_equal(start(), 1);
	f.silent_write = true;
	zassert_equal(put_all(2, 600U), -EIO);
	zassert_equal(restart(), 1, "the old settings stay");
}

ZTEST_SUITE(cfg_store, NULL, NULL, before, NULL, NULL);

/* ---- cfg_store_purge and cfg_store_format (plan 39 section 6, row N9) ---- */

static int purge(int id, size_t len)
{
	return cfg_store_purge(&st, image, settings(&image[CFG_HEAD], id, len));
}

/* TC-391: the power goes in each byte and in each erase of a purge. */
static void purge_with_cuts(int old, size_t len)
{
	bool more = true;
	struct cfg_store st0 = st;

	saved = f;
	for (uint32_t at = 0U; more; at++) {
		int got;

		f = saved;
		f.api.user = &f;
		st = st0;
		f.seed += at * 7919U;
		f.cut_at = f.work + at;
		more = purge(500, len) != 0;
		got = restart();
		zassert_true((got == 500) || (more && (got == old)), "cut %u: %d", at, got);
		if (!more) {
			zassert_false(holds(old), "the old settings are in the flash");
		}
		st0.flash = &f.api;
	}
}

ZTEST(cfg_store, test_purge_with_a_cut)
{
	zassert_ok(save(1, 300U));
	zassert_ok(save(2, 300U));
	purge_with_cuts(2, 40U);
	zassert_false(holds(1));
	f = saved;
	zassert_equal(restart(), 2);
	purge_with_cuts(2, CFG_PAYLOAD_MAX);
}

ZTEST(cfg_store, test_purge_of_a_full_store)
{
	int n = 0;

	while (st.blank != 0U) { /* also the sector that the service does not use */
		n++;
		settings(&image[CFG_HEAD], n, CFG_PAYLOAD_MAX);
		if (save(n, CFG_PAYLOAD_MAX) != 0) {
			st.end = CFG_SECTOR_SIZE;
			zassert_ok(wipe());
			break;
		}
	}
	zassert_equal(st.blank, 0U);
	st.keep = BIT(st.sector);
	zassert_ok(purge(500, 40U));
	for (int id = 1; id <= n; id++) {
		zassert_false(holds(id), "%d", id);
	}
	zassert_equal(st.blank, (uint8_t)~BIT(st.sector));
	zassert_equal(restart(), 500);
	zassert_ok(save(501, 40U));
	zassert_equal(restart(), 501);
}

ZTEST(cfg_store, test_purge_limits)
{
	zassert_equal(cfg_store_purge(&st, image, 2U), -EINVAL);
	zassert_equal(cfg_store_purge(&st, image, CFG_PAYLOAD_MAX + 4U), -EINVAL);
	st.closed = true;
	zassert_equal(cfg_store_purge(&st, image, 4U), -EROFS);
	st.closed = false;
	st.sequence = 0xF0000000U;
	zassert_equal(purge(1, 40U), -ENOSPC, "no number is left");
	st.closed = true; /* a start that found the numbers, but not the settings */
	zassert_ok(cfg_store_format(&st));
	zassert_ok(save(2, 40U), "and now there are");
	zassert_equal(restart(), 2);
}

/* The new settings are there, and the caller knows that an old sector is not clean. */
ZTEST(cfg_store, test_purge_with_a_stuck_sector)
{
	zassert_ok(save(1, 300U));
	f.bad_erase = 1U;
	zassert_equal(purge(2, 40U), -ENOTEMPTY);
	zassert_true(holds(1));
	zassert_equal(restart(), 2);
	zassert_ok(purge(3, 40U));
	zassert_false(holds(1));
	zassert_equal(restart(), 3);
}

/* A write that fails takes the next sector; a flash that writes nothing keeps the old settings. */
ZTEST(cfg_store, test_purge_with_write_errors)
{
	zassert_ok(save(1, 300U));
	f.fail_call = f.calls + 2U;
	f.fail_count = 1U;
	zassert_ok(purge(2, 40U));
	zassert_equal(restart(), 2);
	zassert_false(holds(1));
	f.bad_write = true;
	zassert_equal(purge(3, 40U), -ENOSPC);
	zassert_equal(restart(), 2);
}

/* A failed copy of the start can have the settings too. */
ZTEST(cfg_store, test_purge_after_a_failed_copy)
{
	zassert_ok(save(1, 300U));
	f.mem[SECTOR(0U) + 1000U] = 0U; /* a damaged sector: the start copies */
	fake_power_on(&f);
	f.drop_at = SECTOR(1U) + 200U;
	zassert_equal(start(), 1);
	zassert_not_equal(st.refused, 0U);
	zassert_ok(purge(2, 40U));
	zassert_false(holds(1));
	zassert_equal(restart(), 2);
}

/* No blank sector and no write is good: the settings in use are never erased. */
ZTEST(cfg_store, test_purge_keeps_what_it_cannot_replace)
{
	zassert_ok(save(1, 300U));
	zassert_equal(restart(), 1);
	st.blank = 0U;
	f.bad_write = true;
	zassert_equal(purge(2, 40U), -ENOSPC);
	zassert_true(holds(1));
	zassert_equal(restart(), 1);
}

ZTEST(cfg_store, test_format)
{
	zassert_ok(save(1, 300U));
	zassert_ok(cfg_store_format(&st));
	zassert_false(holds(1));
	zassert_equal(st.blank, 0xFFU);
	zassert_equal(st.sequence, 0U);
	zassert_equal(restart(), -ENOENT);
	zassert_ok(save(2, 300U));
	zassert_equal(restart(), 2);

	/* a store that was locked */
	fake_power_on(&f);
	f.bad_read = 2U;
	zassert_equal(start(), -EIO);
	f.bad_read = 0U;
	zassert_ok(cfg_store_format(&st));
	zassert_ok(save(3, 40U));
	zassert_equal(restart(), 3);
	zassert_false(holds(2));
}

/* The old settings in a sector that stays must not be the newest ones at the next start. */
ZTEST(cfg_store, test_format_with_a_stuck_sector)
{
	zassert_ok(save(1, 300U));
	fake_power_on(&f);
	f.bad_read = 2U;
	zassert_equal(start(), -EIO);
	f.bad_read = 0U;
	f.bad_erase = 1U;
	zassert_equal(cfg_store_format(&st), -ENOTEMPTY);
	zassert_ok(save(2, 40U));
	zassert_equal(restart(), 2);
}
