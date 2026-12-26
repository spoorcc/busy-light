/* SPDX-License-Identifier: Apache-2.0 */
/* CRC-32 (IEEE), as zlib. Used by the stored flows (SW-017) and the settings store (SW-023). */
#ifndef LUMNAL_CRC32_H
#define LUMNAL_CRC32_H

#include <stddef.h>
#include <stdint.h>

/* Start with 0. crc32_add(crc32_add(0, a, n), b, m) is the CRC of a and then b. */
uint32_t crc32_add(uint32_t crc, const uint8_t *p, size_t len);
uint32_t crc32_of(const uint8_t *p, size_t len);

#endif /* LUMNAL_CRC32_H */
