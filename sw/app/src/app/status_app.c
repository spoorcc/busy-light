/* SPDX-License-Identifier: Apache-2.0 */
#include "app/status_app.h"

#include <errno.h>
#include <stddef.h>

int status_app_init(struct status_app *a, const struct status_fetch_port *port, uint32_t interval_s)
{
	int rc;

	if ((a == NULL) || (port == NULL) || (port->fetch == NULL)) {
		return -EINVAL;
	}
	rc = status_poll_init(&a->poll, interval_s);
	if (rc != 0) {
		return rc;
	}
	a->fetch = *port;
	a->has_state = false;
	a->has_level = false;
	return 0;
}

void status_app_pass(struct status_app *a, uint32_t now_s)
{
	struct status_answer ans;
	int rc;

	if (!status_poll_due(&a->poll, now_s)) {
		return;
	}
	status_poll_started(&a->poll, now_s);
	rc = a->fetch.fetch(a->fetch.user, &ans);
	if (rc == 0) {
		if (ans.is_level) {
			a->has_level = true;
			a->level_permille = ans.level_permille;
			a->has_state = false;
		} else {
			a->has_state = true;
			a->state = ans.state;
			a->has_level = false;
		}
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
