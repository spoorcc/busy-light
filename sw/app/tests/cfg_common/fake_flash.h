/* SPDX-License-Identifier: Apache-2.0 */
/*
 * A flash in RAM for the settings suites (TC-371, TC-373). A write clears bits only. The power goes
 * at a chosen unit of work (one unit for each byte of a write, FAKE_ERASE_UNITS for an erase); then
 * the byte or the sector is damaged in part, and each later call fails.
 */
#ifndef FAKE_FLASH_H
#define FAKE_FLASH_H

#include <stdbool.h>
#include <stdint.h>

#include "cfg/cfg_store.h"

#define FAKE_SIZE (CFG_SECTORS * CFG_SECTOR_SIZE)
#define FAKE_ERASE_UNITS 64U
#define FAKE_NEVER UINT32_MAX

struct fake_flash {
	struct cfg_flash api;
	uint8_t mem[FAKE_SIZE];
	uint8_t weak[FAKE_SIZE]; /* bits that a cut left between 0 and 1: random at each start */
	bool weak_bits;
	uint32_t work;	 /* units done since fake_power_on */
	uint32_t cut_at; /* the power goes in this unit */
	bool off;
	uint32_t calls;	      /* of all kinds, since fake_power_on */
	uint32_t fail_call;   /* from this call on, */
	uint32_t fail_count;  /* so many calls give an error */
	uint8_t bad_read;     /* one bit for each sector: each read fails */
	uint8_t bad_erase;    /* the erase gives an error and changes nothing */
	uint8_t silent_erase; /* the erase gives 0 and changes nothing */
	bool bad_write;	      /* each write gives an error and changes nothing */
	bool silent_write;    /* each write gives 0 and changes nothing */
	uint32_t drop_at;     /* a write to this byte changes nothing */
	uint32_t flip_at;     /* a read of this byte gives a wrong bit, */
	uint32_t flip_after;  /* but not in the first flip_after reads of it */
	uint32_t flip_count;  /* and only in so many reads */
	uint32_t reads_of_flip;
	uint32_t erases;
	uint32_t writes;
	bool misuse; /* outside the area, not aligned, or a byte that is not blank */
	uint32_t seed;
};

void fake_init(struct fake_flash *f, uint32_t seed); /* blank */
void fake_power_on(struct fake_flash *f);	     /* no faults, counters 0 */
uint32_t fake_random(struct fake_flash *f);

#endif /* FAKE_FLASH_H */
