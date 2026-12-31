/* SPDX-License-Identifier: Apache-2.0 */
/* See update_flash.h. The slots of a chip with MCUboot (ADR-0007): Zephyr writes the file and the
 * marks. The way to swap is "offset", so the file starts one block after the start of the slot. */
#include "update/update_flash.h"

#include <errno.h>

#include <zephyr/dfu/flash_img.h>
#include <zephyr/dfu/mcuboot.h>
#include <zephyr/storage/flash_map.h>

#define BLOCK DT_PROP(DT_NODELABEL(flash0), erase_block_size)
#define SLOT_SIZE PARTITION_SIZE(slot1_partition)

BUILD_ASSERT(IS_ENABLED(CONFIG_MCUBOOT_BOOTLOADER_MODE_SWAP_USING_OFFSET),
	     "the file starts at BLOCK");
BUILD_ASSERT(IS_ENABLED(CONFIG_IMG_ERASE_PROGRESSIVELY), "SW-024: a short stop for each block");
BUILD_ASSERT(PARTITION_SIZE(slot0_partition) == SLOT_SIZE, "a file fits in both slots");

static struct flash_img_context image;

static int read_slot(uint8_t id, uint32_t at, uint8_t *to, size_t len)
{
	const struct flash_area *area = NULL;
	int rc = flash_area_open(id, &area);

	if (rc == 0) {
		rc = flash_area_read(area, (off_t)at, to, len);
		flash_area_close(area);
	}
	return rc;
}

static int slot_open(void *user)
{
	ARG_UNUSED(user);
	return flash_img_init(&image);
}

static int slot_write(void *user, const uint8_t *data, size_t len, bool last)
{
	ARG_UNUSED(user);
	return flash_img_buffered_write(&image, data, len, last);
}

static int slot_read(void *user, uint32_t at, uint8_t *to, size_t len)
{
	ARG_UNUSED(user);
	return read_slot(PARTITION_ID(slot1_partition), at + BLOCK, to, len);
}

static int slot_mark(void *user)
{
	ARG_UNUSED(user);
	return boot_request_upgrade(BOOT_UPGRADE_TEST);
}

static int slot_confirm(void *user)
{
	ARG_UNUSED(user);
	return boot_write_img_confirmed();
}

static bool slot_way_back(void *user)
{
	ARG_UNUSED(user);
	return mcuboot_swap_type() == BOOT_SWAP_TYPE_REVERT;
}

static int read_running(void *user, uint32_t at, uint8_t *to, size_t len)
{
	ARG_UNUSED(user);
	return read_slot(PARTITION_ID(slot0_partition), at, to, len);
}

static int slot_running_hash(void *user, uint8_t to[IMAGE_HASH_LEN])
{
	const struct image_read from = {.read = read_running};

	ARG_UNUSED(user);
	return image_hash(&from, SLOT_SIZE, to);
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
