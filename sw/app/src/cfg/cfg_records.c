/* SPDX-License-Identifier: Apache-2.0 */
#include "cfg_records.h"

#include <errno.h>

#define HEAD 4U

static uint16_t get_u16(const uint8_t *p) { return (uint16_t)(p[0] | ((uint32_t)p[1] << 8)); }

static void put_u16(uint8_t *p, uint16_t v)
{
	p[0] = (uint8_t)(v & 0xFFU);
	p[1] = (uint8_t)(v >> 8);
}

static size_t record_size(size_t data) { return HEAD + ((data + 3U) & ~(size_t)3U); }

/* Size of the record at `at`, or 0 at the end of the list or if it does not fit. */
static size_t size_at(const uint8_t *p, size_t len, size_t at)
{
	size_t left = len - at;
	size_t size = 0U;

	if (left >= HEAD) {
		size = record_size(get_u16(&p[at + 2U]));
		if (size > left) {
			size = 0U;
		}
	}
	return size;
}

/* Offset of the record, or `len`. */
static size_t find(uint16_t id, const uint8_t *p, size_t len)
{
	size_t at = 0U;
	size_t size = size_at(p, len, at);

	while (size != 0U) {
		if (get_u16(&p[at]) == id) {
			return at;
		}
		at += size;
		size = size_at(p, len, at);
	}
	return len;
}

int cfg_records_get(const uint8_t *p, size_t len, uint16_t id, void *to, size_t cap)
{
	size_t at = find(id, p, len);
	size_t n;

	if (at == len) {
		return -ENOENT;
	}
	n = get_u16(&p[at + 2U]);
	if (n > cap) {
		return -EMSGSIZE;
	}
	for (size_t i = 0U; i < n; i++) {
		((uint8_t *)to)[i] = p[at + HEAD + i];
	}
	return (int)n;
}

bool cfg_records_same(const uint8_t *p, size_t len, uint16_t id, const void *with, size_t n)
{
	size_t at = find(id, p, len);

	if (at == len) {
		return n == 0U;
	}
	if ((n == 0U) || (get_u16(&p[at + 2U]) != n)) {
		return false;
	}
	for (size_t i = 0U; i < n; i++) {
		if (((const uint8_t *)with)[i] != p[at + HEAD + i]) {
			return false;
		}
	}
	return true;
}

/* A payload with the first word of an image could look like an image after a power cut. Data starts
 * at a multiple of 4, and a header cannot be this word, so only the data counts. */
static bool has_magic(const uint8_t *from, size_t n)
{
	for (size_t i = 0U; (i + 4U) <= n; i += 4U) {
		if ((from[i] == (uint8_t)'L') && (from[i + 1U] == (uint8_t)'M') &&
		    (from[i + 2U] == (uint8_t)'N') && (from[i + 3U] == (uint8_t)'1')) {
			return true;
		}
	}
	return false;
}

int cfg_records_set(uint8_t p[CFG_PAYLOAD_MAX], size_t len, uint16_t id, const void *from, size_t n)
{
	size_t at = find(id, p, len);
	size_t old = size_at(p, len, at);
	size_t rest = len - old;
	size_t size = 0U;

	if (n > 0U) {
		if ((n > CFG_PAYLOAD_MAX) || (record_size(n) > (CFG_PAYLOAD_MAX - rest))) {
			return -ENOSPC;
		}
		if (has_magic(from, n)) {
			return -EINVAL;
		}
		size = record_size(n);
	}
	for (size_t i = at; i < rest; i++) {
		p[i] = p[i + old];
	}
	if (size > 0U) {
		for (size_t i = 0U; i < size; i++) {
			p[rest + i] = 0U;
		}
		put_u16(&p[rest], id);
		put_u16(&p[rest + 2U], (uint16_t)n);
		for (size_t i = 0U; i < n; i++) {
			p[rest + HEAD + i] = ((const uint8_t *)from)[i];
		}
	}
	return (int)(rest + size);
}

int cfg_records_set_all(uint8_t p[CFG_PAYLOAD_MAX], size_t len, const struct cfg_change *c,
			size_t count)
{
	size_t size = len;

	for (size_t i = 0U; i < count; i++) {
		size -= size_at(p, len, find(c[i].id, p, len));
	}
	for (size_t i = 0U; i < count; i++) {
		if (c[i].n == 0U) {
			continue;
		}
		if ((c[i].n > CFG_PAYLOAD_MAX) ||
		    (record_size(c[i].n) > (CFG_PAYLOAD_MAX - size))) {
			return -ENOSPC;
		}
		if (has_magic(c[i].from, c[i].n)) {
			return -EINVAL;
		}
		size += record_size(c[i].n);
	}
	/* No error from here on. First the old records go, so there is always room for the next. */
	size = len;
	for (size_t i = 0U; i < count; i++) {
		size = (size_t)cfg_records_set(p, size, c[i].id, NULL, 0U);
	}
	for (size_t i = 0U; i < count; i++) {
		size = (size_t)cfg_records_set(p, size, c[i].id, c[i].from, c[i].n);
	}
	return (int)size;
}

size_t cfg_records_check(const uint8_t *p, size_t len)
{
	size_t at = 0U;
	size_t size = size_at(p, len, at);

	while ((size != 0U) && (find(get_u16(&p[at]), p, at) == at)) {
		at += size;
		size = size_at(p, len, at);
	}
	return at;
}
