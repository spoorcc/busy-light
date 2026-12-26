/* SPDX-License-Identifier: Apache-2.0 */
#ifndef LUMNAL_APP_FLASH_H
#define LUMNAL_APP_FLASH_H

#include "cfg/cfg_store.h"

/* The areas of the flash (ADR-0042, ADR-0046). NULL: the area cannot be opened. */
struct app_flash {
	const struct cfg_flash *settings;
	const struct cfg_flash *identity;
	const struct cfg_flash *connection;
};

#endif /* LUMNAL_APP_FLASH_H */
