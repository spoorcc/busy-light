/* SPDX-License-Identifier: Apache-2.0 */
/* Fakes of the hardware seam power_cap_hw.h (link-time replacement of power_cap_hw.c). */
#ifndef FAKES_H
#define FAKES_H

#include <stdbool.h>
#include <stdint.h>

#include "power_cap.h"

enum hw_call {
	HW_CALL_RESET_CAUSE = 1,
	HW_CALL_STORE_READ,
	HW_CALL_WDT_START,
	HW_CALL_STORE_WRITE,
	HW_CALL_WDT_FEED,
};

#define HW_ORDER_MAX 32U

struct hw_fake {
	/* inputs of the test */
	enum power_reset_cause cause;
	struct power_cap_store retained;
	int wdt_start_rc;
	/* records */
	uint32_t order[HW_ORDER_MAX];
	uint32_t n_order;
	uint32_t reset_cause_calls;
	uint32_t store_reads;
	uint32_t store_writes;
	uint32_t wdt_starts;
	uint32_t wdt_feeds;
	uint32_t wdt_feeds_in_isr;
	bool inputs_valid_at_reset_cause;
	bool inputs_valid_at_store_read;
	bool inputs_valid_at_wdt_start;
	struct power_cap_store last_written;
};

extern struct hw_fake hw_fake;

void hw_fake_reset(void);

#endif /* FAKES_H */
