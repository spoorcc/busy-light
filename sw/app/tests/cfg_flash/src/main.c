/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The settings on the partition of the simulated flash of Zephyr (TC-371, TC-372; SW-023, SW-024).
 * This flash refuses a write to bytes that are not blank, and a write that is not aligned.
 */
#include <errno.h>
#include <stdio.h>
#include <string.h>

#include <zephyr/device.h>
#include <zephyr/drivers/flash/flash_simulator.h>
#include <zephyr/kernel.h>
#include <zephyr/storage/flash_map.h>
#include <zephyr/ztest.h>

#include "cfg/cfg_flash_zephyr.h"
#include "cfg/cfg_service.h"

/* the area that the test uses */
#define AREA_START (area_start)
#define AREA_END (area_start + (off_t)PARTITION_SIZE(cfg_partition))

static off_t area_start = (off_t)PARTITION_OFFSET(cfg_partition);

static const struct device *const dev = DEVICE_DT_GET(DT_NODELABEL(flashcontroller0));
static struct cfg_flash flash;
static uint8_t *memory;
static size_t memory_size;
static uint32_t now_ms;
static struct {
	uint32_t bytes;
	uint32_t erases;
	uint32_t outside;
} seen;

static int on_write(const struct device *unused, off_t at, uint8_t data)
{
	ARG_UNUSED(unused);
	seen.bytes++;
	seen.outside += ((at < AREA_START) || (at >= AREA_END)) ? 1U : 0U;
	return data;
}

/* With this callback the simulator leaves the erase to the test. */
static int on_erase(const struct device *unused, off_t at)
{
	ARG_UNUSED(unused);
	seen.erases++;
	if ((at < AREA_START) || (at >= AREA_END)) {
		seen.outside++;
		return -EIO;
	}
	(void)memset(&memory[at], 0xFF, CFG_SECTOR_SIZE);
	return 0;
}

static void *setup(void)
{
	static const struct flash_simulator_cb cb = {on_write, on_erase};

	memory = flash_simulator_get_memory(dev, &memory_size);
	zassert_not_null(memory);
	flash_simulator_set_callbacks(dev, &cb);
	return NULL;
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	area_start = (off_t)PARTITION_OFFSET(cfg_partition);
	(void)memset(memory, 0x5A, memory_size);
	(void)memset(&seen, 0, sizeof(seen));
	zassert_ok(cfg_flash_zephyr_open(&flash));
	zassert_equal(cfg_service_init(CFG_SETTINGS, &flash), -ENOENT);
	zassert_equal(seen.erases, CFG_SECTORS, "a new device has no marks");
}

static void after(void *unused)
{
	ARG_UNUSED(unused);
	zassert_equal(seen.outside, 0U);
	for (size_t at = 0U; at < memory_size; at++) {
		if (((off_t)at < AREA_START) || ((off_t)at >= AREA_END)) {
			zassert_equal(memory[at], 0x5A, "changed outside at %zu", at);
		}
	}
}

/* One pass of the main loop: no erase, and at most one write of 64 bytes (TC-372). */
static void pass(void)
{
	uint32_t bytes = seen.bytes;
	uint32_t erases = seen.erases;

	now_ms += 20U;
	cfg_service_step(now_ms);
	zassert_equal(seen.erases, erases);
	zassert_true((seen.bytes - bytes) <= CFG_PIECE);
}

static enum cfg_service_state settle(void)
{
	for (uint32_t i = 0U; (i < 1000U) && (cfg_service_state(CFG_SETTINGS) == CFG_PENDING);
	     i++) {
		pass();
	}
	return cfg_service_state(CFG_SETTINGS);
}

ZTEST(cfg_flash, test_a_setting_is_there_after_a_start)
{
	char back[8] = {0};

	zassert_ok(cfg_service_set(CFG_SETTINGS, CFG_ID_FLOW, "abc", 3U));
	zassert_equal(settle(), CFG_SAVED);
	zassert_ok(cfg_service_init(CFG_SETTINGS, &flash));
	zassert_equal(cfg_service_get(CFG_SETTINGS, CFG_ID_FLOW, back, sizeof(back)), 3);
	zassert_str_equal(back, "abc");
}

ZTEST(cfg_flash, test_no_erase_in_operation)
{
	static char value[1000]; /* two slots in a sector */
	uint32_t saves = 0U;
	char back[8] = {0};
	int rc = 0;

	while ((rc == 0) && (saves < 100U)) {
		saves++;
		(void)memset(value, 'a' + (int)(saves % 26U), sizeof(value));
		rc = cfg_service_set(CFG_SETTINGS, CFG_ID_FLOW, value, sizeof(value));
		(void)settle();
	}
	zassert_equal(rc, -EAGAIN);
	zassert_true(saves > 10U, "%u", saves);
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_FULL);
	zassert_ok(cfg_service_wipe(CFG_SETTINGS));
	zassert_equal(settle(), CFG_WIPED);
	for (uint32_t i = 0U; i < 100U; i++) {
		pass();
	}
	zassert_equal(cfg_service_init(CFG_SETTINGS, &flash), -ENOENT);
	zassert_equal(cfg_service_get(CFG_SETTINGS, CFG_ID_FLOW, back, sizeof(back)), -ENOENT);
	for (size_t at = AREA_START; at < (size_t)AREA_END - 8U; at++) {
		zassert_false((memory[at] >= 'a') &&
				  (memcmp(&memory[at], &memory[at + 1U], 7U) == 0) &&
				  (memory[at] <= 'z'),
			      "SW-025: an old value at %zu", at);
	}
}

/* SW-027, SW-029: the identity and the connection have their own areas. */
static void check_area(int (*open_it)(struct cfg_flash *to), off_t start, const char *text)
{
	static uint8_t slot[CFG_SLOT_MAX];
	static struct cfg_store store;
	size_t n = strlen(text);
	size_t len = 0U;

	(void)memset(memory, 0x5A, memory_size);
	(void)memset(&store, 0, sizeof(store));
	area_start = start; /* a write outside of it is an error */
	zassert_ok(open_it(&flash));
	zassert_equal(cfg_store_start(&store, &flash, &slot[CFG_HEAD], &len), -ENOENT);
	(void)memset(slot, 0, sizeof(slot));
	(void)memcpy(&slot[CFG_HEAD], text, n);
	zassert_ok(cfg_store_put(&store, slot, n));
	(void)memset(slot, 0, sizeof(slot));
	zassert_ok(cfg_store_start(&store, &flash, &slot[CFG_HEAD], &len));
	zassert_equal(len, n);
	zassert_mem_equal(&slot[CFG_HEAD], text, n);
}

ZTEST(cfg_flash, test_the_other_areas)
{
	const off_t start[] = {(off_t)PARTITION_OFFSET(cfg_partition),
			       (off_t)PARTITION_OFFSET(id_partition),
			       (off_t)PARTITION_OFFSET(conn_partition)};

	for (size_t i = 1U; i < ARRAY_SIZE(start); i++) {
		zassert_true(start[i] >= (start[i - 1U] + (off_t)PARTITION_SIZE(cfg_partition)));
	}
	check_area(cfg_flash_zephyr_open_identity, start[1], "one identity");
	check_area(cfg_flash_zephyr_open_connection, start[2], "a connection");
}

ZTEST_SUITE(cfg_flash, NULL, setup, before, after, NULL);
