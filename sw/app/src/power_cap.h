/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Power cap logic (plan 13 S2): decides which LED current budget is in force. It replaces `gate`
 * (plan 07). Requirements: SW-005, SW-006, SW-007, SW-008, SW-009, SW-010, SW-011 (budget getter),
 * SW-045 (the radio mode, plan 41 section 4.3).
 * Pure C, no Zephyr include, so that the logic runs unchanged on the host. Hardware access goes
 * through struct power_cap_ops and the caller of power_cap_on_edge.
 *
 * Open values (the bracketed values of SW-005 to SW-011) are fields of struct power_cap_config,
 * never constants.
 *
 * Threading model (one core, no atomic read-modify-write):
 *  - power_cap_on_edge runs in the interrupt. It is the only writer of fall_seq, cc_seq,
 *    store.shed_seq and store.supply_flag. It reads above_default.
 *  - power_cap_boot, power_cap_step and power_cap_service run in the main loop. They are the only
 *    writers of every other field. They read the counters of the interrupt.
 *  - power_cap_budget_ua is called from the main loop only (led_out_poll and led_out_submit).
 *  - store_save always receives a pointer to the live store. The glue writes it word by word, so
 *    the interrupt and the loop never write the same word.
 */
#ifndef LUMNAL_POWER_CAP_H
#define LUMNAL_POWER_CAP_H

#include <stdbool.h>
#include <stdint.h>

enum power_level {
	POWER_LEVEL_DEFAULT = 0,
	POWER_LEVEL_HIGH_LOCKED,
	POWER_LEVEL_HIGH,
	POWER_LEVEL_COUNT
};

enum power_reset_cause {
	POWER_RESET_POWER_ON = 0,
	POWER_RESET_BROWNOUT,
	POWER_RESET_WATCHDOG,
	POWER_RESET_OTHER
};

enum power_edge {
	POWER_EDGE_SUPPLY_OK_FALL = 0, /* falling edge of GATE_OK_RB  */
	POWER_EDGE_CC_LEAVES_HIGH      /* CC_OK_1A5 (GPIO0) leaves "1.5 A or more" */
};

struct power_cap_config {
	uint32_t read_period_ms;  /* [100] SW-005: counted reads are at least this far apart */
	uint32_t stable_reads;    /* [6]   SW-005 */
	uint32_t reaction_ms;     /* [100] SW-006 bound, checked at init, not a timer */
	uint32_t latch_ms;        /* [1]   SW-009 interrupt latency */
	uint32_t frame_ms;        /* [50]  SW-011: longest time between two frame sends */
	uint32_t backoff_s;       /* [60]  SW-007 */
	uint32_t event_max;       /* [3]   SW-007: brown-out and watchdog resets, shed edges */
	uint32_t event_window_s;  /* [600] SW-007 */
	uint32_t budget_ua[POWER_LEVEL_COUNT]; /* LED budget per level in microamps (SW-011) */
	bool high_unlocked;       /* false until TC-213 and a documented change */
	bool radio_limit;         /* SW-045 applies: the board with the ESP32-C6 */
	uint32_t weak_ms;         /* [1000] SW-045 (2): a weak source for this time gives a restart */
};

#define POWER_CAP_STORE_MAGIC 0x42554C42U /* "BULB" */

/* Retained over a reset (SW-007). Times are elapsed seconds, never absolute ticks. */
struct power_cap_store {
	uint32_t magic;
	uint32_t magic_inv;           /* ~magic: both must match, or the store is not valid */
	uint32_t event_count;
	uint32_t window_elapsed_s;
	uint32_t backoff_remaining_s;
	uint32_t shed_seq;            /* fall edges seen above DEFAULT; written only by the interrupt */
	uint32_t shed_counted;        /* of those, the ones already counted as events; the loop */
	uint32_t locked;              /* own word, written by the loop */
	uint32_t supply_flag;         /* own word: set by the interrupt, cleared by the loop */
};

struct power_cap_inputs {
	bool supply_ok; /* GATE_OK_RB: supply valid and no limiter fault */
	bool cc_high;   /* CC_OK_1A5 (GPIO0): advertised current is 1.5 A or more */
	bool radio_stuck; /* SW-045 (4): the radio has no limit, and it does not stop */
};

struct power_cap_ops {
	void (*store_save)(void *user, const struct power_cap_store *s);
	void (*cap_changed)(void *user, enum power_level level, uint32_t budget_ua);
	void (*wdt_feed)(void *user);
	void *user;
};

struct power_cap_ctx {
	struct power_cap_config cfg;
	struct power_cap_ops ops;
	struct power_cap_store store;
	enum power_level level;          /* written only by the loop */
	volatile uint32_t fall_seq;      /* written only by power_cap_on_edge */
	volatile uint32_t cc_seq;        /* written only by power_cap_on_edge */
	uint32_t fall_seen;              /* written only by the loop; a counter that differs from its */
	uint32_t cc_seen;                /* copy is an edge that no step has handled yet */
	volatile bool above_default;     /* written only by the loop, read by the interrupt */
	bool inputs_valid;
	bool held;                       /* no raise; the count goes on (SW-005) */
	bool radio_full;                 /* SW-045: the mode of this start */
	bool radio_stuck;
	bool source_good;                /* the inputs of the last step */
	uint32_t weak_since_ms;          /* only without source_good */
	bool last_advert;                /* value of the current run of equal reads */
	uint32_t equal_reads;            /* 0: no run yet */
	uint32_t last_counted_ms;        /* time of the last counted read */
	bool have_time;
	uint32_t last_ms;
	uint32_t sub_ms;                 /* milliseconds not yet added to the second counters */
};

/* Fills a valid, empty store (power-on state). */
void power_cap_store_clear(struct power_cap_store *s);

/* True when both magic words match. */
bool power_cap_store_valid(const struct power_cap_store *s);

/*
 * Copies cfg and ops and starts at DEFAULT.
 * Returns 0, or -EINVAL for a null pointer, a null ops callback, stable_reads or read_period_ms of
 * zero, or latch_ms + frame_ms above reaction_ms (the SW-006 chain does not fit).
 */
int power_cap_init(struct power_cap_ctx *c, const struct power_cap_config *cfg,
		   const struct power_cap_ops *ops);

/*
 * Call once after the reset, before the inputs are valid. The first read of GATE_OK_RB, the reset
 * cause and the retained store come from the caller. Events (SW-007): a brown-out or watchdog
 * reset with GATE_OK_RB high at the first read and no retained supply flag; a reset that is not a
 * power-on reset with a store that is not valid and GATE_OK_RB high; every fall edge that the
 * interrupt saw above DEFAULT and the loop has not counted (shed_seq - shed_counted). A power-on
 * reset clears the store. The supply flag is cleared after use.
 */
void power_cap_boot(struct power_cap_ctx *c, enum power_reset_cause cause, bool supply_ok_first_read,
		    const struct power_cap_store *retained);

/*
 * Interrupt context. POWER_EDGE_SUPPLY_OK_FALL counts the edge, sets the retained supply flag,
 * counts a shed edge when the level is above DEFAULT and calls store_save.
 * POWER_EDGE_CC_LEAVES_HIGH only counts the edge (a source change is not a supply fall).
 */
void power_cap_on_edge(struct power_cap_ctx *c, enum power_edge e);

/* The pins are configured as inputs. Until then the level is DEFAULT (SW-009). */
void power_cap_set_inputs_valid(struct power_cap_ctx *c, bool valid);

/* True: the level goes to DEFAULT at the next step and stays there. The reads are counted all the
 * time, so the level can rise directly after the hold (SW-005). */
void power_cap_hold(struct power_cap_ctx *c, bool hold);

/* stable_reads equal reads of a good supply, with each current. */
bool power_cap_reads_stable(const struct power_cap_ctx *c);

/*
 * One time in each start, before the radio (SW-045 (1)). True: the full mode. False: the limited
 * mode, also without a stable read of 1.5 A, with a lock or a back-off, or when restarted_weak says
 * that the source was the reason of an earlier restart.
 */
bool power_cap_choose_radio(struct power_cap_ctx *c, bool restarted_weak);

/* SW-045 (2): the mode is full and the source is not good for weak_ms. */
bool power_cap_restart_wanted(const struct power_cap_ctx *c);

/*
 * One pass of the main loop (call at least every frame_ms). Samples cc_high on every call; counts
 * a sample as one of the stable reads only when read_period_ms have passed since the last counted
 * read. Never feeds the watchdog.
 */
void power_cap_step(struct power_cap_ctx *c, const struct power_cap_inputs *in, uint32_t now_ms);

/* SW-010: the only function that feeds the watchdog: power_cap_step, then wdt_feed. */
void power_cap_service(struct power_cap_ctx *c, const struct power_cap_inputs *in,
		       uint32_t now_ms);

/* The cap in force in microamps: the DEFAULT budget while an edge is not yet handled by a step. It is
 * 0 when the radio can take all of a weak source: full mode and no good source, or a stuck radio. */
uint32_t power_cap_budget_ua(const struct power_cap_ctx *c);

/* The level of the last step. */
enum power_level power_cap_level(const struct power_cap_ctx *c);

/* SW-007: the lock state, for the log and the indication. */
bool power_cap_locked(const struct power_cap_ctx *c);

#endif /* LUMNAL_POWER_CAP_H */
