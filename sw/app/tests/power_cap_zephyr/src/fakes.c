/* SPDX-License-Identifier: Apache-2.0 */
#include "fakes.h"

#include <string.h>

#include <zephyr/kernel.h>

#include "power_cap_hw.h"
#include "power_cap_zephyr.h"

struct hw_fake hw_fake;

void hw_fake_reset(void)
{
	(void)memset(&hw_fake, 0, sizeof(hw_fake));
	hw_fake.cause = POWER_RESET_POWER_ON;
	power_cap_store_clear(&hw_fake.retained);
}

static void note(enum hw_call c)
{
	if (hw_fake.n_order < HW_ORDER_MAX) {
		hw_fake.order[hw_fake.n_order++] = (uint32_t)c;
	}
}

static bool inputs_valid_now(void)
{
	return power_cap_zephyr_ctx()->inputs_valid;
}

enum power_reset_cause power_cap_hw_reset_cause(void)
{
	note(HW_CALL_RESET_CAUSE);
	hw_fake.reset_cause_calls++;
	hw_fake.inputs_valid_at_reset_cause = inputs_valid_now();
	return hw_fake.cause;
}

void power_cap_hw_store_read(struct power_cap_store *out)
{
	note(HW_CALL_STORE_READ);
	hw_fake.store_reads++;
	hw_fake.inputs_valid_at_store_read = inputs_valid_now();
	*out = hw_fake.retained;
}

void power_cap_hw_store_write(const struct power_cap_store *s)
{
	note(HW_CALL_STORE_WRITE);
	hw_fake.store_writes++;
	hw_fake.last_written = *s;
	hw_fake.retained = *s;
}

int power_cap_hw_wdt_start(void)
{
	note(HW_CALL_WDT_START);
	hw_fake.wdt_starts++;
	hw_fake.inputs_valid_at_wdt_start = inputs_valid_now();
	return hw_fake.wdt_start_rc;
}

void power_cap_hw_wdt_feed(void)
{
	note(HW_CALL_WDT_FEED);
	hw_fake.wdt_feeds++;
	if (k_is_in_isr()) {
		hw_fake.wdt_feeds_in_isr++;
	}
}
