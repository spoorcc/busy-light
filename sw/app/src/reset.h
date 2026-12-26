/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Setup again, and the factory reset (SYS-041, SYS-017; ADR-0039, ADR-0049; plan 39 section 4.7).
 * A reset is a word in the RAM that survives a restart, and a restart. All work on the flash is at
 * the next start, before the main loop, so a full or locked store cannot stop it.
 */
#ifndef LUMNAL_RESET_H
#define LUMNAL_RESET_H

#include "app_flash.h"

/* The numbers are in the flash (CFG_ID_RESET): they stay for ever. */
enum reset_kind {
	RESET_NONE = 0,
	RESET_SETUP = 1,  /* removes the network, the web password and the key of the marks */
	RESET_FACTORY = 2 /* keeps only the unit passphrase */
};

/* What the start gives. slot: a free buffer of CFG_SLOT_MAX; it is cleared at the end. pass: feeds
 * the watchdog; one step between two calls can erase two areas of settings. */
struct reset_tools {
	uint8_t *slot;
	void (*pass)(void);
	void (*recorded)(void); /* from now on the flash remembers the reset: the word can go */
};

/*
 * Does the reset that was asked, or completes the one that a power cut stopped. The numbers of the
 * steps are those of the plan. 0: done, or there was nothing to do. -ENOTEMPTY: old settings are
 * still in the flash, and the next start tries again. -EIO: "setup again" is not possible, and
 * nothing changed.
 */
int reset_complete(const struct app_flash *flash, enum reset_kind asked,
		   const struct reset_tools *tools);

#endif /* LUMNAL_RESET_H */
