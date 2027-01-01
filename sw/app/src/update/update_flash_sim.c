/* SPDX-License-Identifier: Apache-2.0 */
/*
 * See update_flash.h. This file writes slot 1 and its mark as MCUboot expects them
 * (tests/update_flash compares both). The simulation has no bootloader, and always runs the same
 * program. So a start only changes the names of the firmware, in the environment, which survives a
 * restart of the program: with a mark, the hash is that of the file in slot 1; on a second start
 * without a confirmation, the old hash comes back.
 * LUMNAL_STOP_AT=n stops the program before step n of the slot, as a loss of power.
 */
#include "update/update_flash.h"

#include <errno.h>
#include <stdlib.h>
#include <string.h>

#include <nsi_host_trampolines.h>
#include <nsi_main.h>
#include <zephyr/init.h>
#include <zephyr/logging/log.h>
#include <zephyr/storage/flash_map.h>
#include <zephyr/sys/util.h>

LOG_MODULE_REGISTER(update_sim, LOG_LEVEL_INF);

#define BLOCK DT_PROP(DT_NODELABEL(flash0), erase_block_size)
#define SLOT PARTITION_ID(slot1_partition)
#define SLOT_SIZE PARTITION_SIZE(slot1_partition)
#define UNIT 4U /* of a write */
#define MAGIC_LEN 16U
#define AT_MAGIC (SLOT_SIZE - MAGIC_LEN)
#define AT_KIND (AT_MAGIC - 24U) /* what the mark asks for */
#define KIND_TEST 2U
#define NAME_HASH "LUMNAL_IMAGE_HASH"
#define NAME_TRIAL "LUMNAL_IMAGE_TRIAL"
#define NAME_OLD "LUMNAL_IMAGE_OLD" /* the hash before the trial */
#define NAME_STOP "LUMNAL_STOP_AT"
#define HASH_TEXT ((2U * IMAGE_HASH_LEN) + 1U)
#define STOPPED 9 /* the exit code */

static const struct flash_area *area;
static uint32_t at; /* the next byte, from the start of the slot */

/* Before each change of the slot. */
static void count_step(void)
{
	static uint32_t steps;
	const char *stop = nsi_host_getenv(NAME_STOP);

	steps++;
	if ((stop != NULL) && (strtoul(stop, NULL, 10) == steps)) {
		nsi_exit(STOPPED);
	}
}

static int erase(uint32_t from)
{
	count_step();
	return flash_area_erase(area, (off_t)from, BLOCK);
}

static int put(uint32_t from, const void *data, size_t len)
{
	uint8_t end[UNIT];
	size_t whole = len - (len % UNIT);
	int rc;

	count_step();
	rc = flash_area_write(area, (off_t)from, data, whole);
	if ((rc == 0) && (whole < len)) { /* the last unit, filled as MCUboot does */
		(void)memset(end, 0xFF, sizeof(end));
		(void)memcpy(end, &((const uint8_t *)data)[whole], len - whole);
		rc = flash_area_write(area, (off_t)(from + whole), end, sizeof(end));
	}
	return rc;
}

static int slot_open(void *user)
{
	int rc = flash_area_open(SLOT, &area);

	ARG_UNUSED(user);
	at = BLOCK;
	if (rc == 0) {
		rc = erase(0U);
	}
	return (rc != 0) ? rc : erase(SLOT_SIZE - BLOCK);
}

static int slot_write(void *user, const uint8_t *data, size_t len, bool last)
{
	ARG_UNUSED(user);
	ARG_UNUSED(last);
	while (len > 0U) {
		size_t n = MIN(len, BLOCK - (at % BLOCK));
		int rc = ((at % BLOCK) == 0U) ? erase(at) : 0;

		rc = (rc == 0) ? put(at, data, n) : rc;
		if (rc != 0) {
			return rc;
		}
		at += (uint32_t)n;
		data = &data[n];
		len -= n;
	}
	return 0;
}

static int slot_read(void *user, uint32_t from, uint8_t *to, size_t len)
{
	ARG_UNUSED(user);
	return flash_area_read(area, (off_t)(from + BLOCK), to, len);
}

static const uint8_t magic[MAGIC_LEN] = {0x77, 0xC2, 0x95, 0xF3, 0x60, 0xD2, 0xEF, 0x7F,
					 0x35, 0x52, 0x50, 0x0F, 0x2C, 0xB6, 0x79, 0x80};

static int slot_mark(void *user)
{
	static const uint8_t kind = KIND_TEST;
	int rc = put(AT_MAGIC, magic, sizeof(magic));

	ARG_UNUSED(user);
	return (rc != 0) ? rc : put(AT_KIND, &kind, sizeof(kind));
}

static int slot_confirm(void *user)
{
	ARG_UNUSED(user);
	return (nsi_host_setenv(NAME_TRIAL, "0", 1) == 0) ? 0 : -EIO;
}

static bool slot_way_back(void *user)
{
	const char *text = nsi_host_getenv(NAME_TRIAL);

	ARG_UNUSED(user);
	return (text != NULL) && (strcmp(text, "1") == 0);
}

/* Without the name: a hash that no file has. */
static int slot_running_hash(void *user, uint8_t to[IMAGE_HASH_LEN])
{
	const char *text = nsi_host_getenv(NAME_HASH);

	ARG_UNUSED(user);
	(void)memset(to, 0, IMAGE_HASH_LEN);
	if ((text == NULL) || (text[0] == '\0')) {
		return 0;
	}
	return (hex2bin(text, strlen(text), to, IMAGE_HASH_LEN) == IMAGE_HASH_LEN) ? 0 : -ENOEXEC;
}

static const struct update_flash flash = {.open = slot_open,
					  .write = slot_write,
					  .read = slot_read,
					  .mark = slot_mark,
					  .confirm = slot_confirm,
					  .way_back = slot_way_back,
					  .running_hash = slot_running_hash,
					  .max = (SLOT_SIZE / 4U) * 3U};

const struct update_flash *update_flash_get(void) { return &flash; }

static bool is_marked(void)
{
	uint8_t end[MAGIC_LEN] = {0};
	uint8_t kind = 0U;

	return (flash_area_read(area, (off_t)AT_MAGIC, end, sizeof(end)) == 0) &&
	       (memcmp(end, magic, sizeof(end)) == 0) &&
	       (flash_area_read(area, (off_t)AT_KIND, &kind, sizeof(kind)) == 0) &&
	       (kind == KIND_TEST);
}

/* What the bootloader does at a start, without its check of the signature. */
int update_flash_sim_boot(void)
{
	static const struct image_read from = {.read = slot_read};
	uint8_t new[IMAGE_HASH_LEN];
	const char *hash = nsi_host_getenv(NAME_HASH);
	const char *old = nsi_host_getenv(NAME_OLD);
	char text[HASH_TEXT];
	int rc = flash_area_open(SLOT, &area);

	if (rc != 0) {
		return rc;
	}
	if (slot_way_back(NULL) && (old != NULL)) {
		(void)nsi_host_setenv(NAME_HASH, old, 1);
		(void)nsi_host_setenv(NAME_TRIAL, "0", 1);
		LOG_INF("no confirmation: the old firmware is back");
	} else if (is_marked()) {
		rc = image_hash(&from, flash.max, new);
		if (rc == 0) {
			(void)nsi_host_setenv(NAME_OLD, (hash != NULL) ? hash : "", 1);
			(void)bin2hex(new, sizeof(new), text, sizeof(text));
			(void)nsi_host_setenv(NAME_HASH, text, 1);
			(void)nsi_host_setenv(NAME_TRIAL, "1", 1);
		}
		LOG_INF("a mark in slot 1: %d", rc);
		rc = flash_area_erase(area, (off_t)(SLOT_SIZE - BLOCK), BLOCK);
	} else {
		/* the same firmware as before */
	}
	return rc;
}

SYS_INIT(update_flash_sim_boot, APPLICATION, CONFIG_APPLICATION_INIT_PRIORITY);
