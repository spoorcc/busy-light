/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Poll application (SYS-006 interval, SYS-010 failed polls). The caller gives the time and calls status_app_pass from
 * its loop. Pure C: it asks the fetch port for a domain answer and keeps the last one. The source's configuration and
 * the decoding of its bytes are in the adapter (adapters/status_source.h). The clock check of SYS-031 is not here
 * (SYS-031 is Draft).
 */
#ifndef LUMNAL_APP_STATUS_APP_H
#define LUMNAL_APP_STATUS_APP_H

#include <stdbool.h>
#include <stdint.h>

#include "core/status_poll.h"
#include "core/status_state.h"
#include "ports/status_fetch.h"

struct status_app {
	struct status_fetch_port fetch;
	struct status_poll poll;
	bool has_state;
	enum status_state state;
	bool has_level;
	uint16_t level_permille;
};

/* 0, or -EINVAL: a missing port, or an interval outside 5 to 300 s. */
int status_app_init(struct status_app *a, const struct status_fetch_port *port, uint32_t interval_s);

/* Polls when due. A poll that fails counts as a failed poll (SYS-010); the last good answer stays shown. */
void status_app_pass(struct status_app *a, uint32_t now_s);

bool status_app_in_error(const struct status_app *a);
bool status_app_state(const struct status_app *a, enum status_state *out);
bool status_app_level(const struct status_app *a, uint16_t *out);

#endif /* LUMNAL_APP_STATUS_APP_H */
