/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The settings in RAM, and their save in small steps of the main loop (SW-023, SW-024, SW-025; plan
 * 33, section 4.3). The main loop calls cfg_service_step one time in each pass: it writes at most
 * CFG_PIECE bytes for all areas together, and never erases.
 */
#ifndef LUMNAL_CFG_SERVICE_H
#define LUMNAL_CFG_SERVICE_H

#include <stddef.h>
#include <stdint.h>

#include "cfg_records.h"
#include "cfg_store.h"

/* Each area is a store in its own partition, so they do not share room or a wipe (ADR-0046). */
enum cfg_area {
	CFG_SETTINGS,
#if defined(CONFIG_LUMNAL_POLL)
	CFG_CONNECTION, /* the login and the certificate of a server (SW-029) */
#endif
	CFG_AREAS
};

enum cfg_service_state {
	CFG_SAVED,   /* the flash has all changes */
	CFG_PENDING, /* a change or a wipe is on its way */
	CFG_FAILED,  /* three attempts failed, or a wipe has no place */
	CFG_FULL,    /* no change is possible before the next start */
	CFG_WIPED,   /* the wipe is in force: start the device again */
	CFG_LOCKED,  /* the flash cannot be read: defaults, no change */
	CFG_UNCLEAN  /* a wipe is not complete: defaults, no change */
};

/* Before the loop: loads, cleans, and completes a wipe. The result of cfg_store_start. NULL: the
 * flash cannot be opened, -EIO. `flash` must stay valid. */
int cfg_service_init(enum cfg_area area, const struct cfg_flash *flash);

/* A buffer of CFG_SLOT_MAX that is free before the main loop runs, for reset_complete. Call
 * cfg_service_init again after its use. */
uint8_t *cfg_service_slot(void);

/* Any thread. As cfg_records_get. */
int cfg_service_get(enum cfg_area area, uint16_t id, void *to, size_t cap);

/* Any thread. n = 0 deletes. 0, -EINVAL (cfg_records_set), -ENOSPC (settings too large), -EAGAIN
 * (no room before the next start), -ESHUTDOWN (after a wipe), -EROFS (locked or not clean). */
int cfg_service_set(enum cfg_area area, uint16_t id, const void *from, size_t n);

/* Any thread. The same for more records: all of them, in one save, or none (SW-030). */
int cfg_service_set_all(enum cfg_area area, const struct cfg_change *c, size_t count);

/* Any thread. The area is empty at once. Start the device again only when the state is
 * CFG_WIPED. 0 or -EROFS. */
int cfg_service_wipe(enum cfg_area area);

/* The main loop only. */
void cfg_service_step(uint32_t now_ms);

/* Any thread. */
enum cfg_service_state cfg_service_state(enum cfg_area area);

#endif /* LUMNAL_CFG_SERVICE_H */
