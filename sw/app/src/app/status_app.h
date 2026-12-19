/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Poll application (SYS-006 interval, SYS-007 Jenkins preset, SYS-010 failed polls). The caller gives the time and
 * calls status_app_pass from its loop. Pure C; the source's table and level are owned by the caller and must
 * outlive the application. The clock check of SYS-031 is not here (SYS-031 is Draft).
 */
#ifndef LUMNAL_APP_STATUS_APP_H
#define LUMNAL_APP_STATUS_APP_H

#include <stdbool.h>
#include <stdint.h>

#include "core/status_json.h"
#include "core/status_mapper.h"
#include "core/status_poll.h"
#include "core/status_state.h"
#include "ports/status_fetch.h"

enum status_source_kind {
	SOURCE_JENKINS = 0,
	SOURCE_TABLE,
	SOURCE_LEVEL,
};

struct status_source {
	enum status_source_kind kind;
	const struct status_table *table; /* SOURCE_TABLE */
	const struct status_level *level; /* SOURCE_LEVEL */
};

struct status_app {
	struct status_source src;
	struct status_fetch_port fetch;
	struct status_poll poll;
	char buf[STATUS_JSON_MAX_INPUT];
	bool has_state;
	enum status_state state;
	bool has_level;
	uint16_t level_permille;
};

/* 0, or -EINVAL: a missing argument, a source without its table or level, a bad table or level, or an interval
 * outside 5 to 300 s. */
int status_app_init(struct status_app *a, const struct status_source *src, const struct status_fetch_port *port,
		    uint32_t interval_s);

/* Polls when due. A poll that fails (port error or unmappable answer) counts as a failed poll (SYS-010). */
void status_app_pass(struct status_app *a, uint32_t now_s);

bool status_app_in_error(const struct status_app *a);
bool status_app_state(const struct status_app *a, enum status_state *out);
bool status_app_level(const struct status_app *a, uint16_t *out);

#endif /* LUMNAL_APP_STATUS_APP_H */
