/* SPDX-License-Identifier: Apache-2.0 */
/* TC-389 (SW-030; plan 39 N1): each row of the table of states, each limit, and random events. */
#include <zephyr/sys/util.h>
#include <zephyr/ztest.h>

#include "wifi/wifi_plan.h"

#define RANDOM_STEPS 100000U
#define STATES ((size_t)W_CHANGE_SAVE + 1U)

static struct wifi_plan p;
static uint32_t now;

static enum wifi_action give(enum wifi_input in)
{
	return wifi_plan_step(&p, (struct wifi_step){in, WE_NONE}, now);
}
static enum wifi_action radio(enum wifi_event e)
{
	return wifi_plan_step(&p, (struct wifi_step){WI_RADIO, e}, now);
}

static void state_is(enum wifi_state state, enum wifi_reason reason)
{
	zassert_equal(p.state, state, "state %d, not %d", p.state, state);
	zassert_equal(p.reason, reason, "reason %d, not %d", p.reason, reason);
}

/* From a start to the state, each time with a time limit that begins now. */
static void go(enum wifi_state to)
{
	bool setup =
	    (to == W_IDLE) || (to == W_SETUP) || (to == W_TRY) || (to == W_SAVE) || (to == W_DONE);

	(void)wifi_plan_start(&p, setup ? WB_EMPTY : WB_CONFIGURED, now);
	if (to == W_IDLE) {
		now += WIFI_SETUP_MS;
		zassert_equal(give(WI_TICK), WA_STOP);
	} else if (setup && (to != W_SETUP)) {
		zassert_equal(give(WI_FORM), WA_JOIN_NEW);
		if (to != W_TRY) {
			zassert_equal(radio(WE_ADDRESS), WA_SAVE);
		}
		if (to == W_DONE) {
			zassert_equal(give(WI_SAVED), WA_NONE);
		}
	} else if (!setup && (to != W_JOIN)) {
		zassert_equal(radio(WE_ADDRESS), WA_ONLINE);
		if (to == W_LOST) {
			zassert_equal(radio(WE_LOST), WA_OFFLINE);
		} else if (to != W_ONLINE) {
			zassert_equal(give(WI_CHANGE), WA_JOIN_NEW);
			if (to == W_CHANGE_SAVE) {
				zassert_equal(radio(WE_ADDRESS), WA_SAVE);
			}
		} else {
			/* it is there */
		}
	} else {
		/* it is there */
	}
	state_is(to, WR_NONE);
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	now = 0xFFFFFFF0U; /* each time limit goes over the end of the clock */
}

ZTEST(wifi_plan, test_the_start)
{
	zassert_equal(wifi_plan_start(&p, WB_EMPTY, now), WA_SETUP);
	state_is(W_SETUP, WR_NONE);
	zassert_equal(wifi_plan_start(&p, WB_CONFIGURED, now), WA_JOIN);
	state_is(W_JOIN, WR_NONE);
	zassert_equal(wifi_plan_start(&p, WB_FAULT, now), WA_STOP);
	state_is(W_IDLE, WR_NONE);
	zassert_equal(wifi_plan_pattern(&p, now), DP_CONN_LOST);
	/* a fault stays, also with the button */
	for (uint32_t in = WI_TICK; in <= WI_SAME_NET; in++) {
		for (uint32_t e = WE_NONE; e <= WE_LOST; e++) {
			now += 1000000U;
			zassert_equal(wifi_plan_step(&p, (struct wifi_step){in, e}, now), WA_NONE);
			state_is(W_IDLE, WR_NONE);
		}
	}
}

/* All that has an effect at once. Each other input or event must keep the state. */
static const struct {
	enum wifi_state from;
	enum wifi_input in;
	enum wifi_event event;
	enum wifi_state to;
	enum wifi_reason reason;
	enum wifi_action action;
} rows[] = {
    {W_IDLE, WI_BUTTON, WE_NONE, W_SETUP, WR_NONE, WA_SETUP},
    {W_SETUP, WI_FORM, WE_NONE, W_TRY, WR_NONE, WA_JOIN_NEW},
    {W_TRY, WI_RADIO, WE_ADDRESS, W_SAVE, WR_NONE, WA_SAVE},
    {W_TRY, WI_RADIO, WE_REFUSED, W_SETUP, WR_REFUSED, WA_SETUP},
    {W_TRY, WI_RADIO, WE_NOT_FOUND, W_SETUP, WR_NOT_FOUND, WA_SETUP},
    {W_SAVE, WI_SAVED, WE_NONE, W_DONE, WR_NONE, WA_NONE},
    {W_SAVE, WI_NOT_SAVED, WE_NONE, W_SETUP, WR_NOT_SAVED, WA_SETUP},
    {W_DONE, WI_DONE, WE_NONE, W_ONLINE, WR_NONE, WA_ONLINE},
    {W_DONE, WI_RADIO, WE_LOST, W_LOST, WR_NONE, WA_OFFLINE},
    {W_JOIN, WI_RADIO, WE_ADDRESS, W_ONLINE, WR_NONE, WA_ONLINE},
    {W_JOIN, WI_RADIO, WE_REFUSED, W_LOST, WR_REFUSED, WA_OFFLINE},
    {W_JOIN, WI_RADIO, WE_NOT_FOUND, W_LOST, WR_NOT_FOUND, WA_OFFLINE},
    {W_ONLINE, WI_CHANGE, WE_NONE, W_CHANGE, WR_NONE, WA_JOIN_NEW},
    {W_ONLINE, WI_RADIO, WE_LOST, W_LOST, WR_NONE, WA_OFFLINE},
    {W_CHANGE, WI_RADIO, WE_ADDRESS, W_CHANGE_SAVE, WR_NONE, WA_SAVE},
    {W_CHANGE, WI_RADIO, WE_REFUSED, W_JOIN, WR_REFUSED, WA_JOIN},
    {W_CHANGE, WI_RADIO, WE_NOT_FOUND, W_JOIN, WR_NOT_FOUND, WA_JOIN},
    {W_CHANGE_SAVE, WI_SAVED, WE_NONE, W_ONLINE, WR_NONE, WA_ONLINE},
    {W_CHANGE_SAVE, WI_NOT_SAVED, WE_NONE, W_JOIN, WR_NOT_SAVED, WA_JOIN},
};

ZTEST(wifi_plan, test_each_input_in_each_state)
{
	size_t used = 0U;

	for (size_t s = 0U; s < STATES; s++) {
		for (uint32_t in = WI_TICK; in <= WI_SAME_NET; in++) {
			for (uint32_t e = WE_NONE; e <= WE_LOST; e++) {
				enum wifi_state to = s;
				enum wifi_reason reason = WR_NONE;
				enum wifi_action action = WA_NONE;

				go(s);
				for (size_t i = 0U; i < ARRAY_SIZE(rows); i++) {
					/* the event counts only with WI_RADIO */
					if ((rows[i].from == s) && (rows[i].in == in) &&
					    ((in != WI_RADIO) || (rows[i].event == e))) {
						to = rows[i].to;
						reason = rows[i].reason;
						action = rows[i].action;
						used += (e == rows[i].event) ? 1U : 0U;
					}
				}
				zassert_equal(wifi_plan_step(&p, (struct wifi_step){in, e}, now),
					      action, "%zu, input %u, event %u", s, in, e);
				state_is(to, reason);
			}
		}
	}
	zassert_equal(used, ARRAY_SIZE(rows));
}

/* The state stays one ms before the limit, and changes at it. */
static void limit(uint32_t ms, enum wifi_state to, enum wifi_reason reason, enum wifi_action action)
{
	enum wifi_state from = p.state;

	now += ms - 1U;
	zassert_equal(give(WI_TICK), WA_NONE);
	zassert_equal(p.state, from);
	now += 1U;
	zassert_equal(give(WI_TICK), action);
	state_is(to, reason);
}

ZTEST(wifi_plan, test_each_time_limit)
{
	go(W_SETUP);
	limit(600000U, W_IDLE, WR_NONE, WA_STOP);
	go(W_TRY);
	limit(30000U, W_SETUP, WR_TIMEOUT, WA_SETUP);
	limit(600000U, W_IDLE, WR_NONE, WA_STOP); /* the reason goes away */
	go(W_TRY);
	(void)radio(WE_JOINED);
	limit(30000U, W_SETUP, WR_NO_ADDRESS, WA_SETUP);
	go(W_SAVE);
	limit(10000U, W_SETUP, WR_NOT_SAVED, WA_SETUP);
	go(W_DONE);
	limit(300000U, W_ONLINE, WR_NONE, WA_ONLINE);
	go(W_JOIN);
	limit(30000U, W_LOST, WR_TIMEOUT, WA_OFFLINE);
	go(W_JOIN);
	(void)radio(WE_JOINED);
	limit(30000U, W_LOST, WR_NO_ADDRESS, WA_OFFLINE);
	go(W_CHANGE);
	limit(30000U, W_JOIN, WR_TIMEOUT, WA_JOIN);
	go(W_CHANGE);
	(void)radio(WE_JOINED);
	limit(30000U, W_JOIN, WR_NO_ADDRESS, WA_JOIN);
	limit(30000U, W_LOST, WR_TIMEOUT, WA_OFFLINE); /* the join before does not count */
	go(W_CHANGE_SAVE);
	limit(10000U, W_JOIN, WR_NOT_SAVED, WA_JOIN);
	/* no limit */
	go(W_ONLINE);
	now += 0x7FFFFFFFU;
	zassert_equal(give(WI_TICK), WA_NONE);
	state_is(W_ONLINE, WR_NONE);
}

ZTEST(wifi_plan, test_the_setup_time_starts_again)
{
	go(W_SETUP);
	now += 599999U;
	zassert_equal(give(WI_BUTTON), WA_NONE);
	limit(600000U, W_IDLE, WR_NONE, WA_STOP);
	go(W_TRY);
	now += 20000U;
	(void)radio(WE_REFUSED);
	/* the button does not hide why it failed; a new form does */
	(void)give(WI_BUTTON);
	state_is(W_SETUP, WR_REFUSED);
	zassert_equal(give(WI_FORM), WA_JOIN_NEW);
	state_is(W_TRY, WR_NONE);
	/* a press does not change the limit of a join */
	now += 29999U;
	(void)give(WI_BUTTON);
	limit(1U, W_SETUP, WR_TIMEOUT, WA_SETUP);
}

ZTEST(wifi_plan, test_the_waits_after_a_loss)
{
	static const uint32_t waits[] = {1000U,	 2000U,	 5000U,	 10000U,
					 30000U, 60000U, 60000U, 60000U};

	go(W_ONLINE);
	for (uint32_t round = 0U; round < 2U; round++) {
		(void)radio(WE_LOST);
		for (size_t i = 0U; i < ARRAY_SIZE(waits); i++) {
			limit(waits[i], W_JOIN, (i == 0U) ? WR_NONE : WR_NOT_FOUND, WA_JOIN);
			zassert_equal(radio(WE_NOT_FOUND), WA_OFFLINE);
		}
		now += 60000U;
		(void)give(WI_TICK);
		zassert_equal(radio(WE_ADDRESS), WA_ONLINE); /* the waits start again at 1 s */
	}
}

ZTEST(wifi_plan, test_a_link_that_is_lost_during_the_save)
{
	static const enum wifi_state saving[] = {W_SAVE, W_CHANGE_SAVE};

	for (size_t i = 0U; i < ARRAY_SIZE(saving); i++) {
		for (uint32_t same = 0U; same < 2U; same++) {
			go(saving[i]);
			if (same != 0U) {
				zassert_equal(give(WI_SAME_NET), WA_NONE);
			}
			zassert_equal(radio(WE_LOST), WA_NONE);
			zassert_equal(give(WI_SAVED), WA_OFFLINE);
			state_is(W_LOST, WR_NONE);
			limit(1000U, W_JOIN, WR_NONE, WA_JOIN);
			zassert_equal(radio(WE_ADDRESS), WA_ONLINE);
		}
		/* the next join starts without that loss */
		go(saving[i]);
		(void)radio(WE_LOST);
		(void)give(WI_NOT_SAVED);
		if (saving[i] == W_CHANGE_SAVE) {
			(void)radio(WE_ADDRESS);
			(void)give(WI_CHANGE);
		} else {
			(void)give(WI_FORM);
		}
		(void)radio(WE_ADDRESS);
		(void)give(WI_SAVED);
		zassert_not_equal(p.state, W_LOST);
	}
}

/* 192.168.4.x at home: the setup network must go away. */
ZTEST(wifi_plan, test_a_network_with_the_same_addresses)
{
	go(W_SAVE);
	(void)give(WI_SAME_NET);
	zassert_equal(give(WI_SAVED), WA_ONLINE);
	state_is(W_ONLINE, WR_NONE);
	/* only for this network */
	go(W_SAVE);
	(void)give(WI_SAME_NET);
	(void)give(WI_NOT_SAVED);
	(void)give(WI_FORM);
	(void)radio(WE_ADDRESS);
	zassert_equal(give(WI_SAVED), WA_NONE);
	state_is(W_DONE, WR_NONE);
}

static void shows(enum device_pattern want)
{
	zassert_equal(wifi_plan_pattern(&p, now), want, "%d, not %d, in state %d",
		      wifi_plan_pattern(&p, now), want, p.state);
}

ZTEST(wifi_plan, test_the_ring)
{
	static const enum device_pattern simple[STATES] = {
	    DP_NOT_SET_UP, DP_SETUP, DP_CONNECTING, DP_CONNECTING, DP_READY,
	    DP_CONNECTING, DP_NONE,  DP_NONE,	    DP_CONNECTING, DP_CONNECTING};

	for (size_t s = 0U; s < STATES; s++) {
		go(s);
		shows(simple[s]);
	}
	go(W_TRY);
	(void)radio(WE_REFUSED);
	shows(DP_SETUP_FAILED);
	/* a loss: the flow for 30 s, also during the joins */
	go(W_LOST);
	now += 1000U;
	(void)give(WI_TICK);
	state_is(W_JOIN, WR_NONE);
	shows(DP_NONE);
	now += 28999U;
	shows(DP_NONE);
	now += 1U;
	shows(DP_CONN_LOST);
	(void)radio(WE_NOT_FOUND);
	shows(DP_CONN_LOST);
	/* and for ever: 60 days, longer than the clock */
	for (uint32_t i = 0U; i < (60U * 24U * 60U); i++) {
		now += 60000U;
		(void)give(WI_TICK);
		shows(DP_CONN_LOST);
	}
	while (p.state != W_JOIN) {
		now += 60000U;
		(void)give(WI_TICK);
	}
	(void)radio(WE_ADDRESS);
	shows(DP_NONE);
	/* a new loss has its own 30 s */
	(void)radio(WE_LOST);
	shows(DP_NONE);
	/* the old network after a change that failed is a new join */
	go(W_CHANGE);
	(void)radio(WE_REFUSED);
	shows(DP_CONNECTING);
}

/* ADR-0039: a false router must not bring a configured device back to its setup. */
ZTEST(wifi_plan, test_random_events_do_not_open_the_setup)
{
	static const enum wifi_start starts[] = {WB_CONFIGURED, WB_FAULT};
	uint32_t seed = 390U;
	uint32_t seen = 0U;

	for (size_t s = 0U; s < ARRAY_SIZE(starts); s++) {
		(void)wifi_plan_start(&p, starts[s], now);
		for (uint32_t i = 0U; i < RANDOM_STEPS; i++) {
			enum wifi_action a;

			seed = (seed * 1664525U) + 1013904223U;
			now += (seed >> 8) % 20000U;
			a = wifi_plan_step(
			    &p,
			    (struct wifi_step){(seed >> 24) % ((uint32_t)WI_SAME_NET + 1U),
					       (seed >> 16) % ((uint32_t)WE_LOST + 1U)},
			    now);
			zassert_not_equal(a, WA_SETUP);
			zassert_true((p.state == W_IDLE) || (p.state >= W_JOIN));
			zassert_equal(p.state == W_IDLE, starts[s] == WB_FAULT);
			seen |= BIT(p.state);
		}
	}
	zassert_equal(seen, BIT(W_IDLE) | BIT(W_JOIN) | BIT(W_ONLINE) | BIT(W_LOST) |
				BIT(W_CHANGE) | BIT(W_CHANGE_SAVE));
}

ZTEST_SUITE(wifi_plan, NULL, NULL, before, NULL, NULL);
