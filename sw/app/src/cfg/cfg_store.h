/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Settings in flash that survive a power cut at any moment, and a wipe that a cut cannot undo
 * (SW-023, SW-024, SW-025; ADR-0042; the rules are in plan 33, section 4.2). Pure C.
 *
 * Only cfg_store_start, cfg_store_purge and cfg_store_format erase. Before the main loop runs,
 * cfg_store_put does a complete save. For a save during operation, cfg_store_begin makes a slot in
 * RAM. The caller then writes and checks it in this order: the first CFG_ALIGN bytes; the rest
 * without the last CFG_ALIGN bytes; a comparison of all that; the last CFG_ALIGN bytes; a
 * comparison of them. If something fails, cfg_store_failed. The order is important: the last part
 * says that the slot was complete and correct before a power cut.
 */
#ifndef LUMNAL_CFG_STORE_H
#define LUMNAL_CFG_STORE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define CFG_SECTORS 8U
#define CFG_SECTOR_SIZE 4096U
#define CFG_ALIGN 32U /* all parts have a multiple of this size */
#define CFG_MARK 32U  /* before the first slot of a sector: the erase was complete */
#define CFG_HEAD 44U  /* the payload starts here in a slot */
#define CFG_PAYLOAD_MAX 1936U
#define CFG_SLOT_MAX 2016U
#define CFG_PIECE 64U

struct cfg_flash { /* each returns 0 or a negative errno */
	int (*read)(void *user, uint32_t offset, void *to, size_t len);
	int (*write)(void *user, uint32_t offset, const void *from, size_t len);
	int (*erase)(void *user, uint32_t offset, size_t len);
	void *user;
};

struct cfg_store {
	const struct cfg_flash *flash;
	uint32_t sequence; /* the highest number used */
	uint8_t sector;	   /* of the last slot; the search for a blank one starts after it */
	uint16_t end;	   /* next free offset in it; CFG_SECTOR_SIZE: no sector in use */
	uint8_t blank;	   /* one bit for each blank sector */
	uint8_t stuck;	   /* one bit for each sector that the start could not erase */
	uint8_t refused;   /* one bit for each sector where a copy failed: not used in this run */
	uint8_t keep;	   /* one bit for each sector that a purge must not erase first */
	bool closed;	   /* the start gave -EIO or -ENOTEMPTY: cfg_store_begin gives -EROFS */
};

/* Loads, cleans, and completes a wipe. payload has CFG_PAYLOAD_MAX bytes. 0: loaded. In all other
 * cases *len is 0. -ENOENT: no settings. -EIO: the store is locked until the next start (rules 4
 * and 7). -ENOTEMPTY: a wipe is not complete (rule 17). */
int cfg_store_start(struct cfg_store *s, const struct cfg_flash *flash, uint8_t *payload,
		    size_t *len);

/* Makes the slot in place: the payload is already at slot + CFG_HEAD. Uses a new number and
 * reserves the place. Gives the offset in the area and the size. For a wipe, len must be 0.
 * 0, -EINVAL (len), -ENOSPC (no place, rule 9), -EROFS (closed). */
int cfg_store_begin(struct cfg_store *s, uint8_t slot[CFG_SLOT_MAX], size_t len, bool wipe,
		    uint32_t *offset, size_t *size);

/* Makes, writes and checks a slot that is not a wipe, in the order above; the payload is at
 * slot + CFG_HEAD. After an error it tries one time more in another sector. It blocks for the
 * complete slot, so use it only before the main loop. 0, the errors of cfg_store_begin, or -EIO. */
int cfg_store_put(struct cfg_store *s, uint8_t slot[CFG_SLOT_MAX], size_t len);

/*
 * As cfg_store_put, but no byte of another image stays in the flash (SYS-041; plan 39 section 4.7).
 * The new image is written and checked in a sector of its own before the other sectors are erased,
 * so a power cut leaves the old settings or the new ones. Only before the main loop: it can erase
 * each sector. The settings in use are those of cfg_store_start or cfg_store_put. 0, -EINVAL,
 * -EROFS, -ENOSPC (no blank sector could be made, or it takes no image: the old settings stay), or
 * -ENOTEMPTY (a sector cannot be erased; the new settings are there).
 */
int cfg_store_purge(struct cfg_store *s, uint8_t slot[CFG_SLOT_MAX], size_t len);

/*
 * Erases each sector, also in a store that is closed; after that it can be used. A power cut can
 * leave some of the old settings. Call it after cfg_store_start, and only before the main loop.
 * 0 or -ENOTEMPTY (a sector cannot be erased).
 */
int cfg_store_format(struct cfg_store *s);

/* The write or the check failed: the next slot goes to a blank sector (rule 11). */
void cfg_store_failed(struct cfg_store *s);

/* There is a place for one more slot of the largest size (rule 10). */
bool cfg_store_room(const struct cfg_store *s);

#endif /* LUMNAL_CFG_STORE_H */
