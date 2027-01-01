/* SPDX-License-Identifier: Apache-2.0 */
/* See web_json.h. */
#include "web_json.h"

#include <string.h>

#include "flow/flow_types.h"
#include "net/text_out.h"

#define NAME_MAX_LEN 24U
#define DIGITS_MAX 7U
#define SURROGATE_FIRST 0xD800U
#define SURROGATE_LOW 0xDC00U
#define SURROGATE_LAST 0xDFFFU

struct cursor {
	const uint8_t *text;
	size_t len;
	size_t at;
};

/* A text of the body. When it does not fit, `full` is set and the cursor still goes to its end. */
struct target {
	char *to;
	size_t cap;
	size_t len;
	bool full;
};

/* The next byte, or 0 at the end. A zero byte is wrong everywhere. */
static uint8_t peek(const struct cursor *c) { return (c->at < c->len) ? c->text[c->at] : 0U; }

static void skip_space(struct cursor *c)
{
	uint8_t b = peek(c);

	while ((b == (uint8_t)' ') || (b == (uint8_t)'\t') || (b == (uint8_t)'\n') ||
	       (b == (uint8_t)'\r')) {
		c->at++;
		b = peek(c);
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

static bool take_mark(struct cursor *c, char b)
{
	bool ok;

	skip_space(c);
	ok = take(c, b);
	skip_space(c);
	return ok;
}

static bool take_word(struct cursor *c, const char *word)
{
	size_t len = strlen(word);

	if (((c->len - c->at) < len) || (memcmp(&c->text[c->at], word, len) != 0)) {
		return false;
	}
	c->at += len;
	return true;
}

static void add(struct target *t, const uint8_t *from, size_t n)
{
	if (t->full || (n >= (t->cap - t->len))) {
		t->full = true;
		return;
	}
	flow_copy(&t->to[t->len], n, from);
	t->len += n;
	t->to[t->len] = '\0';
}

static void add_code(struct target *t, uint32_t code)
{
	uint8_t b[4];

	if (code < 0x80U) {
		b[0] = (uint8_t)code;
		add(t, b, 1U);
	} else if (code < 0x800U) {
		b[0] = (uint8_t)(0xC0U | (code >> 6U));
		b[1] = (uint8_t)(0x80U | (code & 0x3FU));
		add(t, b, 2U);
	} else if (code < 0x10000U) {
		b[0] = (uint8_t)(0xE0U | (code >> 12U));
		b[1] = (uint8_t)(0x80U | ((code >> 6U) & 0x3FU));
		b[2] = (uint8_t)(0x80U | (code & 0x3FU));
		add(t, b, 3U);
	} else {
		b[0] = (uint8_t)(0xF0U | (code >> 18U));
		b[1] = (uint8_t)(0x80U | ((code >> 12U) & 0x3FU));
		b[2] = (uint8_t)(0x80U | ((code >> 6U) & 0x3FU));
		b[3] = (uint8_t)(0x80U | (code & 0x3FU));
		add(t, b, 4U);
	}
}

/* Four hex digits behind \u. */
static bool take_hex(struct cursor *c, uint32_t *code)
{
	*code = 0U;
	for (size_t i = 0U; i < 4U; i++) {
		uint8_t b = peek(c);
		uint8_t low = b | 0x20U;

		if ((b >= (uint8_t)'0') && (b <= (uint8_t)'9')) {
			*code = (*code << 4U) | ((uint32_t)b - (uint32_t)'0');
		} else if ((low >= (uint8_t)'a') && (low <= (uint8_t)'f')) {
			*code = (*code << 4U) | (((uint32_t)low - (uint32_t)'a') + 10U);
		} else {
			return false;
		}
		c->at++;
	}
	return true;
}

/* Behind \u: one character, or two halves of one. No zero, and no half without the other. */
static bool take_unicode(struct cursor *c, struct target *t)
{
	uint32_t code;
	uint32_t second;

	if (!take_hex(c, &code) || (code == 0U)) {
		return false;
	}
	if ((code >= SURROGATE_FIRST) && (code <= SURROGATE_LAST)) {
		if ((code >= SURROGATE_LOW) || !take_word(c, "\\u") || !take_hex(c, &second) ||
		    (second < SURROGATE_LOW) || (second > SURROGATE_LAST)) {
			return false;
		}
		code = 0x10000U + ((code - SURROGATE_FIRST) << 10U) + (second - SURROGATE_LOW);
	}
	add_code(t, code);
	return true;
}

/* Behind a backslash. */
static bool take_escape(struct cursor *c, struct target *t)
{
	static const char names[] = "\"\\/bfnrt";
	static const char codes[] = "\"\\/\b\f\n\r\t";
	uint8_t b = peek(c);

	c->at++;
	if (b == (uint8_t)'u') {
		return take_unicode(c, t);
	}
	for (size_t i = 0U; names[i] != '\0'; i++) {
		if (b == (uint8_t)names[i]) {
			add_code(t, (uint8_t)codes[i]);
			return true;
		}
	}
	return false;
}

static bool take_text(struct cursor *c, struct target *t)
{
	t->to[0] = '\0';
	if (!take(c, '"')) {
		return false;
	}
	while (peek(c) != (uint8_t)'"') {
		size_t n;

		if (peek(c) < 0x20U) {
			return false;
		}
		if (take(c, '\\')) {
			if (!take_escape(c, t)) {
				return false;
			}
			continue;
		}
		n = text_utf8(&c->text[c->at], c->len - c->at);
		if (n == 0U) {
			return false;
		}
		add(t, &c->text[c->at], n);
		c->at += n;
	}
	c->at++;
	return true;
}

/* A text without a backslash, and only from the visible characters of ASCII. */
static bool take_raw(struct cursor *c, struct web_raw *to)
{
	if (!take(c, '"')) {
		return false;
	}
	to->at = &c->text[c->at];
	while ((peek(c) > (uint8_t)' ') && (peek(c) < 0x7FU) && (peek(c) != (uint8_t)'"') &&
	       (peek(c) != (uint8_t)'\\')) {
		c->at++;
	}
	to->len = (size_t)(&c->text[c->at] - to->at);
	return take(c, '"');
}

static bool take_flag(struct cursor *c, bool *to)
{
	*to = take_word(c, "true");
	return *to || take_word(c, "false");
}

static bool take_number(struct cursor *c, uint32_t *to)
{
	size_t from = c->at;

	*to = 0U;
	while ((peek(c) >= (uint8_t)'0') && (peek(c) <= (uint8_t)'9') &&
	       ((c->at - from) <= DIGITS_MAX)) {
		*to = (*to * 10U) + (uint32_t)(peek(c) - (uint8_t)'0');
		c->at++;
	}
	return (c->at > from) && ((c->at - from) <= DIGITS_MAX);
}

static bool take_value(struct cursor *c, const struct web_field *f)
{
	struct target t = {.to = f->text, .cap = f->cap};

	if (f->raw != NULL) {
		return take_raw(c, f->raw);
	}
	if (f->flag != NULL) {
		return take_flag(c, f->flag);
	}
	if (f->number != NULL) {
		return take_number(c, f->number);
	}
	return take_text(c, &t) && !t.full;
}

/* One member. NULL, or the error as web_json_read gives it. */
static const char *take_member(struct cursor *c, const struct web_field *fields, size_t count,
			       uint32_t *given)
{
	char name[NAME_MAX_LEN];
	struct target t = {.to = name, .cap = sizeof(name)};
	size_t i = 0U;

	if (!take_text(c, &t) || t.full || !take_mark(c, ':')) {
		return "";
	}
	while ((i < count) && (strcmp(fields[i].name, name) != 0)) {
		i++;
	}
	if ((i == count) || ((*given & (1UL << i)) != 0U)) {
		return "";
	}
	*given |= (uint32_t)(1UL << i);
	return take_value(c, &fields[i]) ? NULL : fields[i].name;
}

const char *web_json_read(const uint8_t *body, size_t len, const struct web_field *fields,
			  size_t count, uint32_t *given)
{
	struct cursor c = {.text = body, .len = len};
	const char *wrong = NULL;

	*given = 0U;
	if (!take_mark(&c, '{')) {
		return "";
	}
	if (peek(&c) != (uint8_t)'}') {
		do {
			wrong = take_member(&c, fields, count, given);
			if (wrong != NULL) {
				return wrong;
			}
		} while (take_mark(&c, ','));
	}
	if (!take_mark(&c, '}') || (c.at != len)) {
		return "";
	}
	for (size_t i = 0U; i < count; i++) {
		if (!fields[i].optional && ((*given & (1UL << i)) == 0U)) {
			return fields[i].name;
		}
	}
	return NULL;
}
