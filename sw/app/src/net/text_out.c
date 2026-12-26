/* SPDX-License-Identifier: Apache-2.0 */
/* See text_out.h. */
#include "text_out.h"

#include <string.h>

#include "flow/flow_types.h"

static void put_part(struct text_out *t, const char *from, size_t len)
{
	if (len >= (t->cap - t->len)) { /* one byte for the zero */
		t->len = t->cap;
		return;
	}
	flow_copy(&t->to[t->len], len, from);
	t->len += len;
	t->to[t->len] = '\0';
}

void text_put(struct text_out *t, const char *from) { put_part(t, from, strlen(from)); }

void text_number(struct text_out *t, uint32_t number)
{
	char digits[11] = {0};
	size_t at = sizeof(digits) - 1U;
	uint32_t rest = number;

	do {
		at--;
		digits[at] = (char)('0' + (char)(rest % 10U));
		rest /= 10U;
	} while (rest > 0U);
	text_put(t, &digits[at]);
}

void text_json(struct text_out *t, const char *from)
{
	static const char hex[] = "0123456789abcdef";

	text_put(t, "\"");
	for (size_t i = 0U; from[i] != '\0'; i++) {
		uint8_t c = (uint8_t)from[i];

		if (c < 0x20U) {
			const char escaped[] = {'\\', 'u', '0', '0', hex[c >> 4U], hex[c & 15U]};

			put_part(t, escaped, sizeof(escaped));
			continue;
		}
		if ((c == (uint8_t)'"') || (c == (uint8_t)'\\')) {
			text_put(t, "\\");
		}
		put_part(t, &from[i], 1U);
	}
	text_put(t, "\"");
}

size_t text_utf8(const uint8_t *from, size_t left)
{
	uint8_t low = 0x80U; /* limits of the second byte */
	uint8_t high = 0xBFU;
	size_t n;

	if (left == 0U) {
		return 0U;
	}
	if (from[0] < 0x80U) {
		return 1U;
	}
	if ((from[0] < 0xC2U) || (from[0] > 0xF4U)) {
		return 0U;
	}
	n = (from[0] < 0xE0U) ? 2U : ((from[0] < 0xF0U) ? 3U : 4U);
	if (from[0] == 0xE0U) {
		low = 0xA0U;
	} else if (from[0] == 0xEDU) {
		high = 0x9FU;
	} else if (from[0] == 0xF0U) {
		low = 0x90U;
	} else if (from[0] == 0xF4U) {
		high = 0x8FU;
	} else {
		/* each second byte */
	}
	if ((left < n) || (from[1] < low) || (from[1] > high)) {
		return 0U;
	}
	for (size_t i = 2U; i < n; i++) {
		if ((from[i] & 0xC0U) != 0x80U) {
			return 0U;
		}
	}
	return n;
}

bool text_is_utf8(const char *from)
{
	size_t len = strlen(from);
	size_t at = 0U;

	while (at < len) {
		size_t n = text_utf8((const uint8_t *)&from[at], len - at);

		if (n == 0U) {
			return false;
		}
		at += n;
	}
	return true;
}
