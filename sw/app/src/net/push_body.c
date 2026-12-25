/* SPDX-License-Identifier: Apache-2.0 */
/* See push_body.h. */
#include "push_body.h"

#include <errno.h>
#include <stdbool.h>

#define LEVEL_MAX 1000000
#define LEVEL_DIGITS 7U

struct cursor {
	const uint8_t *text;
	size_t len;
	size_t at;
};

/* The next byte, or 0 at the end. A zero byte in the text is wrong everywhere, so it is not
 * necessary to tell the two apart. */
static uint8_t peek(const struct cursor *c) { return (c->at < c->len) ? c->text[c->at] : 0U; }

static void skip_space(struct cursor *c)
{
	for (;;) {
		uint8_t b = peek(c);

		if ((b != (uint8_t)' ') && (b != (uint8_t)'\t') && (b != (uint8_t)'\n') &&
		    (b != (uint8_t)'\r')) {
			return;
		}
		c->at++;
	}
}

static bool take(struct cursor *c, char b)
{
	if (peek(c) != (uint8_t)b) {
		return false;
	}
	c->at++;
	return true;
}

/* A mark between the parts of the object, with the space around it. */
static bool take_mark(struct cursor *c, char b)
{
	bool ok;

	skip_space(c);
	ok = take(c, b);
	skip_space(c);
	return ok;
}

static bool take_text(struct cursor *c, const char *text)
{
	for (size_t i = 0U; text[i] != '\0'; i++) {
		if (!take(c, text[i])) {
			return false;
		}
	}
	return true;
}

static bool is_digit(uint8_t b) { return (b >= (uint8_t)'0') && (b <= (uint8_t)'9'); }

/* Length of the UTF-8 character at the cursor, or 0. No overlong form, no surrogate, nothing above
 * U+10FFFF. A control character, a quote or a backslash also gives 0. */
static size_t utf8_len(const struct cursor *c)
{
	const uint8_t *p = &c->text[c->at];
	size_t left = c->len - c->at;
	uint8_t low = 0x80U; /* limits of the second byte */
	uint8_t high = 0xBFU;
	size_t n;

	if (left == 0U) {
		return 0U;
	}
	if (p[0] < 0x80U) {
		return ((p[0] >= 0x20U) && (p[0] != (uint8_t)'"') && (p[0] != (uint8_t)'\\')) ? 1U
											      : 0U;
	}
	if ((p[0] < 0xC2U) || (p[0] > 0xF4U)) {
		return 0U;
	}
	n = (p[0] < 0xE0U) ? 2U : ((p[0] < 0xF0U) ? 3U : 4U);
	if (p[0] == 0xE0U) {
		low = 0xA0U;
	} else if (p[0] == 0xEDU) {
		high = 0x9FU;
	} else if (p[0] == 0xF0U) {
		low = 0x90U;
	} else if (p[0] == 0xF4U) {
		high = 0x8FU;
	} else {
		/* each second byte */
	}
	if ((left < n) || (p[1] < low) || (p[1] > high)) {
		return 0U;
	}
	for (size_t i = 2U; i < n; i++) {
		if ((p[i] & 0xC0U) != 0x80U) {
			return 0U;
		}
	}
	return n;
}

static bool parse_state(struct cursor *c, struct push_event *out)
{
	size_t used = 0U;

	if (!take(c, '"')) {
		return false;
	}
	for (;;) {
		size_t n = utf8_len(c);

		if (n == 0U) {
			break;
		}
		if (n > (FLOW_TEXT_MAX - used)) {
			return false;
		}
		for (size_t i = 0U; i < n; i++) {
			out->state[used + i] = (char)c->text[c->at + i];
		}
		used += n;
		c->at += n;
	}
	out->state[used] = '\0';
	return (used > 0U) && take(c, '"');
}

/* The limit applies to the number itself, before the rounding: 1000000.4 is wrong. */
static bool parse_level(struct cursor *c, struct push_event *out)
{
	bool negative = take(c, '-');
	size_t first = c->at;
	int32_t whole = 0;
	bool rest = false; /* the part behind the point is not zero */
	bool up = false;

	while (is_digit(peek(c)) && ((c->at - first) < LEVEL_DIGITS)) {
		whole = (whole * 10) + ((int32_t)peek(c) - (int32_t)'0');
		c->at++;
	}
	if ((c->at == first) || ((c->text[first] == (uint8_t)'0') && ((c->at - first) > 1U))) {
		return false;
	}
	if (take(c, '.')) {
		if (!is_digit(peek(c))) {
			return false;
		}
		up = peek(c) >= (uint8_t)'5';
		while (is_digit(peek(c))) {
			rest = rest || (peek(c) != (uint8_t)'0');
			c->at++;
		}
	}
	if ((whole > LEVEL_MAX) || ((whole == LEVEL_MAX) && rest)) {
		return false;
	}
	whole += up ? 1 : 0;
	out->level = negative ? -whole : whole;
	return true;
}

static bool parse_member(struct cursor *c, struct push_event *out)
{
	static const char *const names[] = {"\"state\"", "\"level\"", "\"heartbeat\""};
	size_t start = c->at;
	uint32_t kind = 0U;

	while (!take_text(c, names[kind])) {
		c->at = start;
		kind++;
		if (kind == (sizeof(names) / sizeof(names[0]))) {
			return false;
		}
	}
	if (!take_mark(c, ':')) {
		return false;
	}
	if (kind == 0U) {
		out->kind = PUSH_STATE;
		return parse_state(c, out);
	}
	if (kind == 1U) {
		out->kind = PUSH_LEVEL;
		return parse_level(c, out);
	}
	out->kind = PUSH_HEARTBEAT;
	return take_text(c, "true");
}

int push_body_parse(const uint8_t *body, size_t len, struct push_event *out)
{
	struct cursor c = {body, len, 0U};
	bool ok;

	*out = (struct push_event){.kind = PUSH_HEARTBEAT};
	ok = take_mark(&c, '{') && parse_member(&c, out) && take_mark(&c, '}') && (c.at == c.len);
	return ok ? 0 : -EINVAL;
}
