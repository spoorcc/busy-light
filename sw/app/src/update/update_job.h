/* SPDX-License-Identifier: Apache-2.0 */
/*
 * One firmware update (SYS-029, SW-024, SW-039, SW-040; plan 40 section 4.3): connects the states
 * of update_rx to the slot, the checks, the light and the restart. The server thread owns the
 * states. The main loop only reads the state and answers that the ring shows the update, without a
 * lock: it never waits for an erase.
 */
#ifndef LUMNAL_UPDATE_JOB_H
#define LUMNAL_UPDATE_JOB_H

#include <stdbool.h>
#include <stdint.h>

#include "update/update_record.h"
#include "update/update_rx.h"

#define UPDATE_RESTART_MS 3000U /* so that the page can read the state */
#define UPDATE_STORE_MS 5000	/* for the record before the mark (SW-043) */
#define UPDATE_ALIVE_MS 10000U	/* the oldest sign of life of a healthy network thread */
#define UPDATE_BACK_MS 1000U	/* for the picture and the reason before the way back */

#if defined(CONFIG_LUMNAL_UPDATE)

/* Before the threads. Not 0: the hash of the running firmware is not known; updates still work. */
int update_job_init(const struct update_flash *flash);
/* After app_start, which loads the settings: the result of the last update (SW-043). */
void update_job_started(void);

/* The main loop, in each pass, before its frame: the light, the current limit, the restart, and the
 * confirmation of a firmware on trial (plan 40 section 4.4). */
void update_job_main_pass(uint32_t now_ms);

/* The server thread, between two connections. True: call it again at once. */
bool update_job_server_pass(void);

/* The server thread: the requests, see update_rx.h. -EBUSY also while a reset is not complete. */
int update_job_begin(const uint8_t session[UPDATE_SESSION_LEN], uint32_t size);
int update_job_piece(const uint8_t session[UPDATE_SESSION_LEN], uint32_t at, const uint8_t *data,
		     size_t len);
int update_job_end(const uint8_t session[UPDATE_SESSION_LEN]);
int update_job_cancel(const uint8_t session[UPDATE_SESSION_LEN]);
void update_job_session_gone(const uint8_t session[UPDATE_SESSION_LEN]);
void update_job_info(struct update_info *to);

/* Any thread. This firmware is not confirmed. */
bool update_job_on_trial(void);
/* Any thread. The first bytes of the hash of this firmware; zeros: not known. */
void update_job_hash(uint8_t to[UPDATE_HASH_PART]);
/* Any thread. The last update: tried, installed or gone back. */
void update_job_last(struct update_record *to);

/* Any thread: an update runs, or this firmware is not confirmed. The poll waits, the button does
 * nothing and there is no reset (SW-042). */
bool update_job_busy(void);

#else /* a build without updates */

static inline void update_job_main_pass(uint32_t now_ms) { (void)now_ms; }
static inline bool update_job_server_pass(void) { return false; }
static inline bool update_job_busy(void) { return false; }

#endif
#endif
