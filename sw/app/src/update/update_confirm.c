/* SPDX-License-Identifier: Apache-2.0 */
/* See update_confirm.h. */
#include "update/update_confirm.h"

void update_confirm_init(struct update_confirm *c, bool trial, uint32_t now_ms)
{
	*c = (struct update_confirm){.trial = trial, .start_ms = now_ms};
}

enum confirm_do update_confirm_step(struct update_confirm *c, const struct confirm_seen *seen,
				    uint32_t now_ms)
{
	if (!c->trial) {
		return CONFIRM_NOTHING;
	}
	if ((now_ms - c->start_ms) >= CONFIRM_LIMIT_MS) {
		return CONFIRM_RESTART;
	}
	if (!seen->healthy || !c->healthy) {
		c->healthy = seen->healthy;
		c->healthy_ms = now_ms;
		return CONFIRM_WAIT;
	}
	if (((now_ms - c->healthy_ms) < CONFIRM_HEALTHY_MS) ||
	    (seen->network && !seen->port_open) ||
	    (c->failed && ((now_ms - c->failed_ms) < CONFIRM_AGAIN_MS))) {
		return CONFIRM_WAIT;
	}
	return CONFIRM_NOW;
}

void update_confirm_done(struct update_confirm *c, bool ok, uint32_t now_ms)
{
	c->trial = !ok;
	c->failed = !ok;
	c->failed_ms = now_ms;
}
