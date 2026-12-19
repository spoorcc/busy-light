/* SPDX-License-Identifier: Apache-2.0 */
/* Poll application, see status_app.h. Pure C. */
#include "app/status_app.h"

#include <errno.h>
#include <stddef.h>

int status_app_init(struct status_app *a, const struct status_source *src, const struct status_fetch_port *port,
		    uint32_t interval_s)
{
	int rc;

	if ((a == NULL) || (src == NULL) || (port == NULL) || (port->fetch == NULL)) {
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
	rc = status_poll_init(&a->poll, interval_s);
	if (rc != 0) {
		return rc;
	}
	a->src = *src;
	a->fetch = *port;
	a->has_state = false;
	a->has_level = false;
	return 0;
}

static int map_answer(struct status_app *a, size_t len)
{
	enum status_state st;
	uint16_t lvl;
	int rc;

	switch (a->src.kind) {
	case SOURCE_JENKINS:
		rc = status_map_jenkins(a->buf, len, &st);
		if (rc == 0) {
			a->has_state = true;
			a->state = st;
			a->has_level = false;
		}
		return rc;
	case SOURCE_TABLE:
		rc = status_map_table(a->src.table, a->buf, len, &st);
		if (rc == 0) {
			a->has_state = true;
			a->state = st;
			a->has_level = false;
		}
		return rc;
	case SOURCE_LEVEL:
		rc = status_map_level(a->src.level, a->buf, len, &lvl);
		if (rc == 0) {
			a->has_level = true;
			a->level_permille = lvl;
			a->has_state = false;
		}
		return rc;
	default:
		return -EINVAL;
	}
}

void status_app_pass(struct status_app *a, uint32_t now_s)
{
	size_t len = 0U;
	int rc;

	if (!status_poll_due(&a->poll, now_s)) {
		return;
	}
	status_poll_started(&a->poll, now_s);
	rc = a->fetch.fetch(a->fetch.user, a->buf, sizeof(a->buf), &len);
	if ((rc == 0) && (len > sizeof(a->buf))) {
		rc = -EMSGSIZE;
	}
	if (rc == 0) {
		rc = map_answer(a, len);
	}
	status_poll_finished(&a->poll, rc == 0);
}

bool status_app_in_error(const struct status_app *a)
{
	return status_poll_in_error(&a->poll);
}

bool status_app_state(const struct status_app *a, enum status_state *out)
{
	if (!a->has_state) {
		return false;
	}
	*out = a->state;
	return true;
}

bool status_app_level(const struct status_app *a, uint16_t *out)
{
	if (!a->has_level) {
		return false;
	}
	*out = a->level_permille;
	return true;
}
