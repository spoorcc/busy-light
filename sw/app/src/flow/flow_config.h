/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Limits of the flow modules (plan 30, SW-012, SW-015). Kconfig gives the values in the firmware;
 * the fallbacks are the same values for a host compile without Kconfig.
 */
#ifndef LUMNAL_FLOW_CONFIG_H
#define LUMNAL_FLOW_CONFIG_H

#ifndef CONFIG_LUMNAL_FLOW_NODES_MAX
#define CONFIG_LUMNAL_FLOW_NODES_MAX 64
#endif
#ifndef CONFIG_LUMNAL_FLOW_WIRES_MAX
#define CONFIG_LUMNAL_FLOW_WIRES_MAX 128
#endif
#ifndef CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX
#define CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX 4
#endif
#ifndef CONFIG_LUMNAL_FLOW_POOL_MAX
#define CONFIG_LUMNAL_FLOW_POOL_MAX 2048
#endif
#ifndef CONFIG_LUMNAL_FLOW_ARENA_MAX
#define CONFIG_LUMNAL_FLOW_ARENA_MAX 6144
#endif
#ifndef CONFIG_LUMNAL_FLOW_FX_MAX
#define CONFIG_LUMNAL_FLOW_FX_MAX 16
#endif
#ifndef CONFIG_LUMNAL_FLOW_POLL_MAX
#define CONFIG_LUMNAL_FLOW_POLL_MAX 4
#endif
#ifndef CONFIG_LUMNAL_FLOW_MANUAL_MAX
#define CONFIG_LUMNAL_FLOW_MANUAL_MAX 4
#endif
#ifndef CONFIG_LUMNAL_FLOW_QUEUE
#define CONFIG_LUMNAL_FLOW_QUEUE 16
#endif
#ifndef CONFIG_LUMNAL_FLOW_EVENT_BUDGET_US
#define CONFIG_LUMNAL_FLOW_EVENT_BUDGET_US 2000
#endif
#ifndef CONFIG_LUMNAL_FLOW_TICK_BUDGET_US
#define CONFIG_LUMNAL_FLOW_TICK_BUDGET_US 5000
#endif
#ifndef CONFIG_LUMNAL_FLOW_RAM_MAX
#define CONFIG_LUMNAL_FLOW_RAM_MAX 24576
#endif

/* The flash limit (SYS-057, annex section 10; docs/verification/reports/analysis-flash-limit.md).
 * No Kconfig option on purpose: a build must not weaken it. */
#define FLOW_FLASH_CHANGES 6U /* 3 flashes */
#define FLOW_FLASH_WINDOW_MS 1000U
#define FLOW_FLASH_PERIOD_MIN_MS 360 /* the shortest blink and pulse, for a tick of 20 ms */
#define FLOW_FLASH_FLOOR 66U	     /* 0.1 % of full linear light, 65535 */

#define FLOW_TICK_MS 20U
#define FLOW_LEDS 36U	   /* SYS-001: the ring, then the centre */
#define FLOW_RING_LEDS 32U /* arc_a, then arc_b */

/* Values of the format itself (annex sections 1, 3 and 8). */
#define FLOW_FILE_MAX 16384U /* bytes of the text form */
#define FLOW_DEPTH_MAX 8U
#define FLOW_STATES_MAX 8U
#define FLOW_ROWS_MAX 16U
#define FLOW_STOPS_MIN 2U
#define FLOW_STOPS_MAX 4U
#define FLOW_ID_MAX 16U
#define FLOW_NAME_MAX 32U
#define FLOW_DESCR_MAX 128U
#define FLOW_VERSION_MAX 16U
#define FLOW_TEXT_MAX 32U
#define FLOW_URL_MAX 128U
#define FLOW_POINTER_MAX 64U
#define FLOW_POINTER_DEPTH_MAX 8U
#define FLOW_IN_MAX 3U
#define FLOW_OUT_MAX 5U
#define FLOW_TIME_MAX_MS 3600000

/* The stored form has one-byte node and wire indices, and 0xFF is "unwired". */
_Static_assert((CONFIG_LUMNAL_FLOW_NODES_MAX >= 1) && (CONFIG_LUMNAL_FLOW_NODES_MAX <= 254),
	       "node index");
_Static_assert((CONFIG_LUMNAL_FLOW_WIRES_MAX >= 1) && (CONFIG_LUMNAL_FLOW_WIRES_MAX <= 254),
	       "wire index");
_Static_assert((CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX >= 1) &&
		   (CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX <= 8),
	       "one fault bit per flow");
_Static_assert((CONFIG_LUMNAL_FLOW_ARENA_MAX % 4) == 0, "the arena holds 32-bit words");

#endif /* LUMNAL_FLOW_CONFIG_H */
