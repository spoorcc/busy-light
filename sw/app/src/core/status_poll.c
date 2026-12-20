/* SPDX-License-Identifier: Apache-2.0 */
/* Poll interval and due check, see status_poll.h (SYS-006). Pure C. */
#include "core/status_poll.h"

#include <errno.h>
#include <stddef.h>

int status_poll_init(struct status_poll *p, uint32_t interval_s)
{
	if (p == NULL) {
		return -EINVAL;
	}
	if ((interval_s < STATUS_POLL_MIN_S) || (interval_s > STATUS_POLL_MAX_S)) {
		return -EINVAL;
	}
	p->interval_s = interval_s;
	p->last_s = 0U;
	p->started = false;
	p->failures = 0U;
	return 0;
}

bool status_poll_due(const struct status_poll *p, uint32_t now_s)
{
	if (!p->started) {
		return true;
	}
	return (uint32_t)(now_s - p->last_s) >= p->interval_s;
}

void status_poll_started(struct status_poll *p, uint32_t now_s)
{
	p->last_s = now_s;
	p->started = true;
}

void status_poll_finished(struct status_poll *p, bool ok)
{
	if (ok) {
		p->failures = 0U;
	} else if (p->failures < STATUS_POLL_FAIL_LIMIT) {
		p->failures++;
	} else {
		/* already at the limit: stays there */
	}
}

bool status_poll_in_error(const struct status_poll *p)
{
	return p->failures >= STATUS_POLL_FAIL_LIMIT;
}
