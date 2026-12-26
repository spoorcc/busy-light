/* SPDX-License-Identifier: Apache-2.0 */
/* See poll_plan.h. */
#include "poll_plan.h"

void poll_plan_connection(struct poll_plan *p)
{
	p->refused = 0U;
	p->wait_ms = POLL_GAP_MS;
}

void poll_plan_flow(struct poll_plan *p)
{
	if (p->refused == 0U) {
		p->wait_ms = POLL_GAP_MS;
	}
}

/* NOLINTNEXTLINE(bugprone-easily-swappable-parameters): see poll_plan.h */
void poll_plan_done(struct poll_plan *p, uint32_t start_ms, uint32_t interval_ms,
		    enum poll_reason reason, bool login)
{
	p->start_ms = start_ms;
	p->polled = true;
	if (reason == POLL_OK) {
		p->refused = 0U;
		p->wait_ms = interval_ms;
	} else if (reason == POLL_ABANDONED) {
		p->wait_ms = POLL_GAP_MS;
	} else if ((reason == POLL_LOGIN) || (reason == POLL_PERMISSION)) {
		if (p->refused < POLL_LOGINS_MAX) {
			p->refused++;
		}
		p->wait_ms = POLL_WAIT_LOGIN_MS;
	} else {
		p->wait_ms =
		    (interval_ms < POLL_WAIT_FAILED_MS) ? interval_ms : POLL_WAIT_FAILED_MS;
		if (login && (p->refused > 0U) && (p->wait_ms < POLL_WAIT_LOGIN_MS)) {
			/* The server can have refused this login too, and counted it. */
			p->wait_ms = POLL_WAIT_LOGIN_MS;
		}
	}
}

uint32_t poll_plan_wait(const struct poll_plan *p, uint32_t now_ms)
{
	uint32_t gone = now_ms - p->start_ms;

	if (p->refused >= POLL_LOGINS_MAX) {
		return POLL_STOPPED;
	}
	return (!p->polled || (gone >= p->wait_ms)) ? 0U : (p->wait_ms - gone);
}
