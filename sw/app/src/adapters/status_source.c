/* SPDX-License-Identifier: Apache-2.0 */
#include "adapters/status_source.h"

#include <errno.h>
#include <stddef.h>

#include "core/status_state.h"

static int fetch_answer(void *user, struct status_answer *out)
{
	struct status_source_adapter *s = user;
	enum status_state st;
	uint16_t lvl;
	size_t len = 0U;
	int rc;

	rc = s->raw.fetch(s->raw.user, s->buf, sizeof(s->buf), &len);
	if ((rc == 0) && (len > sizeof(s->buf))) {
		rc = -EMSGSIZE;
	}
	if (rc != 0) {
		return rc;
	}
	switch (s->src.kind) {
	case SOURCE_JENKINS:
		rc = status_map_jenkins(s->buf, len, &st);
		if (rc == 0) {
			out->is_level = false;
			out->state = st;
		}
		return rc;
	case SOURCE_TABLE:
		rc = status_map_table(s->src.table, s->buf, len, &st);
		if (rc == 0) {
			out->is_level = false;
			out->state = st;
		}
		return rc;
	case SOURCE_LEVEL:
		rc = status_map_level(s->src.level, s->buf, len, &lvl);
		if (rc == 0) {
			out->is_level = true;
			out->level_permille = lvl;
		}
		return rc;
	default:
		return -EINVAL;
	}
}

int status_source_init(struct status_source_adapter *s, const struct status_source *src,
		       const struct status_raw_port *raw)
{
	if ((s == NULL) || (src == NULL) || (raw == NULL) || (raw->fetch == NULL)) {
		return -EINVAL;
	}
	switch (src->kind) {
	case SOURCE_JENKINS:
		break;
	case SOURCE_TABLE:
		if ((src->table == NULL) || (status_table_check(src->table) != 0)) {
			return -EINVAL;
		}
		break;
	case SOURCE_LEVEL:
		if ((src->level == NULL) || (status_level_check(src->level) != 0)) {
			return -EINVAL;
		}
		break;
	default:
		return -EINVAL;
	}
	s->src = *src;
	s->raw = *raw;
	s->port.fetch = fetch_answer;
	s->port.user = s;
	return 0;
}
