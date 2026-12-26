/* SPDX-License-Identifier: Apache-2.0 */
/* See event_log.h. */
#include "event_log.h"

#include <zephyr/kernel.h>

static struct k_spinlock lock;
static struct event all[EVENT_LOG_MAX];
static size_t count;
static size_t newest; /* valid when count is not 0 */

/* Someone without the password can cause these. */
static bool by_stranger(uint8_t kind)
{
	return (kind == (uint8_t)EV_LOGIN_WRONG) || (kind == (uint8_t)EV_LOGIN_WAIT) ||
	       (kind == (uint8_t)EV_JOINED) || (kind == (uint8_t)EV_LOST);
}

static struct event *back(size_t i) { return &all[((newest + EVENT_LOG_MAX) - i) % EVENT_LOG_MAX]; }

/* The entry of this kind that takes the event, as a number back from the newest. count: none. */
static size_t find(uint8_t kind)
{
	size_t i = 0U;

	while ((i < count) && (back(i)->kind != kind) && by_stranger(kind) &&
	       by_stranger(back(i)->kind)) {
		i++;
	}
	return ((i < count) && (back(i)->kind == kind)) ? i : count;
}

void event_log_add(enum event_kind kind)
{
	uint32_t now_s = (uint32_t)(k_uptime_get() / MSEC_PER_SEC);
	k_spinlock_key_t key = k_spin_lock(&lock);

	size_t at = find((uint8_t)kind);

	if (at < count) {
		struct event e = *back(at);

		for (; at > 0U; at--) { /* the list stays in the order of time */
			*back(at) = *back(at - 1U);
		}
		e.at_s = now_s;
		e.count = MIN(e.count, UINT16_MAX - 1U) + 1U;
		all[newest] = e;
	} else {
		newest = (count == 0U) ? 0U : ((newest + 1U) % EVENT_LOG_MAX);
		count = MIN(count + 1U, EVENT_LOG_MAX);
		all[newest] = (struct event){.at_s = now_s, .count = 1U, .kind = (uint8_t)kind};
	}
	k_spin_unlock(&lock, key);
}

size_t event_log_read(struct event *to, size_t cap)
{
	k_spinlock_key_t key = k_spin_lock(&lock);
	size_t n = MIN(cap, count);

	for (size_t i = 0U; i < n; i++) {
		to[i] = *back(i);
	}
	k_spin_unlock(&lock, key);
	return n;
}
