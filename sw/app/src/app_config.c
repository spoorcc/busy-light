/* SPDX-License-Identifier: Apache-2.0 */
/* Kconfig to configuration structures. The values are compile-time constants of the image. */
#include "app_config.h"

#include <zephyr/kernel.h>

void app_power_cap_config(struct power_cap_config *cfg)
{
	*cfg = (struct power_cap_config){
	    .read_period_ms = CONFIG_LUMNAL_READ_PERIOD_MS,
	    .stable_reads = CONFIG_LUMNAL_STABLE_READS,
	    .reaction_ms = CONFIG_LUMNAL_REACTION_MS,
	    .latch_ms = CONFIG_LUMNAL_LATCH_MS,
	    .frame_ms = CONFIG_LUMNAL_FRAME_MS,
	    .backoff_s = CONFIG_LUMNAL_BACKOFF_S,
	    .event_max = CONFIG_LUMNAL_EVENT_MAX,
	    .event_window_s = CONFIG_LUMNAL_EVENT_WINDOW_S,
	    .budget_ua = {[POWER_LEVEL_DEFAULT] = CONFIG_LUMNAL_BUDGET_DEFAULT_UA,
			  [POWER_LEVEL_HIGH_LOCKED] = CONFIG_LUMNAL_BUDGET_HIGH_LOCKED_UA,
			  [POWER_LEVEL_HIGH] = CONFIG_LUMNAL_BUDGET_HIGH_UA},
	    .high_unlocked = IS_ENABLED(CONFIG_LUMNAL_HIGH_UNLOCKED),
	    .radio_limit = IS_ENABLED(CONFIG_LUMNAL_RADIO_LIMIT),
	    .weak_ms = CONFIG_LUMNAL_WEAK_SOURCE_MS,
	};
}

void app_led_out_config(struct led_out_config *cfg)
{
	*cfg = (struct led_out_config){
	    .i_ch_ua = {CONFIG_LUMNAL_LED_I_CH_UA_R, CONFIG_LUMNAL_LED_I_CH_UA_G,
			CONFIG_LUMNAL_LED_I_CH_UA_B},
	    .i_dark_ua = CONFIG_LUMNAL_LED_I_DARK_UA,
	    .n_led = CONFIG_LUMNAL_LED_COUNT,
	};
}
