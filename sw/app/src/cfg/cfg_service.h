/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The settings in RAM, and their save in small steps of the main loop (SW-023, SW-024, SW-025; plan
 * 33, section 4.3). The main loop calls cfg_service_step one time in each pass: it writes at most
 * CFG_PIECE bytes and never erases.
 */
#ifndef LUMNAL_CFG_SERVICE_H
#define LUMNAL_CFG_SERVICE_H

#include <stddef.h>
#include <stdint.h>

#include "cfg_records.h"
#include "cfg_store.h"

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
int cfg_service_init(const struct cfg_flash *flash);

/* Any thread. As cfg_records_get. */
int cfg_service_get(uint16_t id, void *to, size_t cap);

/* Any thread. n = 0 deletes. 0, -EINVAL (cfg_records_set), -ENOSPC (settings too large), -EAGAIN
 * (no room before the next start), -ESHUTDOWN (after a wipe), -EROFS (locked or not clean). */
int cfg_service_set(uint16_t id, const void *from, size_t n);

/* Any thread. The settings are the defaults at once. Start the device again only when the state is
 * CFG_WIPED. 0 or -EROFS. */
int cfg_service_wipe(void);

/* The main loop only. */
void cfg_service_step(uint32_t now_ms);

/* Any thread. */
enum cfg_service_state cfg_service_state(void);

#endif /* LUMNAL_CFG_SERVICE_H */
