/* SPDX-License-Identifier: Apache-2.0 */
/* See update_job.h. */
#include "update/update_job.h"

#include <errno.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/atomic.h>

#include "cfg/cfg_service.h"
#include "event_log.h"
#include "flow_thread.h"
#include "net/net_port.h"
#include "power_cap_zephyr.h"
#include "restart_hw.h"
#include "supervision.h"
#include "update/image_sign.h"
#include "update/update_confirm.h"

LOG_MODULE_REGISTER(update, LOG_LEVEL_INF);

#define STATE_BITS 3U
#define STATE_MASK 7U

/* The number of the upload and its state, in one word for the main loop. */
static atomic_t phase;
/* The word for which the ring showed the update. An answer for an old upload does not count. */
static atomic_t lit;

static atomic_t on_trial; /* this firmware is not confirmed */
static bool hash_known;	  /* want.hash is that of this firmware */

/* ---- the record of the last update ---- */

/* The main loop writes it until the confirmation, and the server after it. */
static struct k_spinlock last_lock;
static struct update_record last;

void update_job_last(struct update_record *to)
{
	k_spinlock_key_t key = k_spin_lock(&last_lock);

	*to = last;
	k_spin_unlock(&last_lock, key);
}

/* 0, or an error of cfg_service_set. */
static int store_last(const struct update_record *r)
{
	k_spinlock_key_t key = k_spin_lock(&last_lock);
	uint8_t data[UPDATE_RECORD_LEN];

	last = *r;
	k_spin_unlock(&last_lock, key);
	update_record_write(r, data);
	return cfg_service_set(CFG_SETTINGS, CFG_ID_UPDATE, data,
			       (r->result == (uint8_t)RESULT_NONE) ? 0U : sizeof(data));
}

/* ---- the server thread ---- */

static struct update_rx rx;
static struct image_want want;
static struct image_info info;
static struct image_sign sign;
static enum { CHECK_HEADER, CHECK_HASH, CHECK_STORE } stage; /* of UPDATE_CHECK */
static int64_t store_ms;				     /* the start of CHECK_STORE */
static struct update_record before;			     /* the record before CHECK_STORE */
static uint32_t number;

static void note_error(void)
{
	bool ended = (rx.info.error == -ETIMEDOUT) || (rx.info.error == -ECONNRESET) ||
		     (rx.info.error == -ECANCELED);

	event_log_add(ended ? EV_UPDATE_CANCELLED : EV_UPDATE_REFUSED);
}

static void publish(void)
{
	atomic_val_t word = (atomic_val_t)((number << STATE_BITS) | (uint32_t)rx.info.state);

	atomic_val_t old = atomic_set(&phase, word);

	if (old == word) {
		return;
	}
	LOG_INF("update: state %d, error %d", (int)rx.info.state, rx.info.error);
	if ((rx.info.state == UPDATE_NONE) && (rx.info.error != 0)) {
		note_error();
	}
}

static int read_new(void *user, uint32_t at, uint8_t *to, size_t len)
{
	ARG_UNUSED(user);
	return rx.flash->read(rx.flash->user, at, to, len);
}

/* Each part gives 1: go on, or the result of the check. */
static int check_header(void)
{
	static const struct image_read from = {.read = read_new};
	int rc = image_check(&from, rx.info.size, &want, &info);

	rc = (rc == 0) ? image_sign_begin(&sign, &from, &info) : rc;
	if (rc != 0) {
		return rc;
	}
	stage = CHECK_HASH;
	return 1;
}

/* After a good signature: the next start must know what it tries (SW-043). */
static int check_hash(void)
{
	struct update_record tried = {.result = (uint8_t)RESULT_TRIED};
	int rc = image_sign_step(&sign);

	if (rc != 0) {
		return rc;
	}
	(void)memcpy(tried.from, want.hash, sizeof(tried.from));
	(void)memcpy(tried.to, info.hash, sizeof(tried.to));
	update_job_last(&before);
	stage = CHECK_STORE;
	store_ms = k_uptime_get();
	return (store_last(&tried) == 0) ? 1 : -ENOSPC;
}

static int check_store(void)
{
	enum cfg_service_state state = cfg_service_state(CFG_SETTINGS);

	if ((state == CFG_SAVED) || (state == CFG_FULL)) {
		return 0; /* CFG_FULL: saved, but the record took the last room */
	}
	return ((state == CFG_PENDING) && ((k_uptime_get() - store_ms) < UPDATE_STORE_MS))
		   ? 1
		   : -ENOSPC;
}

/* The check is over, or the session or the time ended it. */
static void end_check(void)
{
	if (stage == CHECK_HASH) {
		image_sign_stop(&sign); /* no effect after the last step */
	}
	if ((stage == CHECK_STORE) && (rx.info.state != UPDATE_RESTART)) {
		(void)store_last(&before); /* nothing was tried */
	}
	stage = CHECK_HEADER;
}

static void check(void)
{
	int rc = 0;

	if (rx.info.state == UPDATE_CHECK) {
		rc = (stage == CHECK_HEADER) ? check_header()
		     : (stage == CHECK_HASH) ? check_hash()
					     : check_store();
		if (rc == 1) {
			return;
		}
		(void)update_rx_checked(&rx, rc);
	}
	end_check();
}

bool update_job_server_pass(void)
{
	int64_t now_ms = k_uptime_get();

	update_rx_step(&rx, now_ms);
	if ((rx.info.state == UPDATE_WAIT_LIGHT) && (atomic_get(&lit) == atomic_get(&phase))) {
		(void)update_rx_light(&rx, now_ms); /* the first erase */
	}
	check();
	publish();
	return (rx.info.state == UPDATE_CHECK) && (stage != CHECK_STORE);
}

int update_job_begin(const uint8_t session[UPDATE_SESSION_LEN], uint32_t size)
{
	uint8_t reset;
	int rc;

	if (cfg_service_get(CFG_SETTINGS, CFG_ID_RESET, &reset, sizeof(reset)) != -ENOENT) {
		return -EBUSY; /* SW-042: a new firmware must not continue a reset */
	}
	rc = update_rx_begin(&rx, k_uptime_get(), session, size);
	if (rc == 0) {
		number++;
		event_log_add(EV_UPDATE_STARTED);
	} else if (rc != -EBUSY) {
		note_error(); /* the state stays UPDATE_NONE */
	} else {
		/* an update runs */
	}
	publish();
	return rc;
}

int update_job_piece(const uint8_t session[UPDATE_SESSION_LEN], uint32_t at, const uint8_t *data,
		     size_t len)
{
	int rc = update_rx_piece(&rx, k_uptime_get(), session, at, data, len);

	publish();
	return rc;
}

int update_job_end(const uint8_t session[UPDATE_SESSION_LEN])
{
	int rc = update_rx_end(&rx, session);

	publish();
	return rc;
}

int update_job_cancel(const uint8_t session[UPDATE_SESSION_LEN])
{
	int rc = update_rx_cancel(&rx, session);

	publish();
	return rc;
}

void update_job_session_gone(const uint8_t session[UPDATE_SESSION_LEN])
{
	update_rx_session_gone(&rx, session);
	publish();
}

void update_job_info(struct update_info *to) { *to = rx.info; }

/* ---- any thread ---- */

static enum update_state state_of(atomic_val_t word)
{
	return (enum update_state)((uint32_t)word & STATE_MASK);
}

bool update_job_on_trial(void) { return atomic_get(&on_trial) != 0; }

bool update_job_busy(void)
{
	return (state_of(atomic_get(&phase)) != UPDATE_NONE) || update_job_on_trial();
}

/* want.hash changes only before the threads start. */
void update_job_hash(uint8_t to[UPDATE_HASH_PART])
{
	(void)memset(to, 0, UPDATE_HASH_PART);
	if (hash_known) {
		(void)memcpy(to, want.hash, UPDATE_HASH_PART);
	}
}

/* ---- the main loop ---- */

static struct update_confirm confirm;
static bool holding;	/* the current is at DEFAULT because of this file */
static bool restarting; /* restart_ms has a value */
static uint32_t restart_ms;
static bool going_back;

/* The result of the last update, from the firmware that runs. */
static void look_at_last(bool confirmed)
{
	struct update_record r;

	update_job_last(&r);
	if (!hash_known || !update_record_look(&r, want.hash, confirmed)) {
		return;
	}
	(void)store_last(&r); /* without it, the next start looks again */
	if (r.result != (uint8_t)RESULT_NONE) {
		event_log_add((r.result == (uint8_t)RESULT_OK) ? EV_UPDATE_OK : EV_UPDATE_BACK);
	}
	LOG_INF("last update: result %u, reason %u", r.result, r.reason);
}

void update_job_started(void)
{
	uint8_t data[UPDATE_RECORD_LEN];
	int n = cfg_service_get(CFG_SETTINGS, CFG_ID_UPDATE, data, sizeof(data));
	struct update_record r;
	k_spinlock_key_t key;

	(void)update_record_read(data, (n > 0) ? (size_t)n : 0U, &r);
	key = k_spin_lock(&last_lock);
	last = r;
	k_spin_unlock(&last_lock, key);
	look_at_last(atomic_get(&on_trial) == 0);
}

/* The new firmware tells why, for the old one. A missing reason is no fault. */
static void begin_way_back(uint32_t now_ms)
{
	struct update_record r;

	going_back = true;
	restart_ms = now_ms;
	LOG_ERR("not healthy after %u s: back to the old firmware", CONFIRM_LIMIT_MS / 1000U);
	update_job_last(&r);
	if (r.result == (uint8_t)RESULT_TRIED) {
		r.reason = REASON_NOT_HEALTHY;
		(void)store_last(&r);
	}
}

/* A firmware on trial: confirms it, or goes back. */
static void look_at_trial(uint32_t now_ms)
{
	enum net_port port = net_server_port();
	const struct confirm_seen seen = {.healthy = flow_thread_alive(now_ms) &&
						     supervision_healthy(now_ms, UPDATE_ALIVE_MS),
					  .network = port != NET_PORT_NONE,
					  .port_open = port == NET_PORT_OPEN};
	enum confirm_do next = update_confirm_step(&confirm, &seen, now_ms);

	if (next == CONFIRM_NOW) {
		bool ok = rx.flash->confirm(rx.flash->user) == 0;

		update_confirm_done(&confirm, ok, now_ms);
		LOG_INF("confirmation of this firmware: %s", ok ? "good" : "failed");
		if (ok) {
			(void)atomic_set(&on_trial, 0);
			look_at_last(true);
		}
	} else if ((next == CONFIRM_RESTART) && !going_back) {
		begin_way_back(now_ms);
	} else {
		/* wait */
	}
}

static void way_back(uint32_t now_ms)
{
	bool ready = flow_thread_update_shown() && (cfg_service_state(CFG_SETTINGS) != CFG_PENDING);

	if (ready || ((now_ms - restart_ms) >= UPDATE_BACK_MS)) {
		restart_hw_now(); /* the bootloader swaps, because there is no confirmation */
	}
}

/* 3 s after the mark. */
static void restart_soon(uint32_t now_ms)
{
	if (!restarting) {
		restarting = true;
		restart_ms = now_ms;
	} else if ((now_ms - restart_ms) >= UPDATE_RESTART_MS) {
		restart_hw_now();
	} else {
		/* the page can still read the state */
	}
}

void update_job_main_pass(uint32_t now_ms)
{
	atomic_val_t word = atomic_get(&phase);
	enum update_state state = state_of(word);
	bool hold;

	if (atomic_get(&on_trial) != 0) {
		look_at_trial(now_ms);
	}
	/* On trial also: during a swap the LEDs keep their last frame without a limit. In each
	 * pass, because the start of the device releases it. */
	hold = (state != UPDATE_NONE) || (atomic_get(&on_trial) != 0);
	if (hold || holding) {
		power_cap_zephyr_hold(hold);
	}
	holding = hold;
	flow_thread_update((state != UPDATE_NONE) || going_back);
	if (going_back) {
		way_back(now_ms);
	}
	if ((state == UPDATE_WAIT_LIGHT) && flow_thread_update_shown()) {
		(void)atomic_set(&lit, word);
	}
	if (state == UPDATE_RESTART) {
		restart_soon(now_ms);
	} else {
		restarting = false;
	}
}

int update_job_init(const struct update_flash *flash)
{
	bool trial = flash->way_back(flash->user);
	int rc;

	update_rx_init(&rx, flash);
	want = (struct image_want){.max = flash->max,
				   .hardware = CONFIG_LUMNAL_HARDWARE,
				   .data_format = CONFIG_LUMNAL_DATA_FORMAT};
	publish();
	(void)atomic_set(&on_trial, trial ? 1 : 0);
	update_confirm_init(&confirm, trial, k_uptime_get_32());
	going_back = false;
	rc = flash->running_hash(flash->user, want.hash);
	hash_known = rc == 0;
	if (hash_known) {
		LOG_INF("firmware hash %02x%02x%02x%02x%s", want.hash[0], want.hash[1],
			want.hash[2], want.hash[3], trial ? ", on trial" : "");
	}
	return rc;
}
