/* SPDX-License-Identifier: Apache-2.0 */
/* See cfg_flash_zephyr.h. */
#include "cfg_flash_zephyr.h"

#include <zephyr/storage/flash_map.h>
#include <zephyr/sys/util.h>

/* the flash with the partitions of the board */
#define FLASH_NODE DT_NODELABEL(flash0)

BUILD_ASSERT(PARTITION_SIZE(cfg_partition) == (CFG_SECTORS * CFG_SECTOR_SIZE),
	     "plan 33: 8 sectors for the settings");
BUILD_ASSERT((PARTITION_OFFSET(cfg_partition) % CFG_SECTOR_SIZE) == 0U,
	     "the settings start at a sector");
BUILD_ASSERT(PARTITION_SIZE(id_partition) == (CFG_SECTORS * CFG_SECTOR_SIZE),
	     "plan 36: 8 sectors for the identity");
BUILD_ASSERT((PARTITION_OFFSET(id_partition) % CFG_SECTOR_SIZE) == 0U,
	     "the identity starts at a sector");
BUILD_ASSERT(PARTITION_SIZE(conn_partition) == (CFG_SECTORS * CFG_SECTOR_SIZE),
	     "plan 38: 8 sectors for the connection");
BUILD_ASSERT((PARTITION_OFFSET(conn_partition) % CFG_SECTOR_SIZE) == 0U,
	     "the connection starts at a sector");
BUILD_ASSERT(DT_PROP(FLASH_NODE, erase_block_size) == CFG_SECTOR_SIZE, "size of a sector");
BUILD_ASSERT((CFG_ALIGN % DT_PROP(FLASH_NODE, write_block_size)) == 0U, "size of a write");

static int part_read(void *user, uint32_t offset, void *to, size_t len)
{
	return flash_area_read((const struct flash_area *)user, (off_t)offset, to, len);
}

static int part_write(void *user, uint32_t offset, const void *from, size_t len)
{
	return flash_area_write((const struct flash_area *)user, (off_t)offset, from, len);
}

static int part_erase(void *user, uint32_t offset, size_t len)
{
	return flash_area_erase((const struct flash_area *)user, (off_t)offset, len);
}

static int open_area(uint8_t id, struct cfg_flash *to)
{
	const struct flash_area *area = NULL;
	int rc = flash_area_open(id, &area);

	if (rc != 0) {
		return rc;
	}
	*to = (struct cfg_flash){part_read, part_write, part_erase, (void *)area};
	return 0;
}

int cfg_flash_zephyr_open(struct cfg_flash *to)
{
	return open_area(PARTITION_ID(cfg_partition), to);
}

int cfg_flash_zephyr_open_identity(struct cfg_flash *to)
{
	return open_area(PARTITION_ID(id_partition), to);
}

#if defined(CONFIG_LUMNAL_POLL)
int cfg_flash_zephyr_open_connection(struct cfg_flash *to)
{
	return open_area(PARTITION_ID(conn_partition), to);
}
#endif
