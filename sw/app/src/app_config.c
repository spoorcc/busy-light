/* SPDX-License-Identifier: Apache-2.0 */
/* Kconfig to configuration structures. The values are compile-time constants of the image. */
#include "app_config.h"

#include <zephyr/kernel.h>

void app_power_cap_config(struct power_cap_config *cfg)
{
	*cfg = (struct power_cap_config){
		.read_period_ms = CONFIG_BUSY_LIGHT_READ_PERIOD_MS,
		.stable_reads = CONFIG_BUSY_LIGHT_STABLE_READS,
		.reaction_ms = CONFIG_BUSY_LIGHT_REACTION_MS,
		.latch_ms = CONFIG_BUSY_LIGHT_LATCH_MS,
		.frame_ms = CONFIG_BUSY_LIGHT_FRAME_MS,
		.backoff_s = CONFIG_BUSY_LIGHT_BACKOFF_S,
		.event_max = CONFIG_BUSY_LIGHT_EVENT_MAX,
		.event_window_s = CONFIG_BUSY_LIGHT_EVENT_WINDOW_S,
		.budget_ua = {[POWER_LEVEL_DEFAULT] = CONFIG_BUSY_LIGHT_BUDGET_DEFAULT_UA,
			      [POWER_LEVEL_HIGH_LOCKED] = CONFIG_BUSY_LIGHT_BUDGET_HIGH_LOCKED_UA,
			      [POWER_LEVEL_HIGH] = CONFIG_BUSY_LIGHT_BUDGET_HIGH_UA},
		.high_unlocked = IS_ENABLED(CONFIG_BUSY_LIGHT_HIGH_UNLOCKED),
	};
}

void app_led_out_config(struct led_out_config *cfg)
{
	*cfg = (struct led_out_config){
		.i_ch_ua = {CONFIG_BUSY_LIGHT_LED_I_CH_UA_R, CONFIG_BUSY_LIGHT_LED_I_CH_UA_G,
			    CONFIG_BUSY_LIGHT_LED_I_CH_UA_B},
		.i_dark_ua = CONFIG_BUSY_LIGHT_LED_I_DARK_UA,
		.n_led = CONFIG_BUSY_LIGHT_LED_COUNT,
	};
}
