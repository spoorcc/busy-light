/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Plan 40 U3 (TC-029 for SYS-029, TC-372 for SW-024): the slot after an upload, for the chip and
 * for the simulation. Both must leave the same bytes, because only MCUboot itself reads those of
 * the chip.
 */
#include <errno.h>
#include <string.h>

#include <zephyr/drivers/flash.h>
#include <zephyr/storage/flash_map.h>
#include <zephyr/sys/util.h>
#include <zephyr/ztest.h>
#if !defined(CONFIG_BOOTLOADER_MCUBOOT)
#include <nsi_host_trampolines.h>
#endif

#include "files.h"
#include "update/update_flash.h"

#define SLOT_SIZE PARTITION_SIZE(slot1_partition)
#define BLOCK 4096U
#define TRAILER (SLOT_SIZE - BLOCK)

static const uint8_t magic[16] = {0x77, 0xC2, 0x95, 0xF3, 0x60, 0xD2, 0xEF, 0x7F,
				  0x35, 0x52, 0x50, 0x0F, 0x2C, 0xB6, 0x79, 0x80};
static uint8_t slot[SLOT_SIZE];
static const struct update_flash *flash;

static const struct flash_area *area(uint8_t id)
{
	const struct flash_area *a = NULL;

	zassert_ok(flash_area_open(id, &a));
	return a;
}
#define SLOT0 area(PARTITION_ID(slot0_partition))
#define SLOT1 area(PARTITION_ID(slot1_partition))

static void look(void) { zassert_ok(flash_area_read(SLOT1, 0, slot, sizeof(slot))); }

static bool is_erased(uint32_t from, uint32_t len)
{
	for (uint32_t i = 0U; i < len; i++) {
		if (slot[from + i] != 0xFFU) {
			return false;
		}
	}
	return true;
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	flash = update_flash_get();
	zassert_ok(flash_area_erase(SLOT0, 0, SLOT_SIZE));
	zassert_ok(flash_area_erase(SLOT1, 0, SLOT_SIZE));
}

/* In pieces of the web page. */
static void write_file(const uint8_t *from, size_t size)
{
	for (size_t at = 0U; at < size; at += 4096U) {
		size_t n = MIN(4096U, size - at);

		zassert_ok(flash->write(flash->user, &from[at], n, (at + n) == size));
	}
}

ZTEST(update_flash, test_the_slot_after_an_upload)
{
	uint8_t back[300];

	/* the slot is full of an old image, with a good, a half and a damaged mark */
	for (uint32_t kind = 0U; kind < 3U; kind++) {
		(void)memset(slot, 0x5A, sizeof(slot));
		(void)memset(&slot[TRAILER], 0xFF, BLOCK);
		if (kind == 2U) {
			(void)memset(&slot[SLOT_SIZE - 40U], 0, 40U);
		} else {
			(void)memcpy(&slot[SLOT_SIZE - 16U], magic, (kind == 0U) ? 16U : 8U);
		}
		zassert_ok(flash_area_erase(SLOT1, 0, SLOT_SIZE));
		zassert_ok(flash_area_write(SLOT1, 0, slot, sizeof(slot)));

		zassert_ok(flash->open(flash->user));
		write_file(file_good, sizeof(file_good));
		look();
		zassert_true(is_erased(0U, BLOCK), "the first block is for the bootloader");
		zassert_mem_equal(&slot[BLOCK], file_good, sizeof(file_good));
		zassert_true(is_erased(TRAILER, BLOCK), "no old mark");
		zassert_equal(slot[TRAILER - 1U], 0x5AU, "an erase for the used blocks only");
		zassert_ok(flash->read(flash->user, 1000U, back, sizeof(back)));
		zassert_mem_equal(back, &file_good[1000], sizeof(back));

		zassert_ok(flash->mark(flash->user));
		look();
		zassert_mem_equal(&slot[SLOT_SIZE - 16U], magic, sizeof(magic));
		zassert_equal(slot[SLOT_SIZE - 40U], 2U, "a trial start");
		zassert_true(is_erased(SLOT_SIZE - 39U, 23U), "not permanent");
		zassert_true(is_erased(TRAILER, BLOCK - 40U));
		zassert_mem_equal(&slot[BLOCK], file_good, sizeof(file_good));
	}
}

/* Each erase is just before the write to the block, so the processor never stops for long. */
ZTEST(update_flash, test_the_erases_are_spread)
{
	(void)memset(slot, 0x5A, sizeof(slot));
	zassert_ok(flash_area_write(SLOT1, 0, slot, TRAILER));
	zassert_ok(flash->open(flash->user));
	look();
	zassert_equal(slot[BLOCK], 0x5AU);
	zassert_ok(flash->write(flash->user, file_good, 4096U, false));
	look();
	zassert_mem_equal(&slot[BLOCK], file_good, 3584U);
	zassert_equal(slot[4U * BLOCK], 0x5AU, "at most one block more");
}

/* The flash takes units of 4 bytes, but a file can have each length. */
ZTEST(update_flash, test_a_file_of_each_length)
{
	for (uint32_t less = 0U; less < 4U; less++) {
		size_t size = 8192U - less;

		zassert_ok(flash->open(flash->user));
		write_file(file_good, size);
		look();
		zassert_mem_equal(&slot[BLOCK], file_good, size);
		zassert_true(is_erased(BLOCK + size, less));
		zassert_ok(flash->mark(flash->user));
	}
}

ZTEST(update_flash, test_the_largest_file)
{
	uint8_t end[4] = {0};

	zassert_equal(flash->max, 322560U);
	(void)memset(slot, 0x77, sizeof(slot));
	zassert_ok(flash->open(flash->user));
	write_file(slot, flash->max);
	zassert_ok(flash->read(flash->user, flash->max - 4U, end, sizeof(end)));
	zassert_equal(end[3], 0x77U);
	zassert_ok(flash->mark(flash->user));
}

#if defined(CONFIG_BOOTLOADER_MCUBOOT)
/* The trailer that MCUboot leaves in slot 0 after the swap to a new image. */
static void set_trial(void)
{
	static const uint8_t done[4] = {1U, 0xFFU, 0xFFU, 0xFFU};

	zassert_ok(flash_area_write(SLOT0, SLOT_SIZE - 16U, magic, sizeof(magic)));
	zassert_ok(flash_area_write(SLOT0, SLOT_SIZE - 32U, done, sizeof(done)));
}
static void set_running(void)
{
	(void)memset(slot, 0xFF, sizeof(slot));
	(void)memcpy(slot, file_good, sizeof(file_good));
	zassert_ok(flash_area_write(SLOT0, 0, slot, ROUND_UP(sizeof(file_good), 4U)));
}
#else
static void set_trial(void) { (void)nsi_host_setenv("LUMNAL_IMAGE_TRIAL", "1", 1); }
static void set_running(void)
{
	static char text[65];

	(void)bin2hex(&file_good[32U + 40000U + 16U + 8U], 32U, text, sizeof(text));
	(void)nsi_host_setenv("LUMNAL_IMAGE_HASH", text, 1);
}
int update_flash_sim_boot(void);
static void expect_running(const char *hash, bool trial)
{
	zassert_ok(update_flash_sim_boot());
	zassert_str_equal(nsi_host_getenv("LUMNAL_IMAGE_HASH"), hash);
	zassert_equal(flash->way_back(flash->user), trial);
}
/* The start of the simulated device after an upload: a trial, and the way back. */
ZTEST(update_flash, test_the_starts_of_the_simulation)
{
	static char new[65];
	char old[65];

	(void)bin2hex(&file_good[32U + 40000U + 16U + 8U], 32U, new, sizeof(new));
	(void)memset(old, '1', 64U);
	old[64] = '\0';
	for (uint32_t way = 0U; way < 3U; way++) {
		(void)nsi_host_setenv("LUMNAL_IMAGE_HASH", old, 1);
		(void)nsi_host_setenv("LUMNAL_IMAGE_TRIAL", "0", 1);
		zassert_ok(flash->open(flash->user));
		write_file(file_good, sizeof(file_good));
		expect_running(old, false); /* without a mark */
		if (way == 2U) {
			zassert_ok(flash_area_erase(SLOT1, BLOCK, BLOCK));
		}
		zassert_ok(flash->mark(flash->user));
		if (way == 2U) {
			expect_running(old, false); /* no firmware in the slot */
			continue;
		}
		expect_running(new, true);
		if (way == 0U) {
			zassert_ok(flash->confirm(flash->user));
			expect_running(new, false);
			expect_running(new, false);
		} else {
			expect_running(old, false);
			expect_running(old, false);
		}
	}
}

ZTEST(update_flash, test_a_wrong_hash_in_the_environment)
{
	uint8_t hash[32];

	(void)nsi_host_setenv("LUMNAL_IMAGE_HASH", "12", 1);
	zassert_equal(flash->running_hash(flash->user, hash), -ENOEXEC);
	(void)nsi_host_setenv("LUMNAL_IMAGE_HASH", "zz", 1);
	zassert_equal(flash->running_hash(flash->user, hash), -ENOEXEC);
}
#endif

ZTEST(update_flash, test_the_firmware_that_runs)
{
	uint8_t hash[32];

	zassert_false(flash->way_back(flash->user), "from USB");
	set_trial();
	zassert_true(flash->way_back(flash->user));
	zassert_ok(flash->confirm(flash->user));
	zassert_false(flash->way_back(flash->user));
	set_running();
	zassert_ok(flash->running_hash(flash->user, hash));
	zassert_mem_equal(hash, &file_good[32U + 40000U + 16U + 8U], sizeof(hash));
}

ZTEST_SUITE(update_flash, NULL, NULL, before, NULL, NULL);
