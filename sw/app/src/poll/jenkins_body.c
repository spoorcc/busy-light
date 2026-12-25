/* SPDX-License-Identifier: Apache-2.0 */
/* See jenkins_body.h. */
#include "jenkins_body.h"

#include <stdbool.h>
#include <string.h>

struct cursor {
	const uint8_t *text;
	size_t len;
	size_t at;
};

/* A text of the answer with its quotes. */
struct word {
	const uint8_t *text;
	size_t len;
};

/* The next byte, or 0 at the end. A zero byte is wrong everywhere in JSON. */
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

/* A mark between the parts, with the space around it. */
static bool take_mark(struct cursor *c, char b)
{
	bool ok;

	skip_space(c);
	ok = take(c, b);
	skip_space(c);
	return ok;
}

static bool take_name(struct cursor *c, const char *name)
{
	size_t n = strlen(name);

	if (((c->len - c->at) < n) || (memcmp(&c->text[c->at], name, n) != 0)) {
		return false;
	}
	c->at += n;
	return true;
}

static bool is_digit(uint8_t b) { return (b >= (uint8_t)'0') && (b <= (uint8_t)'9'); }

static bool is_hex(uint8_t b)
{
	uint8_t low = b | 0x20U;

	return is_digit(b) || ((low >= (uint8_t)'a') && (low <= (uint8_t)'f'));
}

/* Behind a backslash. */
static bool take_escape(struct cursor *c)
{
	uint8_t b = peek(c);

	if ((b == 0U) || (strchr("\"\\/bfnrtu", (int)b) == NULL)) {
		return false;
	}
	c->at++;
	for (uint32_t i = 0U; (b == (uint8_t)'u') && (i < 4U); i++) {
		if (!is_hex(peek(c))) {
			return false;
		}
		c->at++;
	}
	return true;
}

static bool take_string(struct cursor *c, struct word *w)
{
	size_t start = c->at;

	if (!take(c, '"')) {
		return false;
	}
	while (peek(c) != (uint8_t)'"') {
		if (peek(c) < 0x20U) { /* also the end */
			return false;
		}
		if (take(c, '\\')) {
			if (!take_escape(c)) {
				return false;
			}
		} else {
			c->at++;
		}
	}
	c->at++;
	*w = (struct word){&c->text[start], c->at - start};
	return true;
}

/* `text` has its quotes. A name with escapes is not one that we know. */
static bool is_word(const struct word *w, const char *text)
{
	return (w->len == strlen(text)) && (memcmp(w->text, text, w->len) == 0);
}

static bool take_digits(struct cursor *c)
{
	size_t start = c->at;

	while (is_digit(peek(c))) {
		c->at++;
	}
	return c->at > start;
}

static bool take_number(struct cursor *c)
{
	(void)take(c, '-');
	if (!take(c, '0') && !take_digits(c)) {
		return false;
	}
	if (take(c, '.') && !take_digits(c)) {
		return false;
	}
	if (take(c, 'e') || take(c, 'E')) {
		if (!take(c, '+')) {
			(void)take(c, '-');
		}
		return take_digits(c);
	}
	return true;
}

static bool take_key(struct cursor *c, struct word *key)
{
	return take_string(c, key) && take_mark(c, ':');
}

static bool take_scalar(struct cursor *c)
{
	struct word w;

	if (peek(c) == (uint8_t)'"') {
		return take_string(c, &w);
	}
	return take_name(c, "true") || take_name(c, "false") || take_name(c, "null") ||
	       take_number(c);
}

/* The objects and lists that are open in skip_value. */
struct nest {
	uint32_t objects; /* bit n: level n is an object */
	uint32_t depth;
	uint32_t max;
};

/* At the start of a value. *more: it opened an object or list, and the first value inside is next.
 */
static bool open_or_scalar(struct cursor *c, struct nest *n, bool *more)
{
	struct word key;
	bool object = peek(c) == (uint8_t)'{';

	*more = false;
	if (!object && (peek(c) != (uint8_t)'[')) {
		return take_scalar(c);
	}
	c->at++;
	if (n->depth == n->max) {
		return false;
	}
	skip_space(c);
	if (take(c, object ? '}' : ']')) {
		return true;
	}
	n->objects = object ? (n->objects | (1UL << n->depth)) : (n->objects & ~(1UL << n->depth));
	n->depth++;
	*more = true;
	return !object || take_key(c, &key);
}

/* Behind a value: closes what ends here. *more: a comma, and the next value is next. */
static bool next_or_close(struct cursor *c, struct nest *n, bool *more)
{
	struct word key;

	*more = false;
	while (n->depth > 0U) {
		bool object = (n->objects & (1UL << (n->depth - 1U))) != 0U;

		skip_space(c);
		if (take(c, ',')) {
			skip_space(c);
			*more = true;
			return !object || take_key(c, &key);
		}
		if (!take(c, object ? '}' : ']')) {
			return false;
		}
		n->depth--;
	}
	return true;
}

/* Any value, inside `level` open objects. No recursion: the input sets the depth. */
static bool skip_value(struct cursor *c, uint32_t level)
{
	struct nest n = {0U, 0U, JENKINS_DEPTH_MAX - level};
	bool more = true;

	while (more) {
		if (!open_or_scalar(c, &n, &more)) {
			return false;
		}
		if (!more && !next_or_close(c, &n, &more)) {
			return false;
		}
	}
	return true;
}

/* ---- the members that we know ---- */

struct build {
	bool building_seen;
	bool building;
	bool result_seen;
	const char *result; /* name of the state; NULL: a value that we do not know */
};

static bool take_result(struct cursor *c, struct build *b)
{
	static const char *const names[][2] = {
	    {"\"SUCCESS\"", "success"}, {"\"UNSTABLE\"", "unstable"}, {"\"FAILURE\"", "failure"},
	    {"\"ABORTED\"", "aborted"}, {"\"NOT_BUILT\"", "unknown"}, {"null", "unknown"}};
	struct word w = {&c->text[c->at], 0U};
	size_t start = c->at;

	if (b->result_seen || !skip_value(c, 2U)) {
		return false;
	}
	b->result_seen = true;
	b->result = NULL;
	w.len = c->at - start;
	for (size_t i = 0U; i < (sizeof(names) / sizeof(names[0])); i++) {
		if (is_word(&w, names[i][0])) {
			b->result = names[i][1];
		}
	}
	return true;
}

static bool take_building(struct cursor *c, struct build *b)
{
	if (b->building_seen) {
		return false;
	}
	b->building_seen = true;
	b->building = take_name(c, "true");
	return b->building || take_name(c, "false");
}

static bool take_build_member(struct cursor *c, struct build *b)
{
	struct word key;

	if (!take_key(c, &key)) {
		return false;
	}
	if (is_word(&key, "\"building\"")) {
		return take_building(c, b);
	}
	if (is_word(&key, "\"result\"")) {
		return take_result(c, b);
	}
	return skip_value(c, 2U);
}

/* The value of lastBuild: null, or an object with "building". */
static bool take_last_build(struct cursor *c, const char **state)
{
	struct build b = {.result = "unknown"};

	if (take_name(c, "null")) {
		*state = "unknown";
		return true;
	}
	if (!take_mark(c, '{')) {
		return false;
	}
	do {
		if (!take_build_member(c, &b)) { /* an empty object has no "building" also */
			return false;
		}
	} while (take_mark(c, ','));
	*state = b.building ? "building" : b.result;
	/* while a build runs, each result is good */
	return b.building_seen && (b.building || (b.result != NULL)) && take(c, '}');
}

int jenkins_body_state(const uint8_t *body, size_t len, const char **state)
{
	struct cursor c = {body, len, 0U};
	const char *found = NULL;
	struct word key;

	if (!take_mark(&c, '{')) {
		return -(int)POLL_ANSWER;
	}
	if (peek(&c) != (uint8_t)'}') {
		do {
			bool ok = take_key(&c, &key);

			if (ok && is_word(&key, "\"lastBuild\"")) {
				ok = (found == NULL) && take_last_build(&c, &found);
			} else {
				ok = ok && skip_value(&c, 1U);
			}
			if (!ok) {
				return -(int)POLL_ANSWER;
			}
		} while (take_mark(&c, ','));
	}
	if (!take_mark(&c, '}') || (c.at != c.len)) {
		return -(int)POLL_ANSWER;
	}
	if (found == NULL) {
		return -(int)POLL_NOT_A_JOB;
	}
	*state = found;
	return 0;
}
