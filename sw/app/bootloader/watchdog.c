/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The watchdog of the bootloader (SYS-029, SW-004, plan 40 section 4.4). A new firmware that hangs before it
 * starts its own watchdog must not stay: the reset lets MCUboot put the old firmware back.
 *
 * It is the watchdog of the RTC. The driver of the other one stops it again at the start of Zephyr, before
 * the drivers of the firmware run. power_cap_hw_wdt_start stops this one when the other one runs.
 * MCUboot has weak functions with these names.
 */
#include <stdint.h>

#include <hal/wdt_hal.h>
#include <soc/rtc.h>

#define TIMEOUT_MS 10000U
#define MS_PER_S   1000U

void mcuboot_watchdog_setup(void);
void mcuboot_watchdog_feed(void);

void mcuboot_watchdog_setup(void)
{
	wdt_hal_context_t rtc = RWDT_HAL_CONTEXT_DEFAULT();
	uint32_t ticks = (uint32_t)((uint64_t)TIMEOUT_MS * rtc_clk_slow_freq_get_hz() / MS_PER_S);

	wdt_hal_init(&rtc, WDT_RWDT, 0, false);
	wdt_hal_write_protect_disable(&rtc);
	wdt_hal_config_stage(&rtc, WDT_STAGE0, ticks, WDT_STAGE_ACTION_RESET_SYSTEM);
	wdt_hal_enable(&rtc);
	wdt_hal_write_protect_enable(&rtc);
}

void mcuboot_watchdog_feed(void)
{
	wdt_hal_context_t rtc = RWDT_HAL_CONTEXT_DEFAULT();

	wdt_hal_write_protect_disable(&rtc);
	wdt_hal_feed(&rtc);
	wdt_hal_write_protect_enable(&rtc);
}
