/* SPDX-License-Identifier: Apache-2.0 */
#include "fake_flash.h"

#include <errno.h>
#include <string.h>

uint32_t fake_random(struct fake_flash *f)
{
	f->seed ^= f->seed << 13;
	f->seed ^= f->seed >> 17;
	f->seed ^= f->seed << 5;
	return f->seed;
}

static bool refused(struct fake_flash *f, uint32_t at, size_t len, uint32_t align)
{
	f->calls++;
	if (((at % align) != 0U) || ((len % align) != 0U) || (len == 0U) || (at > FAKE_SIZE) ||
	    (len > (FAKE_SIZE - at))) {
		f->misuse = true;
		return true;
	}
	return f->off || ((f->fail_call != 0U) && (f->calls >= f->fail_call) &&
			  (f->calls < (f->fail_call + f->fail_count)));
}

/* True: the power goes in this unit. */
static bool cut(struct fake_flash *f)
{
	f->off = (f->work == f->cut_at);
	f->work++;
	return f->off;
}

static int fake_read(void *user, uint32_t at, void *to, size_t len)
{
	struct fake_flash *f = user;

	if (refused(f, at, len, 1U) || ((f->bad_read >> (at / CFG_SECTOR_SIZE)) & 1U) != 0U) {
		return -EIO;
	}
	(void)memcpy(to, &f->mem[at], len);
	if ((f->flip_at >= at) && (f->flip_at < (at + len))) {
		f->reads_of_flip++;
		if ((f->reads_of_flip > f->flip_after) &&
		    ((f->reads_of_flip - f->flip_after) <= f->flip_count)) {
			((uint8_t *)to)[f->flip_at - at] ^= 1U;
		}
	}
	return 0;
}

static int fake_write(void *user, uint32_t at, const void *from, size_t len)
{
	struct fake_flash *f = user;
	const uint8_t *b = from;
	uint8_t whole[CFG_SECTOR_SIZE];

	f->writes++;
	if (refused(f, at, len, 4U) || f->bad_write) {
		return -EIO;
	}
	if (f->silent_write) {
		return 0;
	}
	(void)memcpy(whole, &f->mem[at], len);
	for (size_t i = 0U; i < len; i++) {
		if (f->mem[at + i] != 0xFFU) {
			f->misuse = true;
		}
		if (cut(f)) {
			bool all = f->weak_bits && ((fake_random(f) % 2U) == 0U);

			for (size_t j = all ? 0U : i; j <= (all ? (len - 1U) : i); j++) {
				uint8_t bits = whole[j] & (uint8_t)~b[j];

				f->weak[at + j] |= bits;
				f->mem[at + j] = whole[j] & (uint8_t) ~(bits & fake_random(f));
			}
			return -EIO;
		}
		if ((at + i) == f->drop_at) {
			continue;
		}
		f->mem[at + i] &= b[i];
		f->weak[at + i] &= b[i];
	}
	return 0;
}

static int fake_erase(void *user, uint32_t at, size_t len)
{
	struct fake_flash *f = user;
	uint32_t bit = 1U << (at / CFG_SECTOR_SIZE);

	f->erases++;
	if (refused(f, at, len, CFG_SECTOR_SIZE) || ((f->bad_erase & bit) != 0U)) {
		return -EIO;
	}
	if ((f->silent_erase & bit) != 0U) {
		uint8_t weak = 0U;

		for (size_t i = 0U; i < len; i++) {
			weak |= f->weak[at + i];
		}
		/* After a cut erase, no software can see that this one did nothing: all bits can
		 * read as 1. Plan 33, section 7, names this limit. So here the erase works. */
		if (weak == 0U) {
			return 0;
		}
	}
	for (uint32_t u = 0U; u < FAKE_ERASE_UNITS; u++) {
		if (cut(f)) {
			uint32_t kind = fake_random(f) % 3U;

			/* Only the bits that were 0 change. They are weak, and read as 1 in all,
			 * in a part of the sector, or by chance. */
			for (size_t i = 0U; i < len; i++) {
				uint8_t bits = (uint8_t)~f->mem[at + i];

				f->weak[at + i] |= bits;
				if ((kind == 0U) ||
				    ((kind == 1U) && (i < ((len / FAKE_ERASE_UNITS) * u)))) {
					f->mem[at + i] = 0xFFU;
				} else if (kind == 2U) {
					f->mem[at + i] |= (uint8_t)(bits & fake_random(f));
				} else {
					/* not changed yet */
				}
			}
			return -EIO;
		}
	}
	(void)memset(&f->mem[at], 0xFF, len);
	(void)memset(&f->weak[at], 0, len);
	return 0;
}

void fake_power_on(struct fake_flash *f)
{
	if (f->weak_bits) {
		/* A sector often reads the same in all its weak bits. */
		for (uint32_t s = 0U; s < CFG_SECTORS; s++) {
			uint32_t kind = fake_random(f) % 4U;

			for (uint32_t i = s * CFG_SECTOR_SIZE; i < ((s + 1U) * CFG_SECTOR_SIZE);
			     i++) {
				uint8_t w = f->weak[i];

				if (w == 0U) {
					continue;
				}
				f->mem[i] &= (uint8_t)~w;
				if (kind == 1U) {
					f->mem[i] |= w;
				} else if (kind > 1U) {
					f->mem[i] |= (uint8_t)(w & fake_random(f));
				} else {
					/* all 0 */
				}
			}
		}
	}
	f->work = 0U;
	f->cut_at = FAKE_NEVER;
	f->off = false;
	f->calls = 0U;
	f->fail_call = 0U;
	f->fail_count = 1U;
	f->bad_read = 0U;
	f->bad_erase = 0U;
	f->silent_erase = 0U;
	f->bad_write = false;
	f->silent_write = false;
	f->drop_at = FAKE_NEVER;
	f->flip_at = FAKE_NEVER;
	f->flip_after = 0U;
	f->flip_count = FAKE_NEVER;
	f->reads_of_flip = 0U;
	f->erases = 0U;
	f->writes = 0U;
}

void fake_init(struct fake_flash *f, uint32_t seed)
{
	(void)memset(f, 0, sizeof(*f));
	(void)memset(f->mem, 0xFF, sizeof(f->mem));
	f->seed = seed;
	f->api = (struct cfg_flash){fake_read, fake_write, fake_erase, f};
	fake_power_on(f);
}
