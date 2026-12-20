/* SPDX-License-Identifier: Apache-2.0 */
/* Restricted JSON extraction, see status_json.h (ADR-0005 items 2 and 3). Pure C, no allocation. */
#include "adapters/status_json.h"

#include <errno.h>
#include <string.h>

#define INT32_MAX_VALUE 2147483647LL
#define INT32_MIN_MAGNITUDE 2147483648LL
#define MICRO_PER_UNIT 1000000LL
#define TARGET_FRACTION_DIGITS 6U

struct cursor {
	const char *s;
	size_t n;
	size_t pos;
};

struct segments {
	const char *name[STATUS_JSON_MAX_SEGMENTS];
	size_t len[STATUS_JSON_MAX_SEGMENTS];
	size_t count;
};

static bool at_end(const struct cursor *c)
{
	return c->pos >= c->n;
}

static char peek(const struct cursor *c)
{
	return at_end(c) ? '\0' : c->s[c->pos];
}

static void skip_ws(struct cursor *c)
{
	while (!at_end(c)) {
		char ch = c->s[c->pos];

		if ((ch != ' ') && (ch != '\t') && (ch != '\n') && (ch != '\r')) {
			break;
		}
		c->pos++;
	}
}

static bool is_digit(char ch)
{
	return (ch >= '0') && (ch <= '9');
}

static int hex_value(char ch)
{
	if (is_digit(ch)) {
		return ch - '0';
	}
	if ((ch >= 'a') && (ch <= 'f')) {
		return ch - 'a' + 10;
	}
	if ((ch >= 'A') && (ch <= 'F')) {
		return ch - 'A' + 10;
	}
	return -1;
}

/*
 * Parses a restricted pointer: '/' then segments separated by '/'. No empty segment, no '~'.
 * Returns 0, -EINVAL (syntax) or -EMSGSIZE (length or segment count).
 */
static int parse_pointer(const char *pointer, struct segments *sg)
{
	size_t len;
	size_t i = 1U;

	sg->count = 0U;
	if (pointer == NULL) {
		return -EINVAL;
	}
	len = strlen(pointer);
	if ((len == 0U) || (pointer[0] != '/')) {
		return -EINVAL;
	}
	if (len > STATUS_JSON_MAX_PATH) {
		return -EMSGSIZE;
	}
	for (;;) {
		size_t start = i;

		while ((i < len) && (pointer[i] != '/')) {
			if (pointer[i] == '~') {
				return -EINVAL;
			}
			i++;
		}
		if (i == start) {
			return -EINVAL; /* empty segment, including a trailing slash */
		}
		if (sg->count >= STATUS_JSON_MAX_SEGMENTS) {
			return -EMSGSIZE;
		}
		sg->name[sg->count] = &pointer[start];
		sg->len[sg->count] = i - start;
		sg->count++;
		if (i == len) {
			return 0;
		}
		i++; /* skip the '/' */
	}
}

int status_json_check_pointer(const char *pointer)
{
	struct segments sg;

	return parse_pointer(pointer, &sg);
}

/*
 * Decodes a JSON string starting at the opening quote. Writes at most cap characters into buf (buf may be
 * NULL). Sets *len to the decoded length, *ascii to false if a character is not plain ASCII (or is NUL), and
 * *too_long if the decoded length exceeds cap. Returns 0 or -EINVAL for a syntax error.
 */
static int parse_string(struct cursor *c, char *buf, size_t cap, size_t *len, bool *ascii, bool *too_long)
{
	size_t n = 0U;

	*ascii = true;
	*too_long = false;
	if (peek(c) != '"') {
		return -EINVAL;
	}
	c->pos++;
	for (;;) {
		char ch;
		unsigned char out;

		if (at_end(c)) {
			return -EINVAL;
		}
		ch = c->s[c->pos];
		if (ch == '"') {
			c->pos++;
			break;
		}
		if ((unsigned char)ch < 0x20U) {
			return -EINVAL;
		}
		if (ch != '\\') {
			out = (unsigned char)ch;
			c->pos++;
		} else {
			char esc;

			c->pos++;
			if (at_end(c)) {
				return -EINVAL;
			}
			esc = c->s[c->pos++];
			switch (esc) {
			case '"':
			case '\\':
			case '/':
				out = (unsigned char)esc;
				break;
			case 'b':
				out = 0x08U;
				break;
			case 'f':
				out = 0x0CU;
				break;
			case 'n':
				out = 0x0AU;
				break;
			case 'r':
				out = 0x0DU;
				break;
			case 't':
				out = 0x09U;
				break;
			case 'u': {
				unsigned int code = 0U;

				for (size_t k = 0U; k < 4U; k++) {
					int h = at_end(c) ? -1 : hex_value(c->s[c->pos]);

					if (h < 0) {
						return -EINVAL;
					}
					code = (code << 4) | (unsigned int)h;
					c->pos++;
				}
				if ((code == 0U) || (code >= 0x80U)) {
					*ascii = false;
				}
				out = (unsigned char)(code & 0xFFU);
				break;
			}
			default:
				return -EINVAL;
			}
		}
		if ((out >= 0x80U) || (out == 0U)) {
			*ascii = false;
		}
		if (n < cap) {
			if (buf != NULL) {
				buf[n] = (char)out;
			}
		} else {
			*too_long = true;
		}
		n++;
	}
	*len = n;
	if ((buf != NULL) && (n <= cap)) {
		buf[n] = '\0';
	}
	return 0;
}

static int match_literal(struct cursor *c, const char *word)
{
	size_t k = strlen(word);

	if ((c->n - c->pos) < k) {
		return -EINVAL;
	}
	if (memcmp(&c->s[c->pos], word, k) != 0) {
		return -EINVAL;
	}
	c->pos += k;
	return 0;
}

/*
 * Parses a number. Sets *int_part to the integer digits (saturated above INT32_MIN_MAGNITUDE), *frac to the
 * first 6 fractional digits scaled to 10^-6, *frac_digits to the count of all fractional digits and *exp
 * to whether an exponent is present. Returns 0 or -EINVAL for a grammar error.
 */
static int parse_number(struct cursor *c, bool *negative, int64_t *int_part, int64_t *frac,
			unsigned int *frac_digits, bool *exp)
{
	size_t k;

	*negative = false;
	*int_part = 0;
	*frac = 0;
	*frac_digits = 0U;
	*exp = false;
	if (peek(c) == '-') {
		*negative = true;
		c->pos++;
	}
	if (!is_digit(peek(c))) {
		return -EINVAL;
	}
	if (peek(c) == '0') {
		c->pos++;
	} else {
		while (is_digit(peek(c))) {
			if (*int_part <= INT32_MIN_MAGNITUDE) {
				*int_part = (*int_part * 10) + (peek(c) - '0');
			}
			c->pos++;
		}
	}
	if (peek(c) == '.') {
		c->pos++;
		if (!is_digit(peek(c))) {
			return -EINVAL;
		}
		k = 0U;
		while (is_digit(peek(c))) {
			if (k < TARGET_FRACTION_DIGITS) {
				*frac = (*frac * 10) + (peek(c) - '0');
			}
			if (*frac_digits < 0xFFFFU) {
				(*frac_digits)++;
			}
			k++;
			c->pos++;
		}
		for (; k < TARGET_FRACTION_DIGITS; k++) {
			*frac *= 10;
		}
	}
	if ((peek(c) == 'e') || (peek(c) == 'E')) {
		*exp = true;
		c->pos++;
		if ((peek(c) == '+') || (peek(c) == '-')) {
			c->pos++;
		}
		if (!is_digit(peek(c))) {
			return -EINVAL;
		}
		while (is_digit(peek(c))) {
			c->pos++;
		}
	}
	return 0;
}

/* Forward declaration: parses one value. out is NULL when the value is only skipped (validated). */
static int scan_value(struct cursor *c, unsigned int depth, struct status_value *out);

static int scan_container(struct cursor *c, unsigned int depth, char close, bool is_object)
{
	if (depth > STATUS_JSON_MAX_DEPTH) {
		return -EMSGSIZE;
	}
	c->pos++; /* opening bracket */
	skip_ws(c);
	if (peek(c) == close) {
		c->pos++;
		return 0;
	}
	for (;;) {
		int rc;

		skip_ws(c);
		if (is_object) {
			bool ascii;
			bool too_long;
			size_t klen;

			rc = parse_string(c, NULL, 0U, &klen, &ascii, &too_long);
			if (rc != 0) {
				return rc;
			}
			skip_ws(c);
			if (peek(c) != ':') {
				return -EINVAL;
			}
			c->pos++;
			skip_ws(c);
		}
		rc = scan_value(c, depth + 1U, NULL);
		if (rc != 0) {
			return rc;
		}
		skip_ws(c);
		if (peek(c) == ',') {
			c->pos++;
			continue;
		}
		if (peek(c) == close) {
			c->pos++;
			return 0;
		}
		return -EINVAL;
	}
}

static int scan_value(struct cursor *c, unsigned int depth, struct status_value *out)
{
	char ch = peek(c);
	int rc = 0;

	if (ch == '{') {
		if (out != NULL) {
			return -EINVAL; /* a container is not a target */
		}
		return scan_container(c, depth, '}', true);
	}
	if (ch == '[') {
		if (out != NULL) {
			return -EINVAL;
		}
		return scan_container(c, depth, ']', false);
	}
	if (ch == '"') {
		bool ascii;
		bool too_long;
		size_t len;

		rc = parse_string(c, (out != NULL) ? out->text : NULL, STATUS_JSON_MAX_TEXT, &len, &ascii,
				  &too_long);
		if (rc != 0) {
			return rc;
		}
		if (out != NULL) {
			if (too_long) {
				return -EMSGSIZE;
			}
			if (!ascii) {
				return -EINVAL;
			}
			out->type = STATUS_VALUE_TEXT;
			out->text_len = len;
		}
		return 0;
	}
	if ((ch == '-') || is_digit(ch)) {
		bool negative;
		int64_t int_part;
		int64_t frac;
		unsigned int frac_digits;
		bool exp;

		rc = parse_number(c, &negative, &int_part, &frac, &frac_digits, &exp);
		if (rc != 0) {
			return rc;
		}
		if (out != NULL) {
			if (exp || (frac_digits > TARGET_FRACTION_DIGITS)) {
				return -EINVAL;
			}
			if ((!negative && (int_part > INT32_MAX_VALUE)) ||
			    (negative && (int_part > INT32_MIN_MAGNITUDE))) {
				return -EINVAL;
			}
			out->type = STATUS_VALUE_NUMBER;
			out->micro = (negative ? -1 : 1) * ((int_part * MICRO_PER_UNIT) + frac);
		}
		return 0;
	}
	if (ch == 't') {
		rc = match_literal(c, "true");
		if ((rc == 0) && (out != NULL)) {
			out->type = STATUS_VALUE_BOOL;
			out->boolean = true;
		}
		return rc;
	}
	if (ch == 'f') {
		rc = match_literal(c, "false");
		if ((rc == 0) && (out != NULL)) {
			out->type = STATUS_VALUE_BOOL;
			out->boolean = false;
		}
		return rc;
	}
	if (ch == 'n') {
		rc = match_literal(c, "null");
		if ((rc == 0) && (out != NULL)) {
			out->type = STATUS_VALUE_NULL;
		}
		return rc;
	}
	return -EINVAL;
}

/* Walks the object or array at the cursor along the path. Assumes the whole document was validated. */
static int walk(struct cursor *c, unsigned int depth, const struct segments *sg, size_t k,
		struct status_value *out);

static int walk_object(struct cursor *c, unsigned int depth, const struct segments *sg, size_t k,
		       struct status_value *out)
{
	const char *want = sg->name[k];
	size_t want_len = sg->len[k];
	size_t found_pos = 0U;
	unsigned int matches = 0U;

	c->pos++; /* '{' */
	skip_ws(c);
	if (peek(c) == '}') {
		c->pos++;
		return -ENOENT;
	}
	for (;;) {
		char key[STATUS_JSON_MAX_TEXT + 1U];
		bool ascii;
		bool too_long;
		size_t klen;
		bool same;
		int rc;

		skip_ws(c);
		rc = parse_string(c, key, STATUS_JSON_MAX_TEXT, &klen, &ascii, &too_long);
		if (rc != 0) {
			return rc;
		}
		same = ascii && !too_long && (klen == want_len) && (memcmp(key, want, want_len) == 0);
		skip_ws(c);
		c->pos++; /* ':' */
		skip_ws(c);
		if (same) {
			matches++;
			if (matches == 1U) {
				found_pos = c->pos;
			}
		}
		rc = scan_value(c, depth + 1U, NULL);
		if (rc != 0) {
			return rc;
		}
		skip_ws(c);
		if (peek(c) == ',') {
			c->pos++;
			continue;
		}
		c->pos++; /* '}' */
		break;
	}
	if (matches == 0U) {
		return -ENOENT;
	}
	if (matches > 1U) {
		return -EINVAL;
	}
	c->pos = found_pos;
	return walk(c, depth + 1U, sg, k + 1U, out);
}

static int walk_array(struct cursor *c, unsigned int depth, const struct segments *sg, size_t k,
		      struct status_value *out)
{
	const char *digits = sg->name[k];
	size_t n = sg->len[k];
	int64_t want = 0;
	int64_t i = 0;
	int rc;

	for (size_t j = 0U; j < n; j++) {
		if (!is_digit(digits[j])) {
			return -EINVAL;
		}
		want = (want * 10) + (digits[j] - '0');
		if (want > INT32_MAX_VALUE) {
			return -EINVAL;
		}
	}
	if ((n > 1U) && (digits[0] == '0')) {
		return -EINVAL;
	}

	c->pos++; /* '[' */
	skip_ws(c);
	if (peek(c) == ']') {
		return -ENOENT;
	}
	for (;;) {
		skip_ws(c);
		if (i == want) {
			return walk(c, depth + 1U, sg, k + 1U, out);
		}
		rc = scan_value(c, depth + 1U, NULL);
		if (rc != 0) {
			return rc;
		}
		i++;
		skip_ws(c);
		if (peek(c) == ',') {
			c->pos++;
			continue;
		}
		return -ENOENT; /* ']' reached: the index is past the end */
	}
}

static int walk(struct cursor *c, unsigned int depth, const struct segments *sg, size_t k,
		struct status_value *out)
{
	char ch;

	skip_ws(c);
	ch = peek(c);
	if (k == sg->count) {
		return scan_value(c, depth, out);
	}
	if (ch == '{') {
		return walk_object(c, depth, sg, k, out);
	}
	if (ch == '[') {
		return walk_array(c, depth, sg, k, out);
	}
	return -ENOENT; /* a scalar with segments left */
}

int status_json_extract(const char *text, size_t len, const char *pointer, struct status_value *out)
{
	struct segments sg;
	struct cursor c;
	int rc;

	if ((text == NULL) || (out == NULL)) {
		return -EINVAL;
	}
	if (len > STATUS_JSON_MAX_INPUT) {
		return -EMSGSIZE;
	}
	rc = parse_pointer(pointer, &sg);
	if (rc != 0) {
		return rc;
	}

	c.s = text;
	c.n = len;
	c.pos = 0U;
	skip_ws(&c);
	rc = scan_value(&c, 1U, NULL); /* whole document: syntax, depth and key rules */
	if (rc != 0) {
		return rc;
	}
	skip_ws(&c);
	if (!at_end(&c)) {
		return -EINVAL;
	}

	(void)memset(out, 0, sizeof(*out));
	out->type = STATUS_VALUE_NULL;
	c.pos = 0U;
	return walk(&c, 1U, &sg, 0U, out);
}
