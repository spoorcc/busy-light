/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Adapter of a status source (outside the hexagon): it holds the source's configuration, asks a raw byte port for the
 * answer, decodes it (JSON pointer, table or level, ADR-0005) and implements the core's fetch port. A failure to fetch
 * or decode is a failed poll.
 */
#ifndef LUMNAL_ADAPTERS_STATUS_SOURCE_H
#define LUMNAL_ADAPTERS_STATUS_SOURCE_H

#include <stddef.h>

#include "adapters/status_json.h"
#include "adapters/status_mapper.h"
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

/* Raw bytes of the answer (the HTTPS client in plan 31 step 3, a fake in the tests). Same shape as the old port. */
struct status_raw_port {
	int (*fetch)(void *user, char *buf, size_t cap, size_t *len);
	void *user;
};

struct status_source_adapter {
	struct status_source src;
	struct status_raw_port raw;
	struct status_fetch_port port; /* what the application uses: points at this adapter */
	char buf[STATUS_JSON_MAX_INPUT];
};

/* 0, or -EINVAL: a missing argument, a source without its table or level, or a bad table or level. */
int status_source_init(struct status_source_adapter *s, const struct status_source *src,
		       const struct status_raw_port *raw);

#endif /* LUMNAL_ADAPTERS_STATUS_SOURCE_H */
