/* SPDX-License-Identifier: Apache-2.0 */
/* The flash of the settings store on the partition cfg_partition (plan 33, SW-023), and of the
 * identity on id_partition (plan 36, SW-027), and of the connection to Jenkins on conn_partition
 * (plan 38, SW-029). */
#ifndef LUMNAL_CFG_FLASH_ZEPHYR_H
#define LUMNAL_CFG_FLASH_ZEPHYR_H

#include "cfg_store.h"

/* 0, or a negative errno: the flash is not ready, and *to does not change. */
int cfg_flash_zephyr_open(struct cfg_flash *to);
int cfg_flash_zephyr_open_identity(struct cfg_flash *to);
#if defined(CONFIG_LUMNAL_POLL)
int cfg_flash_zephyr_open_connection(struct cfg_flash *to);
#endif

#endif /* LUMNAL_CFG_FLASH_ZEPHYR_H */
