/* SPDX-License-Identifier: Apache-2.0 */
/* See event_log.h. */
#include "event_log.h"

#include <zephyr/kernel.h>

static struct k_spinlock lock;
static struct event all[EVENT_LOG_MAX];
static size_t count;
static size_t newest; /* valid when count is not 0 */

void event_log_add(enum event_kind kind)
{
	uint32_t now_s = (uint32_t)(k_uptime_get() / MSEC_PER_SEC);
	k_spinlock_key_t key = k_spin_lock(&lock);

	if ((count > 0U) && (all[newest].kind == (uint8_t)kind)) {
		all[newest].at_s = now_s;
		all[newest].count = MIN(all[newest].count, UINT16_MAX - 1U) + 1U;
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
		to[i] = all[((newest + EVENT_LOG_MAX) - i) % EVENT_LOG_MAX];
	}
	k_spin_unlock(&lock, key);
	return n;
}
