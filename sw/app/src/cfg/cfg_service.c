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

/* One area of the flash with its payload in RAM. */
struct area {
	/* Under the lock. Only the main loop writes state, room and saved_change. */
	uint8_t payload[CFG_PAYLOAD_MAX];
	size_t len;
	uint32_t change;       /* goes up at each change */
	uint32_t saved_change; /* its value in the flash */
	bool wipe_wanted;
	bool room;
	enum step_state state;

	/* Written by the main loop only: `slot`, `offset`, `size` and `done` without the lock, all
	 * else under it. */
	struct cfg_store store;
	struct {
		uint8_t slot[CFG_SLOT_MAX];
		size_t len;    /* of the payload */
		bool wipe;     /* the slot is a wipe */
		bool saved;    /* the payload is the one in the flash */
		uint32_t from; /* the value of `change` at the copy */
		uint32_t offset;
		size_t size;
		size_t done; /* bytes written or checked */
	} work;
	struct {
		uint32_t seen; /* the value of `change` in the last step */
		uint32_t first_ms;
		uint32_t last_ms;
		uint32_t retry_ms;
		uint32_t attempts;
		bool open;
		bool now; /* after a failed attempt: do not wait again */
	} times;
};

static struct area areas[CFG_AREAS];

static void take(void) { (void)k_mutex_lock(&lock, K_FOREVER); }
static void give(void) { (void)k_mutex_unlock(&lock); }

int cfg_service_init(enum cfg_area area, const struct cfg_flash *flash)
{
	struct area *a = &areas[area];
	size_t len = 0U;
	int rc = -EIO;

	take();
	(void)memset(&a->work, 0, sizeof(a->work));
	(void)memset(&a->times, 0, sizeof(a->times));
	if (flash != NULL) {
		rc = cfg_store_start(&a->store, flash, &a->work.slot[CFG_HEAD], &len);
	}
	a->work.len = cfg_records_check(&a->work.slot[CFG_HEAD], len);
	a->work.saved = (rc == 0) && (a->work.len == len);
	(void)memcpy(a->payload, &a->work.slot[CFG_HEAD], a->work.len);
	a->len = a->work.len;
	a->change = 0U;
	a->saved_change = 0U;
	a->wipe_wanted = false;
	a->room = (flash != NULL) && cfg_store_room(&a->store);
	if ((rc == 0) || (rc == -ENOENT)) {
		a->state = ST_IDLE;
	} else {
		a->state = (rc == -ENOTEMPTY) ? ST_UNCLEAN : ST_LOCKED;
	}
	give();
	LOG_INF("area %u: %d, number %u, sector %u, %u bytes", (unsigned int)area, rc,
		a->store.sequence, a->store.sector, (unsigned int)len);
	if (a->work.len != len) {
		LOG_WRN("damaged records: %u bytes ignored", (unsigned int)(len - a->work.len));
	}
	if ((flash != NULL) && ((a->store.stuck | a->store.refused) != 0U)) {
		LOG_ERR("sectors with an erase error 0x%02x, a write error 0x%02x", a->store.stuck,
			a->store.refused);
	}
	return rc;
}

uint8_t *cfg_service_slot(void) { return areas[CFG_SETTINGS].work.slot; }

/* ---- any thread ---- */

int cfg_service_get(enum cfg_area area, uint16_t id, void *to, size_t cap)
{
	const struct area *a = &areas[area];
	int rc;

	take();
	rc = cfg_records_get(a->payload, a->len, id, to, cap);
	give();
	return rc;
}

static bool all_same(const struct area *a, const struct cfg_change *c, size_t count)
{
	for (size_t i = 0U; i < count; i++) {
		if (!cfg_records_same(a->payload, a->len, c[i].id, c[i].from, c[i].n)) {
			return false;
		}
	}
	return true;
}

static int set_locked(struct area *a, const struct cfg_change *c, size_t count)
{
	int len;

	if (a->wipe_wanted) {
		return -ESHUTDOWN;
	}
	if ((a->state == ST_LOCKED) || (a->state == ST_UNCLEAN)) {
		return -EROFS;
	}
	if (all_same(a, c, count)) {
		a->change += (a->state == ST_FAILED) ? 1U : 0U; /* try to save again */
		return 0;
	}
	if (!a->room) {
		return -EAGAIN;
	}
	len = cfg_records_set_all(a->payload, a->len, c, count);
	if (len < 0) {
		return len;
	}
	a->len = (size_t)len;
	a->change++;
	return 0;
}

int cfg_service_set_all(enum cfg_area area, const struct cfg_change *c, size_t count)
{
	int rc;

	take();
	rc = set_locked(&areas[area], c, count);
	give();
	return rc;
}

int cfg_service_set(enum cfg_area area, uint16_t id, const void *from, size_t n)
{
	const struct cfg_change c = {.id = id, .from = from, .n = n};

	return cfg_service_set_all(area, &c, 1U);
}

int cfg_service_wipe(enum cfg_area area)
{
	struct area *a = &areas[area];
	int rc = -EROFS;

	take();
	if ((a->state != ST_LOCKED) && (a->state != ST_UNCLEAN)) {
		(void)memset(a->payload, 0, sizeof(a->payload));
		a->len = 0U;
		a->wipe_wanted = true;
		rc = 0;
	}
	give();
	return rc;
}

static enum cfg_service_state state_locked(const struct area *a)
{
	switch (a->state) {
	case ST_LOCKED:
		return CFG_LOCKED;
	case ST_UNCLEAN:
		return CFG_UNCLEAN;
	case ST_WIPED:
		return CFG_WIPED;
	case ST_FAILED:
		/* a wipe or a change that no step has seen is not a failure */
		return ((a->wipe_wanted && !a->work.wipe) || (a->change != a->times.seen))
			   ? CFG_PENDING
			   : CFG_FAILED;
	case ST_IDLE:
		if (!a->wipe_wanted && (a->change == a->saved_change)) {
			return a->room ? CFG_SAVED : CFG_FULL;
		}
		return CFG_PENDING;
	default:
		return CFG_PENDING;
	}
}

enum cfg_service_state cfg_service_state(enum cfg_area area)
{
	enum cfg_service_state now;

	take();
	now = state_locked(&areas[area]);
	give();
	return now;
}

/* ---- the main loop, under the lock ---- */

static void begin(struct area *a, bool wipe)
{
	int rc;

	a->work.wipe = wipe;
	a->work.saved = false;
	a->work.len = a->len; /* 0 for a wipe */
	a->work.from = a->change;
	a->work.done = 0U;
	(void)memset(a->work.slot, 0, sizeof(a->work.slot));
	(void)memcpy(&a->work.slot[CFG_HEAD], a->payload, a->len);
	rc = cfg_store_begin(&a->store, a->work.slot, a->work.len, wipe, &a->work.offset,
			     &a->work.size);
	a->room = cfg_store_room(&a->store);
	a->state = (rc == 0) ? ST_WRITE : ST_FAILED;
	if (rc != 0) {
		LOG_ERR("no place: %d", rc);
	}
}

static bool unchanged(const struct area *a)
{
	return a->work.saved && (a->work.len == a->len) &&
	       (memcmp(&a->work.slot[CFG_HEAD], a->payload, a->len) == 0);
}

static void idle(struct area *a, uint32_t now_ms)
{
	if (a->wipe_wanted) {
		begin(a, true);
		return;
	}
	if (!a->times.open || (!a->times.now && ((now_ms - a->times.last_ms) < QUIET_MS) &&
			       ((now_ms - a->times.first_ms) < LATEST_MS))) {
		return;
	}
	a->times.now = false;
	if (unchanged(a)) {
		a->saved_change = a->change;
		a->times.open = false;
	} else {
		begin(a, false);
	}
}

/* The time of a change is that of the first step that sees it. */
static void watch(struct area *a, uint32_t now_ms)
{
	if (a->times.seen != a->change) {
		a->times.seen = a->change;
		a->times.last_ms = now_ms;
		a->times.first_ms = a->times.open ? a->times.first_ms : now_ms;
		a->times.open = true;
	}
}

/* Everything that needs no flash. */
static void step_locked(struct area *a, uint32_t now_ms)
{
	bool changed = a->times.seen != a->change;

	watch(a, now_ms);
	if (a->wipe_wanted && !a->work.wipe && (a->state != ST_IDLE)) {
		if ((a->state != ST_RETRY) && (a->state != ST_FAILED)) {
			cfg_store_failed(&a->store); /* the slot is not complete */
			a->room = cfg_store_room(&a->store);
		}
		a->times.attempts = 0U;
		a->state = ST_IDLE;
		return;
	}
	if (a->state == ST_IDLE) {
		idle(a, now_ms);
	} else if (a->state == ST_RETRY) {
		if ((now_ms - a->times.retry_ms) >= RETRY_MS) {
			a->times.now = true;
			a->state = ST_IDLE;
		}
	} else if ((a->state == ST_FAILED) && !a->work.wipe && changed) {
		a->times.attempts = 0U;
		a->state = ST_IDLE;
	} else {
		/* the flash is next, or nothing until the next start */
	}
}

/* ---- the main loop, without the lock: at most one write ---- */

static int write_part(const struct area *a, size_t from, size_t n)
{
	return a->store.flash->write(a->store.flash->user, a->work.offset + (uint32_t)from,
				     &a->work.slot[from], n);
}

static int check_part(const struct area *a, size_t from, size_t n)
{
	uint8_t back[CHECK_PIECE];
	int rc =
	    a->store.flash->read(a->store.flash->user, a->work.offset + (uint32_t)from, back, n);

	return ((rc == 0) && (memcmp(back, &a->work.slot[from], n) != 0)) ? -EIO : rc;
}

/* The next state, or a negative errno. Rule 11: the last part only after the check. */
static int flash_step(struct area *a)
{
	size_t last = a->work.size - CFG_ALIGN;
	size_t rest = last - a->work.done;
	size_t n;
	int rc;

	if (a->state == ST_CLOSE) {
		rc = write_part(a, last, CFG_ALIGN);
		rc = (rc == 0) ? check_part(a, last, CFG_ALIGN) : rc;
		return (rc == 0) ? (a->work.wipe ? (int)ST_WIPED : (int)ST_IDLE) : rc;
	}
	if (a->state == ST_CHECK) {
		n = MIN(rest, CHECK_PIECE);
		rc = check_part(a, a->work.done, n);
	} else {
		/* the first part alone (plan 33, section 4.2) */
		n = (a->work.done == 0U) ? CFG_ALIGN : MIN(rest, CFG_PIECE);
		rc = write_part(a, a->work.done, n);
	}
	if (rc != 0) {
		return rc;
	}
	a->work.done += n;
	if (a->work.done < last) {
		return (int)a->state;
	}
	a->work.done = 0U;
	return (a->state == ST_WRITE) ? (int)ST_CHECK : (int)ST_CLOSE;
}

static void finish_locked(struct area *a, int rc, uint32_t now_ms)
{
	if (rc < 0) {
		cfg_store_failed(&a->store);
		a->room = cfg_store_room(&a->store);
		a->times.attempts++;
		a->times.retry_ms = now_ms;
		a->state =
		    (!a->work.wipe && (a->times.attempts >= ATTEMPTS_MAX)) ? ST_FAILED : ST_RETRY;
		LOG_ERR("area %u: number %u not saved: %d", (unsigned int)(a - areas),
			a->store.sequence, rc);
		return;
	}
	if (a->state == ST_CLOSE) {
		a->times.attempts = 0U;
		a->work.saved = !a->work.wipe;
		a->saved_change = a->work.from;
		a->times.open = a->times.seen != a->work.from; /* a change during the save */
		a->times.first_ms = a->times.last_ms;
		LOG_INF("area %u: %s number %u at 0x%04x", (unsigned int)(a - areas),
			a->work.wipe ? "wipe" : "save", a->store.sequence,
			(unsigned int)a->work.offset);
		if (!a->room) {
			LOG_WRN("no room for more settings before the next start");
		}
	}
	a->state = (enum step_state)rc;
}

static bool needs_flash(const struct area *a)
{
	return (a->state == ST_WRITE) || (a->state == ST_CHECK) || (a->state == ST_CLOSE);
}

/* All areas see the time in each pass. Only one of them uses the flash, in turn (SW-024). */
void cfg_service_step(uint32_t now_ms)
{
	static uint32_t turn;
	struct area *next = NULL;
	int rc;

	take();
	for (uint32_t i = 0U; i < (uint32_t)CFG_AREAS; i++) {
		uint32_t at = (turn + i) % (uint32_t)CFG_AREAS;

		step_locked(&areas[at], now_ms);
		if ((next == NULL) && needs_flash(&areas[at])) {
			next = &areas[at];
		}
	}
	turn = (next == NULL) ? turn : ((uint32_t)(next - areas) + 1U);
	give();
	if (next == NULL) {
		return;
	}
	rc = flash_step(next); /* only the main loop writes `state` */
	take();
	finish_locked(next, rc, now_ms);
	give();
}
