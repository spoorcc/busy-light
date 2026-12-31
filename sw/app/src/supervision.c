/* SPDX-License-Identifier: Apache-2.0 */
/* See supervision.h. */
#include "supervision.h"

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/atomic.h>

#include "restart_hw.h"

LOG_MODULE_REGISTER(supervision, LOG_LEVEL_INF);

static atomic_t seen[SV_COUNT];	      /* the count of the calls; 0: the thread did not start */
static atomic_val_t before[SV_COUNT]; /* only the main loop */
static uint32_t since_ms[SV_COUNT];
static uint32_t second_ms;

void supervision_alive(enum supervised who) { (void)atomic_inc(&seen[who]); }

/* The time to the next permitted restart goes on after a restart. A power-on clears it. */
static void count_seconds(uint32_t now_ms)
{
	uint32_t left = restart_hw_pause_s();

	if ((now_ms - second_ms) >= MSEC_PER_SEC) {
		second_ms = now_ms;
		if (left > 0U) {
			restart_hw_set_pause_s(left - 1U);
		}
	}
}

bool supervision_step(uint32_t now_ms)
{
	count_seconds(now_ms);
	for (uint32_t i = 0U; i < (uint32_t)SV_COUNT; i++) {
		atomic_val_t now = atomic_get(&seen[i]);

		if ((now != before[i]) || (now == 0)) {
			before[i] = now;
			since_ms[i] = now_ms;
		} else if ((now_ms - since_ms[i]) >= SUPERVISION_LIMIT_MS) {
			since_ms[i] = now_ms; /* one line in the log each minute */
			LOG_ERR("network thread %u does not run", (unsigned int)i);
			if (restart_hw_pause_s() == 0U) {
				restart_hw_set_pause_s(SUPERVISION_PAUSE_S);
				return true;
			}
		} else {
			/* it can still come back */
		}
	}
	return false;
}

bool supervision_healthy(uint32_t now_ms, uint32_t max_ms)
{
	for (uint32_t i = 0U; i < (uint32_t)SV_COUNT; i++) {
		if ((before[i] == 0) || ((now_ms - since_ms[i]) >= max_ms)) {
			return false;
		}
	}
	return true;
}
