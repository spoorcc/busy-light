/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Mappers from a status source's text to a build state or a level (ADR-0005 items 4 to 6; SYS-007, SYS-032).
 * Pure C, no OS calls. Unmapped values are refused with -ENOENT; the unknown state (SYS-008) is not here yet.
 */
#ifndef LUMNAL_CORE_STATUS_MAPPER_H
#define LUMNAL_CORE_STATUS_MAPPER_H

#include <stddef.h>
#include <stdint.h>

#include "adapters/status_json.h"
#include "core/status_state.h"

#define STATUS_TABLE_MAX_ROWS 16U

struct status_row {
	struct status_value match; /* compared exactly: type and value */
	enum status_state state;
};

struct status_table {
	char pointer[STATUS_JSON_MAX_PATH + 1U];
	size_t nrows;
	struct status_row rows[STATUS_TABLE_MAX_ROWS];
};

struct status_level {
	char pointer[STATUS_JSON_MAX_PATH + 1U];
	int64_t min_micro; /* the value at 0 % */
	int64_t max_micro; /* the value at 100 %; below min inverts the level */
};

/* 0, or -EMSGSIZE (more than 16 rows), -EINVAL (pointer, or a row text longer than 64) */
int status_table_check(const struct status_table *t);

/* 0, or -EINVAL (pointer; min equal to max) */
int status_level_check(const struct status_level *l);

/* Maps the first row that matches the value at the table's pointer. -ENOENT: no row matches. */
int status_map_table(const struct status_table *t, const char *text, size_t len, enum status_state *out);

/*
 * Level in tenths of a percent (0 to 1000), clamped. -EINVAL: the value is not a number (text, bool, null).
 * -ENOENT: the pointer does not exist.
 */
int status_map_level(const struct status_level *l, const char *text, size_t len, uint16_t *permille);

/*
 * Jenkins job JSON API with fields building and result (SYS-007, ADR-0005 item 6). building true gives
 * running and the result is not read. building false maps the result: SUCCESS, UNSTABLE, FAILURE (failed),
 * ABORTED. Any other result, or a null one, is -ENOENT. A missing or non-boolean building is -EINVAL.
 */
int status_map_jenkins(const char *text, size_t len, enum status_state *out);

#endif /* LUMNAL_CORE_STATUS_MAPPER_H */
