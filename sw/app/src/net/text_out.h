/* SPDX-License-Identifier: Apache-2.0 */
/* Texts for the answers of the device: the head of HTTP, and JSON (SW-026, SW-034). Pure C. */
#ifndef LUMNAL_TEXT_OUT_H
#define LUMNAL_TEXT_OUT_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* A text that grows, with a zero at its end. When something does not fit, len goes to cap and
 * stays there. */
struct text_out {
	char *to;
	size_t cap; /* at least 1 */
	size_t len;
};

void text_put(struct text_out *t, const char *from);
void text_number(struct text_out *t, uint32_t number);
/* A JSON string with its quotes. The text must be correct UTF-8 (text_is_utf8). */
void text_json(struct text_out *t, const char *from);

static inline bool text_fits(const struct text_out *t) { return t->len < t->cap; }

/* Bytes of the UTF-8 character at `from`, 0: wrong or cut. No overlong form and no surrogate. */
size_t text_utf8(const uint8_t *from, size_t left);
bool text_is_utf8(const char *from);

#endif /* LUMNAL_TEXT_OUT_H */
