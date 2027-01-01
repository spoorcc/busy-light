/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Target implementation of the hardware seam (plan 13 S2, SW-007, SW-010): reset cause through
 * hwinfo, retained store in .rtc_noinit, hardware watchdog through the watchdog0 alias.
 * The glue test replaces this file with fakes; what it cannot show (retention over a brown-out and
 * over a power-on reset, the real watchdog reset, the cause mapping on a real chip) is a bench
 * step of TC-107 and TC-110 and is not run.
 */
#include "power_cap_hw.h"

#include <zephyr/device.h>
#include <zephyr/drivers/hwinfo.h>
#include <zephyr/drivers/watchdog.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

LOG_MODULE_REGISTER(power_cap_hw, LOG_LEVEL_INF);

/*
 * The retained store: on the ESP32-C3 and ESP32-C6 a variable in the .rtc_noinit section of the linker
 * script (zephyr/soc/espressif/<chip>/default.ld, read, not run); on other boards an ordinary variable,
 * so retention over a reset is never a host result.
 */
#if defined(CONFIG_SOC_SERIES_ESP32C3) || defined(CONFIG_SOC_SERIES_ESP32C6)
#define POWER_CAP_RETAINED __attribute__((section(".rtc_noinit")))
#else
#define POWER_CAP_RETAINED
#endif

static struct power_cap_store retained POWER_CAP_RETAINED;

static uint32_t rd(const uint32_t *p)
{
	return *(const volatile uint32_t *)p;
}

static void wr(uint32_t *p, uint32_t v)
{
	*(volatile uint32_t *)p = v;
}

enum power_reset_cause power_cap_hw_reset_cause(void)
{
	uint32_t cause = 0U;
	enum power_reset_cause result = POWER_RESET_OTHER;

	if (hwinfo_get_reset_cause(&cause) != 0) {
		return POWER_RESET_OTHER;
	}
	(void)hwinfo_clear_reset_cause();
	if ((cause & RESET_BROWNOUT) != 0U) {
		result = POWER_RESET_BROWNOUT;
	} else if ((cause & RESET_WATCHDOG) != 0U) {
		result = POWER_RESET_WATCHDOG;
	} else if ((cause & RESET_POR) != 0U) {
		result = POWER_RESET_POWER_ON;
	} else {
		/* pin, software, panic and the rest are not SW-007 events */
	}
	return result;
}

void power_cap_hw_store_read(struct power_cap_store *out)
{
	out->magic = rd(&retained.magic);
	out->magic_inv = rd(&retained.magic_inv);
	out->event_count = rd(&retained.event_count);
	out->window_elapsed_s = rd(&retained.window_elapsed_s);
	out->backoff_remaining_s = rd(&retained.backoff_remaining_s);
	out->shed_seq = rd(&retained.shed_seq);
	out->shed_counted = rd(&retained.shed_counted);
	out->locked = rd(&retained.locked);
	out->supply_flag = rd(&retained.supply_flag);
}

void power_cap_hw_store_write(const struct power_cap_store *s)
{
	/* Invalidate first and validate last: a reset in between leaves a store that does not match. */
	wr(&retained.magic, 0U);
	wr(&retained.event_count, rd(&s->event_count));
	wr(&retained.window_elapsed_s, rd(&s->window_elapsed_s));
	wr(&retained.backoff_remaining_s, rd(&s->backoff_remaining_s));
	wr(&retained.shed_seq, rd(&s->shed_seq));
	wr(&retained.shed_counted, rd(&s->shed_counted));
	wr(&retained.locked, rd(&s->locked));
	wr(&retained.supply_flag, rd(&s->supply_flag));
	wr(&retained.magic_inv, rd(&s->magic_inv));
	wr(&retained.magic, rd(&s->magic));
}

#if DT_HAS_ALIAS(watchdog0)

static const struct device *const wdt = DEVICE_DT_GET(DT_ALIAS(watchdog0));
static int wdt_channel = -1;

/*
 * The driver of the ESP32 waits this time twice: first for its interrupt, which does nothing here, and
 * then for the reset. On a board the reset came 16 s after a hang, with 8 s here (TC-110).
 */
#define WDT_STAGES 2U

#if defined(CONFIG_BOOTLOADER_MCUBOOT) &&                                                          \
	(defined(CONFIG_SOC_SERIES_ESP32C3) || defined(CONFIG_SOC_SERIES_ESP32C6))
#define BOOTLOADER_WDT 1
#include <hal/wdt_hal.h>

/* The bootloader starts the watchdog of the RTC (sw/app/bootloader/watchdog.c). Nobody feeds it here. */
static void bootloader_wdt_stop(void)
{
	wdt_hal_context_t rtc = RWDT_HAL_CONTEXT_DEFAULT();

	wdt_hal_write_protect_disable(&rtc);
	wdt_hal_disable(&rtc);
	wdt_hal_write_protect_enable(&rtc);
}
#endif

int power_cap_hw_wdt_start(void)
{
	struct wdt_timeout_cfg wc = {
		.window = {.min = 0U, .max = CONFIG_LUMNAL_WDT_TIMEOUT_MS / WDT_STAGES},
		.callback = NULL,
		.flags = WDT_FLAG_RESET_SOC,
	};
	int rc;

	if (!device_is_ready(wdt)) {
		return -ENODEV;
	}
	wdt_channel = wdt_install_timeout(wdt, &wc);
	if (wdt_channel < 0) {
		return wdt_channel;
	}
	rc = wdt_setup(wdt, WDT_OPT_PAUSE_HALTED_BY_DBG);
#ifdef BOOTLOADER_WDT
	if (rc == 0) {
		bootloader_wdt_stop();
	}
#endif
	return rc;
}

void power_cap_hw_wdt_feed(void)
{
	if (wdt_channel >= 0) {
		(void)wdt_feed(wdt, wdt_channel);
	}
}

#else

/* Only native_sim has no watchdog node (plan 13 section 4, host build of the app). */
BUILD_ASSERT(IS_ENABLED(CONFIG_BOARD_NATIVE_SIM),
	     "a board without the watchdog0 alias is only allowed for native_sim (SW-010)");

static uint32_t feed_count;

int power_cap_hw_wdt_start(void)
{
	LOG_WRN("no watchdog0 on this board: the feed is a counted no-op (native_sim only)");
	return 0;
}

void power_cap_hw_wdt_feed(void)
{
	if (feed_count < UINT32_MAX) {
		feed_count++;
	}
}

#endif
