/* SPDX-License-Identifier: Apache-2.0 */
#include "crc32.h"

uint32_t crc32_add(uint32_t crc, const uint8_t *p, size_t len)
{
	/* The polynomial 0xEDB88320 for each value of four bits: two steps for a byte, 64 bytes of
	 * flash. */
	static const uint32_t table[16] = {0x00000000U, 0x1DB71064U, 0x3B6E20C8U, 0x26D930ACU,
					   0x76DC4190U, 0x6B6B51F4U, 0x4DB26158U, 0x5005713CU,
					   0xEDB88320U, 0xF00F9344U, 0xD6D6A3E8U, 0xCB61B38CU,
					   0x9B64C2B0U, 0x86D3D2D4U, 0xA00AE278U, 0xBDBDF21CU};
	uint32_t c = ~crc;

	for (size_t i = 0U; i < len; i++) {
		c ^= p[i];
		c = (c >> 4) ^ table[c & 15U];
		c = (c >> 4) ^ table[c & 15U];
	}
	return ~c;
}

uint32_t crc32_of(const uint8_t *p, size_t len) { return crc32_add(0U, p, len); }
