/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The slot of the new firmware and the marks for the bootloader (SYS-029, plan 40 section 4.1).
 * update_flash_mcuboot.c is for a chip with the bootloader, update_flash_sim.c for the simulation.
 * Each function gives 0 or a negative error.
 */
#ifndef LUMNAL_UPDATE_FLASH_H
#define LUMNAL_UPDATE_FLASH_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "update/image_check.h"

struct update_flash {
	/* A new file. The first erase is here, so the ring must show the update first (SW-024). */
	int (*open)(void *user);
	/* The next bytes, with an erase of each block before its first byte. last: the file ends.
	 */
	int (*write)(void *user, const uint8_t *data, size_t len, bool last);
	int (*read)(void *user, uint32_t at, uint8_t *to, size_t len); /* 0 is the header */
	int (*mark)(void *user);      /* the next start is a trial of the new firmware */
	int (*confirm)(void *user);   /* the firmware that runs stays */
	bool (*way_back)(void *user); /* it runs on trial */
	int (*running_hash)(void *user, uint8_t to[IMAGE_HASH_LEN]);
	uint32_t max; /* of a file */
	void *user;
};

const struct update_flash *update_flash_get(void);

#endif
