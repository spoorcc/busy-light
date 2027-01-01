/* SPDX-License-Identifier: Apache-2.0 */
/*
 * See restart_hw.h. What no test on a PC can show is that the RAM of the chip keeps the values:
 * docs/verification/wifi-board-procedure.md.
 */
#include "restart_hw.h"

#include <zephyr/logging/log_ctrl.h>
#include <zephyr/sys/reboot.h>

#define RESET_MARK 0x5E500000U
#define PAUSE_MARK 0xA5A50000U
#define WEAK_WORD 0x3C3C0001U
#define VALUE 0x0000FFFFU

void restart_hw_now(void)
{
	log_panic(); /* writes the lines that wait */
	sys_reboot(SYS_REBOOT_WARM);
}

#if defined(CONFIG_LUMNAL_SIM_PANEL)
/* The program starts itself again; the environment survives that. */
#include <nsi_host_trampolines.h>
#include <stdio.h>
#include <stdlib.h>

static const char *const names[] = {"LUMNAL_RESET", "LUMNAL_PAUSE", "LUMNAL_WEAK_SOURCE"};

static void put_word(uint32_t i, uint32_t word)
{
	char text[12];

	(void)snprintf(text, sizeof(text), "%u", word);
	(void)nsi_host_setenv(names[i], text, 1);
}

static uint32_t get_word(uint32_t i)
{
	const char *text = nsi_host_getenv(names[i]);

	return (text != NULL) ? (uint32_t)strtoul(text, NULL, 10) : 0U;
}
#else
#if defined(CONFIG_SOC_SERIES_ESP32C3) || defined(CONFIG_SOC_SERIES_ESP32C6)
#define RETAINED __attribute__((section(".rtc_noinit"))) /* as in power_cap_hw.c */
#else
#define RETAINED
#endif

static volatile uint32_t words[3][2] RETAINED; /* the word and its inverse */

static void put_word(uint32_t i, uint32_t word)
{
	words[i][1] = 0U; /* a restart between the two writes gives no value */
	words[i][0] = word;
	words[i][1] = ~word;
}

static uint32_t get_word(uint32_t i)
{
	uint32_t word = words[i][0];
	uint32_t inverse = words[i][1];

	return (word == ~inverse) ? word : 0U;
}
#endif

void restart_hw_set_reset(enum reset_kind kind) { put_word(0U, RESET_MARK | (uint32_t)kind); }

enum reset_kind restart_hw_reset(void)
{
	uint32_t word = get_word(0U);

	if (word == (RESET_MARK | (uint32_t)RESET_SETUP)) {
		return RESET_SETUP;
	}
	return (word == (RESET_MARK | (uint32_t)RESET_FACTORY)) ? RESET_FACTORY : RESET_NONE;
}

void restart_hw_set_pause_s(uint32_t seconds) { put_word(1U, PAUSE_MARK | (seconds & VALUE)); }

uint32_t restart_hw_pause_s(void)
{
	uint32_t word = get_word(1U);

	return ((word & ~VALUE) == PAUSE_MARK) ? (word & VALUE) : 0U;
}

void restart_hw_set_weak_source(bool weak) { put_word(2U, weak ? WEAK_WORD : 0U); }

bool restart_hw_weak_source(void) { return get_word(2U) == WEAK_WORD; }
