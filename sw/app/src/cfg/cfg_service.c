/* SPDX-License-Identifier: Apache-2.0 */
/* The table of states is in plan 33, section 4.3. */
#include "cfg_service.h"

#include <errno.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

LOG_MODULE_REGISTER(cfg, LOG_LEVEL_INF);

#define QUIET_MS 200U	/* after the last change */
#define LATEST_MS 2000U /* after the first open change */
#define RETRY_MS 1000U
#define ATTEMPTS_MAX 3U
#define CHECK_PIECE 256U

enum step_state {
	ST_LOCKED, /* also before cfg_service_init */
	ST_UNCLEAN,
	ST_IDLE,
	ST_WRITE,
	ST_CHECK,
	ST_CLOSE,
	ST_RETRY,
	ST_FAILED,
	ST_WIPED
};

static K_MUTEX_DEFINE(lock);

/* Under the lock. Only the main loop writes state, room and saved_change. */
static uint8_t settings[CFG_PAYLOAD_MAX];
static size_t settings_len;
static uint32_t change;	      /* goes up at each change */
static uint32_t saved_change; /* its value in the flash */
static bool wipe_wanted;
static bool room;
static enum step_state state;

/* Written by the main loop only: `slot`, `offset`, `size` and `done` without the lock, all else
 * under it. */
static struct cfg_store store;
static struct {
	uint8_t slot[CFG_SLOT_MAX];
	size_t len;    /* of the payload */
	bool wipe;     /* the slot is a wipe */
	bool saved;    /* the payload is the one in the flash */
	uint32_t from; /* the value of `change` at the copy */
	uint32_t offset;
	size_t size;
	size_t done; /* bytes written or checked */
} work;
static struct {
	uint32_t seen; /* the value of `change` in the last step */
	uint32_t first_ms;
	uint32_t last_ms;
	uint32_t retry_ms;
	uint32_t attempts;
	bool open;
	bool now; /* after a failed attempt: do not wait again */
} times;

static void take(void) { (void)k_mutex_lock(&lock, K_FOREVER); }
static void give(void) { (void)k_mutex_unlock(&lock); }

int cfg_service_init(const struct cfg_flash *flash)
{
	size_t len = 0U;
	int rc = -EIO;

	take();
	(void)memset(&work, 0, sizeof(work));
	(void)memset(&times, 0, sizeof(times));
	if (flash != NULL) {
		rc = cfg_store_start(&store, flash, &work.slot[CFG_HEAD], &len);
	}
	work.len = cfg_records_check(&work.slot[CFG_HEAD], len);
	work.saved = (rc == 0) && (work.len == len);
	(void)memcpy(settings, &work.slot[CFG_HEAD], work.len);
	settings_len = work.len;
	change = 0U;
	saved_change = 0U;
	wipe_wanted = false;
	room = (flash != NULL) && cfg_store_room(&store);
	if ((rc == 0) || (rc == -ENOENT)) {
		state = ST_IDLE;
	} else {
		state = (rc == -ENOTEMPTY) ? ST_UNCLEAN : ST_LOCKED;
	}
	give();
	LOG_INF("settings: %d, number %u, sector %u, %u bytes", rc, store.sequence, store.sector,
		(unsigned int)len);
	if (work.len != len) {
		LOG_WRN("damaged records: %u bytes ignored", (unsigned int)(len - work.len));
	}
	if ((flash != NULL) && ((store.stuck | store.refused) != 0U)) {
		LOG_ERR("sectors with an erase error 0x%02x, a write error 0x%02x", store.stuck,
			store.refused);
	}
	return rc;
}

/* ---- any thread ---- */

int cfg_service_get(uint16_t id, void *to, size_t cap)
{
	int rc;

	take();
	rc = cfg_records_get(settings, settings_len, id, to, cap);
	give();
	return rc;
}

static int set_locked(uint16_t id, const void *from, size_t n)
{
	int len;

	if (wipe_wanted) {
		return -ESHUTDOWN;
	}
	if ((state == ST_LOCKED) || (state == ST_UNCLEAN)) {
		return -EROFS;
	}
	if (cfg_records_same(settings, settings_len, id, from, n)) {
		change += (state == ST_FAILED) ? 1U : 0U; /* try to save again */
		return 0;
	}
	if (!room) {
		return -EAGAIN;
	}
	len = cfg_records_set(settings, settings_len, id, from, n);
	if (len < 0) {
		return len;
	}
	settings_len = (size_t)len;
	change++;
	return 0;
}

int cfg_service_set(uint16_t id, const void *from, size_t n)
{
	int rc;

	take();
	rc = set_locked(id, from, n);
	give();
	return rc;
}

int cfg_service_wipe(void)
{
	int rc = -EROFS;

	take();
	if ((state != ST_LOCKED) && (state != ST_UNCLEAN)) {
		(void)memset(settings, 0, sizeof(settings));
		settings_len = 0U;
		wipe_wanted = true;
		rc = 0;
	}
	give();
	return rc;
}

static enum cfg_service_state state_locked(void)
{
	switch (state) {
	case ST_LOCKED:
		return CFG_LOCKED;
	case ST_UNCLEAN:
		return CFG_UNCLEAN;
	case ST_WIPED:
		return CFG_WIPED;
	case ST_FAILED:
		/* a wipe or a change that no step has seen is not a failure */
		return ((wipe_wanted && !work.wipe) || (change != times.seen)) ? CFG_PENDING
									       : CFG_FAILED;
	case ST_IDLE:
		if (!wipe_wanted && (change == saved_change)) {
			return room ? CFG_SAVED : CFG_FULL;
		}
		return CFG_PENDING;
	default:
		return CFG_PENDING;
	}
}

enum cfg_service_state cfg_service_state(void)
{
	enum cfg_service_state now;

	take();
	now = state_locked();
	give();
	return now;
}

/* ---- the main loop, under the lock ---- */

static void begin(bool wipe)
{
	int rc;

	work.wipe = wipe;
	work.saved = false;
	work.len = settings_len; /* 0 for a wipe */
	work.from = change;
	work.done = 0U;
	(void)memset(work.slot, 0, sizeof(work.slot));
	(void)memcpy(&work.slot[CFG_HEAD], settings, settings_len);
	rc = cfg_store_begin(&store, work.slot, work.len, wipe, &work.offset, &work.size);
	room = cfg_store_room(&store);
	state = (rc == 0) ? ST_WRITE : ST_FAILED;
	if (rc != 0) {
		LOG_ERR("no place: %d", rc);
	}
}

static bool unchanged(void)
{
	return work.saved && (work.len == settings_len) &&
	       (memcmp(&work.slot[CFG_HEAD], settings, settings_len) == 0);
}

static void idle(uint32_t now_ms)
{
	if (wipe_wanted) {
		begin(true);
		return;
	}
	if (!times.open || (!times.now && ((now_ms - times.last_ms) < QUIET_MS) &&
			    ((now_ms - times.first_ms) < LATEST_MS))) {
		return;
	}
	times.now = false;
	if (unchanged()) {
		saved_change = change;
		times.open = false;
	} else {
		begin(false);
	}
}

/* The time of a change is that of the first step that sees it. */
static void watch(uint32_t now_ms)
{
	if (times.seen != change) {
		times.seen = change;
		times.last_ms = now_ms;
		times.first_ms = times.open ? times.first_ms : now_ms;
		times.open = true;
	}
}

/* Everything that needs no flash. */
static void step_locked(uint32_t now_ms)
{
	bool changed = times.seen != change;

	watch(now_ms);
	if (wipe_wanted && !work.wipe && (state != ST_IDLE)) {
		if ((state != ST_RETRY) && (state != ST_FAILED)) {
			cfg_store_failed(&store); /* the slot is not complete */
			room = cfg_store_room(&store);
		}
		times.attempts = 0U;
		state = ST_IDLE;
		return;
	}
	if (state == ST_IDLE) {
		idle(now_ms);
	} else if (state == ST_RETRY) {
		if ((now_ms - times.retry_ms) >= RETRY_MS) {
			times.now = true;
			state = ST_IDLE;
		}
	} else if ((state == ST_FAILED) && !work.wipe && changed) {
		times.attempts = 0U;
		state = ST_IDLE;
	} else {
		/* the flash is next, or nothing until the next start */
	}
}

/* ---- the main loop, without the lock: at most one write ---- */

static int write_part(size_t from, size_t n)
{
	return store.flash->write(store.flash->user, work.offset + (uint32_t)from, &work.slot[from],
				  n);
}

static int check_part(size_t from, size_t n)
{
	uint8_t back[CHECK_PIECE];
	int rc = store.flash->read(store.flash->user, work.offset + (uint32_t)from, back, n);

	return ((rc == 0) && (memcmp(back, &work.slot[from], n) != 0)) ? -EIO : rc;
}

/* The next state, or a negative errno. Rule 11: the last part only after the check. */
static int flash_step(void)
{
	size_t last = work.size - CFG_ALIGN;
	size_t rest = last - work.done;
	size_t n;
	int rc;

	if (state == ST_CLOSE) {
		rc = write_part(last, CFG_ALIGN);
		rc = (rc == 0) ? check_part(last, CFG_ALIGN) : rc;
		return (rc == 0) ? (work.wipe ? (int)ST_WIPED : (int)ST_IDLE) : rc;
	}
	if (state == ST_CHECK) {
		n = MIN(rest, CHECK_PIECE);
		rc = check_part(work.done, n);
	} else {
		/* the first part alone (plan 33, section 4.2) */
		n = (work.done == 0U) ? CFG_ALIGN : MIN(rest, CFG_PIECE);
		rc = write_part(work.done, n);
	}
	if (rc != 0) {
		return rc;
	}
	work.done += n;
	if (work.done < last) {
		return (int)state;
	}
	work.done = 0U;
	return (state == ST_WRITE) ? (int)ST_CHECK : (int)ST_CLOSE;
}

static void finish_locked(int rc, uint32_t now_ms)
{
	if (rc < 0) {
		cfg_store_failed(&store);
		room = cfg_store_room(&store);
		times.attempts++;
		times.retry_ms = now_ms;
		state = (!work.wipe && (times.attempts >= ATTEMPTS_MAX)) ? ST_FAILED : ST_RETRY;
		LOG_ERR("settings number %u not saved: %d", store.sequence, rc);
		return;
	}
	if (state == ST_CLOSE) {
		times.attempts = 0U;
		work.saved = !work.wipe;
		saved_change = work.from;
		times.open = times.seen != work.from; /* a change during the save */
		times.first_ms = times.last_ms;
		LOG_INF("%s number %u at 0x%04x", work.wipe ? "wipe" : "settings", store.sequence,
			(unsigned int)work.offset);
		if (!room) {
			LOG_WRN("no room for more settings before the next start");
		}
	}
	state = (enum step_state)rc;
}

void cfg_service_step(uint32_t now_ms)
{
	bool flash;
	int rc;

	take();
	step_locked(now_ms);
	flash = (state == ST_WRITE) || (state == ST_CHECK) || (state == ST_CLOSE);
	give();
	if (!flash) {
		return;
	}
	rc = flash_step(); /* only the main loop writes `state` */
	take();
	finish_locked(rc, now_ms);
	give();
}
