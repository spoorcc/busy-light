/* SPDX-License-Identifier: Apache-2.0 */
/* See wifi_plan.h. One function for each row, or for rows with the same rule. */
#include "wifi_plan.h"

static bool over(const struct wifi_plan *p, uint32_t limit_ms)
{
	return (p->now_ms - p->since_ms) >= limit_ms;
}

static void enter(struct wifi_plan *p, enum wifi_state state)
{
	p->state = state;
	p->since_ms = p->now_ms;
}

static enum wifi_action begin_join(struct wifi_plan *p, enum wifi_state state)
{
	enter(p, state);
	p->joined = false;
	p->link_lost = false;
	p->same_net = false;
	return (state == W_JOIN) ? WA_JOIN : WA_JOIN_NEW;
}

/* The first wait after a loss is short; a join that fails after it does not start again there. */
static enum wifi_action enter_lost(struct wifi_plan *p)
{
	if (!p->was_lost) {
		p->was_lost = true;
		p->lost_ms = p->now_ms;
		p->tries = 0U;
	}
	enter(p, W_LOST);
	return WA_OFFLINE;
}

static enum wifi_action enter_online(struct wifi_plan *p)
{
	p->was_lost = false;
	enter(p, W_ONLINE);
	return WA_ONLINE;
}

static enum wifi_action back_to_setup(struct wifi_plan *p, enum wifi_reason reason)
{
	p->reason = reason;
	enter(p, W_SETUP);
	return WA_SETUP;
}

/* The old network, after a change that failed. */
static enum wifi_action back_to_old(struct wifi_plan *p, enum wifi_reason reason)
{
	p->reason = reason;
	p->was_lost = false;
	return begin_join(p, W_JOIN);
}

/* Why the join is over, or WR_NONE: it goes on. */
static enum wifi_reason join_end(const struct wifi_plan *p, enum wifi_event e)
{
	if (e == WE_REFUSED) {
		return WR_REFUSED;
	}
	if (e == WE_NOT_FOUND) {
		return WR_NOT_FOUND;
	}
	if (over(p, WIFI_JOIN_MS)) {
		return p->joined ? WR_NO_ADDRESS : WR_TIMEOUT;
	}
	return WR_NONE;
}

static enum wifi_action step_setup(struct wifi_plan *p, enum wifi_input in)
{
	if (in == WI_FORM) {
		p->reason = WR_NONE;
		return begin_join(p, W_TRY);
	}
	if (in == WI_BUTTON) {
		p->since_ms = p->now_ms;
	} else if (over(p, WIFI_SETUP_MS)) {
		p->reason = WR_NONE;
		enter(p, W_IDLE);
		return WA_STOP;
	} else {
		/* it goes on */
	}
	return WA_NONE;
}

/* W_TRY, W_JOIN and W_CHANGE */
static enum wifi_action step_join(struct wifi_plan *p, enum wifi_event e)
{
	enum wifi_reason reason;

	if (e == WE_ADDRESS) {
		if (p->state == W_JOIN) {
			return enter_online(p);
		}
		enter(p, (p->state == W_TRY) ? W_SAVE : W_CHANGE_SAVE);
		return WA_SAVE;
	}
	reason = join_end(p, e);
	if (reason == WR_NONE) {
		return WA_NONE;
	}
	if (p->state == W_TRY) {
		return back_to_setup(p, reason);
	}
	if (p->state == W_CHANGE) {
		return back_to_old(p, reason);
	}
	p->reason = reason;
	return enter_lost(p);
}

/* W_SAVE and W_CHANGE_SAVE. The link can be lost while the flash is busy. */
static enum wifi_action step_save(struct wifi_plan *p, enum wifi_input in)
{
	bool setup = p->state == W_SAVE;

	if (in == WI_SAVED) {
		p->was_lost = false;
		if (p->link_lost) {
			return enter_lost(p);
		}
		if (setup && !p->same_net) {
			enter(p, W_DONE);
			return WA_NONE;
		}
		return enter_online(p);
	}
	if (in == WI_SAME_NET) {
		p->same_net = true;
	}
	if ((in == WI_NOT_SAVED) || over(p, WIFI_SAVE_MS)) {
		return setup ? back_to_setup(p, WR_NOT_SAVED) : back_to_old(p, WR_NOT_SAVED);
	}
	return WA_NONE;
}

static enum wifi_action step_done(struct wifi_plan *p, enum wifi_input in, enum wifi_event e)
{
	if (e == WE_LOST) {
		return enter_lost(p);
	}
	return ((in == WI_DONE) || over(p, WIFI_DONE_MS)) ? enter_online(p) : WA_NONE;
}

static enum wifi_action step_online(struct wifi_plan *p, enum wifi_input in, enum wifi_event e)
{
	if (e == WE_LOST) {
		p->reason = WR_NONE;
		return enter_lost(p);
	}
	if (in == WI_CHANGE) {
		p->reason = WR_NONE;
		return begin_join(p, W_CHANGE);
	}
	return WA_NONE;
}

static enum wifi_action step_lost(struct wifi_plan *p)
{
	static const uint32_t waits_ms[] = {1000U, 2000U, 5000U, 10000U, 30000U, 60000U};
	const uint8_t last = (uint8_t)((sizeof(waits_ms) / sizeof(waits_ms[0])) - 1U);

	if (!over(p, waits_ms[p->tries])) {
		return WA_NONE;
	}
	if (p->tries < last) {
		p->tries++;
	}
	return begin_join(p, W_JOIN);
}

enum wifi_action wifi_plan_start(struct wifi_plan *p, enum wifi_start from, uint32_t now_ms)
{
	*p = (struct wifi_plan){.now_ms = now_ms, .fault = from == WB_FAULT};
	if (from == WB_CONFIGURED) {
		return begin_join(p, W_JOIN);
	}
	enter(p, (from == WB_EMPTY) ? W_SETUP : W_IDLE);
	return (from == WB_EMPTY) ? WA_SETUP : WA_STOP;
}

enum wifi_action wifi_plan_step(struct wifi_plan *p, struct wifi_step step, uint32_t now_ms)
{
	enum wifi_event event = (step.in == WI_RADIO) ? step.event : WE_NONE;

	p->now_ms = now_ms;
	if (event == WE_JOINED) {
		p->joined = true;
	}
	if (event == WE_LOST) {
		p->link_lost = true;
	}
	if (p->was_lost && ((now_ms - p->lost_ms) > WIFI_LOST_MS)) {
		p->lost_ms = now_ms - WIFI_LOST_MS; /* so that the time never wraps */
	}
	switch (p->state) {
	case W_SETUP:
		return step_setup(p, step.in);
	case W_TRY:
	case W_JOIN:
	case W_CHANGE:
		return step_join(p, event);
	case W_SAVE:
	case W_CHANGE_SAVE:
		return step_save(p, step.in);
	case W_DONE:
		return step_done(p, step.in, event);
	case W_ONLINE:
		return step_online(p, step.in, event);
	case W_LOST:
		return step_lost(p);
	default: /* W_IDLE */
		return ((step.in == WI_BUTTON) && !p->fault) ? back_to_setup(p, WR_NONE) : WA_NONE;
	}
}

/* The flow shows for itself that its values are old. After 30 s the ring says why. */
static enum device_pattern after_loss(const struct wifi_plan *p, uint32_t now_ms)
{
	return ((now_ms - p->lost_ms) >= WIFI_LOST_MS) ? DP_CONN_LOST : DP_NONE;
}

enum device_pattern wifi_plan_pattern(const struct wifi_plan *p, uint32_t now_ms)
{
	switch (p->state) {
	case W_IDLE:
		return p->fault ? DP_CONN_LOST : DP_NOT_SET_UP;
	case W_SETUP:
		return (p->reason == WR_NONE) ? DP_SETUP : DP_SETUP_FAILED;
	case W_DONE:
		return DP_READY;
	case W_ONLINE:
		return DP_NONE;
	case W_LOST:
		return after_loss(p, now_ms);
	case W_JOIN:
		return p->was_lost ? after_loss(p, now_ms) : DP_CONNECTING;
	default: /* W_TRY, W_SAVE, W_CHANGE, W_CHANGE_SAVE */
		return DP_CONNECTING;
	}
}
