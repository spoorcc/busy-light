/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Power cap logic, see power_cap.h. Requirements SW-005, SW-006, SW-007, SW-008, SW-009, SW-010
 * and the budget interface of SW-011 (plan 13). A port of gate.c with these changes: the time is
 * explicit (a read counts only when read_period_ms have passed), the interrupt only latches (the
 * cap in force follows the latch), a fall of GATE_OK_RB above DEFAULT is an SW-007 event, and the
 * retained store carries a validity check.
 */
#include "power_cap.h"

#include <errno.h>
#include <stddef.h>

#define MS_PER_S 1000U

/*
 * Words that the interrupt writes (shed_seq, supply_flag) are read and written through volatile
 * pointers, so that the loop sees the interrupt's write and the compiler keeps each access.
 */
static uint32_t word_load(const uint32_t *p)
{
	return *(const volatile uint32_t *)p;
}

static void word_store(uint32_t *p, uint32_t v)
{
	*(volatile uint32_t *)p = v;
}

static uint32_t sat_add(uint32_t a, uint32_t b)
{
	return (a > (UINT32_MAX - b)) ? UINT32_MAX : (a + b);
}

void power_cap_store_clear(struct power_cap_store *s)
{
	*s = (struct power_cap_store){0};
	s->magic = POWER_CAP_STORE_MAGIC;
	s->magic_inv = (uint32_t)~POWER_CAP_STORE_MAGIC;
}

bool power_cap_store_valid(const struct power_cap_store *s)
{
	return (s != NULL) && (s->magic == POWER_CAP_STORE_MAGIC) &&
	       (s->magic_inv == (uint32_t)~POWER_CAP_STORE_MAGIC);
}

static void save(struct power_cap_ctx *c)
{
	c->ops.store_save(c->ops.user, &c->store);
}

static void restart_count(struct power_cap_ctx *c)
{
	c->equal_reads = 0U;
}

/* True when an edge arrived that no step has handled (the counters differ from their copies). */
static bool edge_pending(const struct power_cap_ctx *c)
{
	return (c->fall_seq != c->fall_seen) || (c->cc_seq != c->cc_seen);
}

/* State that a reset clears. The retained store and inputs_valid are not part of it. */
static void reset_transient(struct power_cap_ctx *c)
{
	c->level = POWER_LEVEL_DEFAULT;
	c->above_default = false;
	c->fall_seq = 0U;
	c->cc_seq = 0U;
	c->fall_seen = 0U;
	c->cc_seen = 0U;
	c->last_advert = false;
	c->equal_reads = 0U;
	c->last_counted_ms = 0U;
	c->have_time = false;
	c->last_ms = 0U;
	c->sub_ms = 0U;
	c->radio_full = false;
	c->radio_stuck = false;
	c->source_good = false;
	c->weak_since_ms = 0U;
}

int power_cap_init(struct power_cap_ctx *c, const struct power_cap_config *cfg,
		   const struct power_cap_ops *ops)
{
	if ((c == NULL) || (cfg == NULL) || (ops == NULL)) {
		return -EINVAL;
	}
	if ((ops->store_save == NULL) || (ops->cap_changed == NULL) || (ops->wdt_feed == NULL)) {
		return -EINVAL;
	}
	if ((cfg->stable_reads == 0U) || (cfg->read_period_ms == 0U)) {
		return -EINVAL;
	}
	if (cfg->radio_limit && (cfg->weak_ms == 0U)) {
		return -EINVAL;
	}
	/* SW-006: the chain latch + loop bound must fit the reaction bound (uint64: no wrap). */
	if (((uint64_t)cfg->latch_ms + (uint64_t)cfg->frame_ms) > (uint64_t)cfg->reaction_ms) {
		return -EINVAL;
	}
	c->cfg = *cfg;
	c->ops = *ops;
	power_cap_store_clear(&c->store);
	reset_transient(c);
	c->inputs_valid = false;
	c->held = false;
	return 0;
}

/*
 * Adds n events (SW-007). The window starts at the first event of a window; the lock is set when
 * the count reaches event_max after the addition. A restarted back-off follows every event.
 */
static void add_events(struct power_cap_ctx *c, uint32_t n)
{
	if (n == 0U) {
		return;
	}
	if (c->store.window_elapsed_s > c->cfg.event_window_s) {
		c->store.event_count = 0U;
	}
	if (c->store.event_count == 0U) {
		c->store.window_elapsed_s = 0U;
	}
	c->store.event_count = sat_add(c->store.event_count, n);
	c->store.backoff_remaining_s = c->cfg.backoff_s;
	if (c->store.event_count >= c->cfg.event_max) {
		c->store.locked = 1U;
	}
}

/*
 * A difference of shed_seq and shed_counted above event_max cannot add information (one step
 * more than the lock needs); it also bounds a corrupted store to a lock, the safe result.
 */
static uint32_t pending_shed_events(const struct power_cap_ctx *c, uint32_t shed_seq)
{
	uint32_t pending = shed_seq - c->store.shed_counted; /* unsigned wrap is defined */

	return (pending > c->cfg.event_max) ? c->cfg.event_max : pending;
}

void power_cap_boot(struct power_cap_ctx *c, enum power_reset_cause cause,
		    bool supply_ok_first_read, const struct power_cap_store *retained)
{
	uint32_t events = 0U;

	reset_transient(c);
	if (cause == POWER_RESET_POWER_ON) {
		/* A power-up clears the back-off, the lock and the counters (SW-007). */
		power_cap_store_clear(&c->store);
		save(c);
		return;
	}
	if (power_cap_store_valid(retained)) {
		bool flag;
		bool reset_counts;

		c->store = *retained;
		events = pending_shed_events(c, c->store.shed_seq);
		c->store.shed_counted = c->store.shed_seq;
		flag = (c->store.supply_flag != 0U);
		reset_counts = ((cause == POWER_RESET_BROWNOUT) || (cause == POWER_RESET_WATCHDOG)) &&
			       supply_ok_first_read && !flag;
		if (reset_counts) {
			events = sat_add(events, 1U);
		}
	} else {
		/* The store cannot be trusted: one event, never a lock by itself (an image swap
		 * that changes the layout looks the same). */
		power_cap_store_clear(&c->store);
		if (supply_ok_first_read) {
			events = 1U;
		}
	}
	/* The flag is cleared only after it has been used. */
	c->store.supply_flag = 0U;
	add_events(c, events);
	save(c);
}

void power_cap_on_edge(struct power_cap_ctx *c, enum power_edge e)
{
	if (e == POWER_EDGE_SUPPLY_OK_FALL) {
		c->fall_seq = c->fall_seq + 1U;
		word_store(&c->store.supply_flag, 1U);
		if (c->above_default) {
			word_store(&c->store.shed_seq, word_load(&c->store.shed_seq) + 1U);
		}
		c->ops.store_save(c->ops.user, &c->store);
	} else if (e == POWER_EDGE_CC_LEAVES_HIGH) {
		/* A source change is not a supply fall: no flag, no shed event, no save. */
		c->cc_seq = c->cc_seq + 1U;
	} else {
		/* no other edge exists */
	}
}

void power_cap_set_inputs_valid(struct power_cap_ctx *c, bool valid)
{
	c->inputs_valid = valid;
}

void power_cap_hold(struct power_cap_ctx *c, bool hold) { c->held = hold; }

bool power_cap_reads_stable(const struct power_cap_ctx *c)
{
	return c->equal_reads >= c->cfg.stable_reads;
}

static bool raise_allowed(const struct power_cap_ctx *c, bool cc_high)
{
	return cc_high && (c->store.locked == 0U) && (c->store.backoff_remaining_s == 0U) &&
	       power_cap_reads_stable(c);
}

bool power_cap_choose_radio(struct power_cap_ctx *c, bool restarted_weak)
{
	c->radio_full = c->cfg.radio_limit && !restarted_weak && !edge_pending(c) &&
			raise_allowed(c, c->source_good);
	return c->radio_full;
}

bool power_cap_restart_wanted(const struct power_cap_ctx *c)
{
	return c->radio_full && !c->source_good &&
	       ((c->last_ms - c->weak_since_ms) >= c->cfg.weak_ms);
}

/* The time of a weak source runs from the first step that sees it. */
static void watch_source(struct power_cap_ctx *c, const struct power_cap_inputs *in)
{
	bool good = c->inputs_valid && in->supply_ok && in->cc_high;

	if (c->source_good && !good) {
		c->weak_since_ms = c->last_ms;
	}
	c->source_good = good;
	c->radio_stuck = in->radio_stuck;
}

static void advance_time(struct power_cap_ctx *c, uint32_t now_ms)
{
	uint32_t dt;
	uint32_t secs;

	if (!c->have_time) {
		c->have_time = true;
		c->last_ms = now_ms;
		return;
	}
	dt = now_ms - c->last_ms; /* unsigned wrap is defined */
	c->last_ms = now_ms;
	c->sub_ms = sat_add(c->sub_ms, dt);
	secs = c->sub_ms / MS_PER_S;
	if (secs == 0U) {
		return;
	}
	c->sub_ms -= secs * MS_PER_S;
	c->store.window_elapsed_s = sat_add(c->store.window_elapsed_s, secs);
	if (c->store.backoff_remaining_s > secs) {
		c->store.backoff_remaining_s -= secs;
	} else {
		c->store.backoff_remaining_s = 0U;
	}
	save(c);
}

static void lower_to_default(struct power_cap_ctx *c)
{
	if (c->level != POWER_LEVEL_DEFAULT) {
		c->level = POWER_LEVEL_DEFAULT;
		c->above_default = false;
		c->ops.cap_changed(c->ops.user, POWER_LEVEL_DEFAULT,
				   c->cfg.budget_ua[POWER_LEVEL_DEFAULT]);
	}
	c->above_default = false;
}

static void raise_to(struct power_cap_ctx *c, enum power_level target)
{
	if (c->level != POWER_LEVEL_DEFAULT) {
		return; /* only DEFAULT is raised from; the target is a configuration constant */
	}
	if (edge_pending(c)) {
		return; /* an edge arrived during this step: no raise (SW-005, SW-006) */
	}
	/* above_default first: an interrupt in between counts a shed edge (the safe side) */
	c->above_default = true;
	c->level = target;
	c->ops.cap_changed(c->ops.user, target, c->cfg.budget_ua[target]);
}

void power_cap_step(struct power_cap_ctx *c, const struct power_cap_inputs *in, uint32_t now_ms)
{
	uint32_t fall = 0U;
	uint32_t cc = 0U;
	uint32_t shed = 0U;
	uint32_t pending = 0U;
	bool edge = false;

	advance_time(c, now_ms);
	watch_source(c, in);

	/* Handle the edges that the interrupt latched. The copies are updated to the values read
	 * here, so an edge that arrives later is still pending at the next step. */
	fall = c->fall_seq;
	cc = c->cc_seq;
	edge = (fall != c->fall_seen) || (cc != c->cc_seen);
	if (edge) {
		lower_to_default(c);
		restart_count(c);
	}
	c->fall_seen = fall;
	c->cc_seen = cc;

	/* Shed edges are events, counted once from the retained sequence numbers. */
	shed = word_load(&c->store.shed_seq);
	pending = pending_shed_events(c, shed);
	if (shed != c->store.shed_counted) {
		c->store.shed_counted = shed;
		add_events(c, pending);
		save(c);
	}

	if (!c->inputs_valid || !in->supply_ok) {
		lower_to_default(c);
		restart_count(c);
		return;
	}

	/* The stale-flag rule: the supply is ok again, so the flag has no meaning left (SW-007).
	 * Not while an edge was just latched. */
	if ((word_load(&c->store.supply_flag) != 0U) && !edge) {
		word_store(&c->store.supply_flag, 0U);
		save(c);
	}

	/* Sample on every pass; count a read only when read_period_ms have passed (SW-005). A sample
	 * that differs from the current run restarts the count. */
	if ((c->equal_reads == 0U) || (in->cc_high != c->last_advert)) {
		c->last_advert = in->cc_high;
		c->equal_reads = 1U;
		c->last_counted_ms = now_ms;
	} else if ((now_ms - c->last_counted_ms) >= c->cfg.read_period_ms) {
		c->equal_reads = sat_add(c->equal_reads, 1U);
		c->last_counted_ms = now_ms;
	} else {
		/* sampled, not counted */
	}

	if (!c->held && raise_allowed(c, in->cc_high)) {
		raise_to(c, c->cfg.high_unlocked ? POWER_LEVEL_HIGH : POWER_LEVEL_HIGH_LOCKED);
	} else {
		lower_to_default(c);
	}
}

void power_cap_service(struct power_cap_ctx *c, const struct power_cap_inputs *in,
		       uint32_t now_ms)
{
	power_cap_step(c, in, now_ms);
	/* SW-010: the watchdog is fed only here, from the loop that runs the cap logic. */
	c->ops.wdt_feed(c->ops.user);
}

uint32_t power_cap_budget_ua(const struct power_cap_ctx *c)
{
	bool edge = edge_pending(c);

	if (c->radio_stuck || (c->radio_full && (edge || !c->source_good))) {
		return 0U;
	}
	return c->cfg.budget_ua[edge ? POWER_LEVEL_DEFAULT : c->level];
}

enum power_level power_cap_level(const struct power_cap_ctx *c)
{
	return c->level;
}

bool power_cap_locked(const struct power_cap_ctx *c)
{
	return word_load(&c->store.locked) != 0U;
}
