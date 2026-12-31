/* SPDX-License-Identifier: Apache-2.0 */
/* See update_job.h. */
#include "update/update_job.h"

#include <errno.h>

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/atomic.h>

#include "cfg/cfg_service.h"
#include "flow_thread.h"
#include "power_cap_zephyr.h"
#include "restart_hw.h"
#include "update/image_sign.h"

LOG_MODULE_REGISTER(update, LOG_LEVEL_INF);

#define STATE_BITS 3U
#define STATE_MASK 7U

/* The number of the upload and its state, in one word for the main loop. */
static atomic_t phase;
/* The word for which the ring showed the update. An answer for an old upload does not count. */
static atomic_t lit;

/* ---- the server thread ---- */

static struct update_rx rx;
static struct image_want want;
static struct image_info info;
static struct image_sign sign;
static bool signing; /* sign is open */
static uint32_t number;

static void publish(void)
{
	atomic_val_t word = (atomic_val_t)((number << STATE_BITS) | (uint32_t)rx.info.state);

	if (atomic_set(&phase, word) != word) {
		LOG_INF("update: state %d, error %d", (int)rx.info.state, rx.info.error);
	}
}

static int read_new(void *user, uint32_t at, uint8_t *to, size_t len)
{
	ARG_UNUSED(user);
	return rx.flash->read(rx.flash->user, at, to, len);
}

/* One part of the check. 1: go on. */
static int check_part(void)
{
	static const struct image_read from = {.read = read_new};
	int rc;

	if (signing) {
		return image_sign_step(&sign);
	}
	rc = image_check(&from, rx.info.size, &want, &info);
	rc = (rc == 0) ? image_sign_begin(&sign, &from, &info) : rc;
	signing = rc == 0;
	return signing ? 1 : rc;
}

static void check(void)
{
	int rc;

	if (rx.info.state != UPDATE_CHECK) {
		if (signing) { /* the session or the time ended */
			image_sign_stop(&sign);
			signing = false;
		}
		return;
	}
	rc = check_part();
	if (rc != 1) {
		signing = false;
		(void)update_rx_checked(&rx, rc);
	}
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
	return rx.info.state == UPDATE_CHECK;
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

bool update_job_busy(void) { return state_of(atomic_get(&phase)) != UPDATE_NONE; }

/* ---- the main loop ---- */

static bool showing;
static bool restarting;
static uint32_t restart_ms; /* the first pass that saw UPDATE_RESTART */

void update_job_main_pass(uint32_t now_ms)
{
	atomic_val_t word = atomic_get(&phase);
	enum update_state state = state_of(word);

	if (showing != (state != UPDATE_NONE)) {
		showing = !showing;
		power_cap_zephyr_hold(showing);
		flow_thread_update(showing);
	}
	if ((state == UPDATE_WAIT_LIGHT) && flow_thread_update_shown()) {
		(void)atomic_set(&lit, word);
	}
	if (state != UPDATE_RESTART) {
		restarting = false;
	} else if (!restarting) {
		restarting = true;
		restart_ms = now_ms;
	} else if ((now_ms - restart_ms) >= UPDATE_RESTART_MS) {
		restart_hw_now();
	} else {
		/* the page can still read the state */
	}
}

int update_job_init(const struct update_flash *flash)
{
	int rc;

	update_rx_init(&rx, flash);
	want = (struct image_want){.max = flash->max,
				   .hardware = CONFIG_LUMNAL_HARDWARE,
				   .data_format = CONFIG_LUMNAL_DATA_FORMAT};
	publish();
	rc = flash->running_hash(flash->user, want.hash);
	if (rc == 0) {
		LOG_INF("firmware hash %02x%02x%02x%02x", want.hash[0], want.hash[1], want.hash[2],
			want.hash[3]);
	}
	return rc;
}
