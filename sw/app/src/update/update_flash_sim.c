/* SPDX-License-Identifier: Apache-2.0 */
/*
 * See update_flash.h. The simulation has no bootloader: this file writes slot 1 and its mark as
 * MCUboot expects them (tests/update_flash compares both). The hash of the firmware that runs, and
 * "on trial", come from the environment, which survives a restart of the program.
 */
#include "update/update_flash.h"

#include <errno.h>
#include <stdlib.h>
#include <string.h>

#include <nsi_host_trampolines.h>
#include <zephyr/storage/flash_map.h>
#include <zephyr/sys/util.h>

#define BLOCK DT_PROP(DT_NODELABEL(flash0), erase_block_size)
#define SLOT PARTITION_ID(slot1_partition)
#define SLOT_SIZE PARTITION_SIZE(slot1_partition)
#define MAGIC_LEN 16U
#define AT_MAGIC (SLOT_SIZE - MAGIC_LEN)
#define AT_KIND (AT_MAGIC - 24U) /* what the mark asks for */
#define KIND_TEST 2U
#define NAME_HASH "LUMNAL_IMAGE_HASH"
#define NAME_TRIAL "LUMNAL_IMAGE_TRIAL"

static const struct flash_area *area;
static uint32_t at; /* the next byte, from the start of the slot */

static int slot_open(void *user)
{
	int rc = flash_area_open(SLOT, &area);

	ARG_UNUSED(user);
	at = BLOCK;
	if (rc == 0) {
		rc = flash_area_erase(area, 0, BLOCK);
	}
	return (rc != 0) ? rc : flash_area_erase(area, (off_t)(SLOT_SIZE - BLOCK), BLOCK);
}

static int slot_write(void *user, const uint8_t *data, size_t len, bool last)
{
	ARG_UNUSED(user);
	ARG_UNUSED(last);
	while (len > 0U) {
		size_t n = MIN(len, BLOCK - (at % BLOCK));
		int rc = ((at % BLOCK) == 0U) ? flash_area_erase(area, (off_t)at, BLOCK) : 0;

		rc = (rc == 0) ? flash_area_write(area, (off_t)at, data, n) : rc;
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

static int slot_mark(void *user)
{
	static const uint8_t magic[MAGIC_LEN] = {0x77, 0xC2, 0x95, 0xF3, 0x60, 0xD2, 0xEF, 0x7F,
						 0x35, 0x52, 0x50, 0x0F, 0x2C, 0xB6, 0x79, 0x80};
	static const uint8_t kind = KIND_TEST;
	int rc = flash_area_write(area, (off_t)AT_MAGIC, magic, sizeof(magic));

	ARG_UNUSED(user);
	return (rc != 0) ? rc : flash_area_write(area, (off_t)AT_KIND, &kind, sizeof(kind));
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
	if (text == NULL) {
		return 0;
	}
	return (hex2bin(text, strlen(text), to, IMAGE_HASH_LEN) == IMAGE_HASH_LEN) ? 0 : -ENOEXEC;
}

const struct update_flash *update_flash_get(void)
{
	static const struct update_flash flash = {.open = slot_open,
						  .write = slot_write,
						  .read = slot_read,
						  .mark = slot_mark,
						  .confirm = slot_confirm,
						  .way_back = slot_way_back,
						  .running_hash = slot_running_hash,
						  .max = (SLOT_SIZE / 4U) * 3U};

	return &flash;
}
