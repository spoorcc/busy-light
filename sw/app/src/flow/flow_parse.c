/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The text form of a flow to a document, see flow_parse.h.
 *
 * check_syntax() reads the whole text once: after it the text is well-formed, at most
 * FLOW_DEPTH_MAX deep, and every string and number is legal. The functions after it therefore
 * only ask what a value is, never whether the text goes on correctly.
 */
#include "flow_parse.h"

#include <errno.h>
#include <string.h>

#include "flow_desc.h"
#include "flow_validate.h"

#define PARAMS_MAX 8U /* more than the parameters of any node type */

enum tok_kind {
	TOK_END,
	TOK_OBJECT,
	TOK_OBJECT_END,
	TOK_ARRAY,
	TOK_ARRAY_END,
	TOK_COLON,
	TOK_COMMA,
	TOK_STRING,
	TOK_INT,
	TOK_TRUE,
	TOK_FALSE
};

struct tok {
	enum tok_kind kind;
	uint16_t start;	  /* offset of the first byte */
	uint16_t next;	  /* offset after the token */
	const char *text; /* of a string, without the quotes */
	uint16_t len;
	int32_t num;
};

struct parser {
	const char *text;
	uint16_t len;
	struct flow_doc *doc;
	struct flow_error *err;
};

static int fail(struct parser *p, struct flow_error what)
{
	*p->err = what;
	return -EINVAL;
}

/* ---- tokens ---- */

/* The length of the UTF-8 sequence at s, or 0 when it is wrong (overlong, surrogate, cut off). */
static uint16_t utf8_len(const uint8_t *s, uint16_t left)
{
	uint8_t lo = 0x80U;
	uint8_t hi = 0xBFU;
	uint16_t n;

	if ((s[0] >= 0xC2U) && (s[0] <= 0xDFU)) {
		n = 2U;
	} else if ((s[0] & 0xF0U) == 0xE0U) {
		n = 3U;
		lo = (s[0] == 0xE0U) ? 0xA0U : 0x80U;
		hi = (s[0] == 0xEDU) ? 0x9FU : 0xBFU;
	} else if ((s[0] >= 0xF0U) && (s[0] <= 0xF4U)) {
		n = 4U;
		lo = (s[0] == 0xF0U) ? 0x90U : 0x80U;
		hi = (s[0] == 0xF4U) ? 0x8FU : 0xBFU;
	} else {
		return 0U;
	}
	if ((n > left) || (s[1] < lo) || (s[1] > hi)) {
		return 0U;
	}
	for (uint16_t i = 2U; i < n; i++) {
		if ((s[i] & 0xC0U) != 0x80U) {
			return 0U;
		}
	}
	return n;
}

static enum flow_err read_string(const struct parser *p, struct tok *t)
{
	uint16_t i = (uint16_t)(t->start + 1U);

	while ((i < p->len) && (p->text[i] != '"')) {
		uint8_t c = (uint8_t)p->text[i];
		uint16_t n = 1U;

		if (c == (uint8_t)'\\') {
			t->next = i;
			return FLOW_ERR_SYNTAX;
		}
		if (c >= 0x80U) {
			n = utf8_len((const uint8_t *)&p->text[i], (uint16_t)(p->len - i));
		}
		if (n == 0U) {
			t->next = i;
			return FLOW_ERR_UTF8;
		}
		i = (uint16_t)(i + n);
	}
	t->next = i;
	if (i >= p->len) {
		return FLOW_ERR_SYNTAX;
	}
	t->kind = TOK_STRING;
	t->text = &p->text[t->start + 1U];
	t->len = (uint16_t)(i - t->start - 1U);
	t->next = (uint16_t)(i + 1U);
	return FLOW_OK;
}

static bool in_number(char c)
{
	return ((c >= '0') && (c <= '9')) || (c == '.') || (c == 'e') || (c == 'E') || (c == '+') ||
	       (c == '-');
}

static enum flow_err read_number(const struct parser *p, struct tok *t)
{
	bool negative = p->text[t->start] == '-';
	uint16_t first = (uint16_t)(t->start + (negative ? 1U : 0U));
	uint16_t i = first;
	int64_t v = 0;

	while ((i < p->len) && (p->text[i] >= '0') && (p->text[i] <= '9') &&
	       (v <= (int64_t)INT32_MAX + 1)) {
		v = (v * 10) + (p->text[i] - '0');
		i++;
	}
	v = negative ? -v : v;
	t->next = i;
	if ((i == first) || ((i < p->len) && in_number(p->text[i])) ||
	    ((p->text[first] == '0') && (((i - first) > 1) || negative)) || (v > INT32_MAX) ||
	    (v < INT32_MIN)) {
		return FLOW_ERR_NUMBER;
	}
	t->kind = TOK_INT;
	t->num = (int32_t)v;
	return FLOW_OK;
}

static enum flow_err read_word(const struct parser *p, struct tok *t)
{
	uint16_t left = (uint16_t)(p->len - t->start);

	if ((left >= 4U) && (memcmp(&p->text[t->start], "true", 4U) == 0)) {
		t->kind = TOK_TRUE;
		t->next = (uint16_t)(t->start + 4U);
	} else if ((left >= 5U) && (memcmp(&p->text[t->start], "false", 5U) == 0)) {
		t->kind = TOK_FALSE;
		t->next = (uint16_t)(t->start + 5U);
	} else {
		return FLOW_ERR_SYNTAX;
	}
	return FLOW_OK;
}

/* The token at or after pos. After an error t->next is the offset of the wrong byte. */
static enum flow_err read_tok(const struct parser *p, uint16_t pos, struct tok *t)
{
	static const char marks[] = "{}[]:,";
	const char *mark;

	while ((pos < p->len) && ((p->text[pos] == ' ') || (p->text[pos] == '\t') ||
				  (p->text[pos] == '\n') || (p->text[pos] == '\r'))) {
		pos++;
	}
	*t = (struct tok){.kind = TOK_END, .start = pos, .next = pos, .text = p->text};
	if (pos == p->len) {
		return FLOW_OK;
	}
	if (p->text[pos] == '"') {
		return read_string(p, t);
	}
	if ((p->text[pos] == '-') || ((p->text[pos] >= '0') && (p->text[pos] <= '9'))) {
		return read_number(p, t);
	}
	mark = memchr(marks, p->text[pos], sizeof(marks) - 1U);
	if (mark == NULL) {
		return read_word(p, t);
	}
	t->kind = (enum tok_kind)((int)TOK_OBJECT + (int)(mark - marks));
	t->next = (uint16_t)(pos + 1U);
	return FLOW_OK;
}

/* ---- syntax of the whole text ---- */

enum expect { WANT_VALUE, WANT_VALUE_OR_END, WANT_KEY, WANT_KEY_OR_END, WANT_COLON, WANT_COMMA };

struct nesting {
	bool object[FLOW_DEPTH_MAX];
	uint8_t depth;
};

/* What follows t, or an error. */
static enum flow_err step(struct nesting *n, enum expect *want, const struct tok *t)
{
	bool in_object = (n->depth > 0U) && n->object[n->depth - 1U];
	bool opens = (t->kind == TOK_OBJECT) || (t->kind == TOK_ARRAY);
	bool closes = t->kind == (in_object ? TOK_OBJECT_END : TOK_ARRAY_END);

	switch (*want) {
	case WANT_KEY:
	case WANT_KEY_OR_END:
		if (t->kind == TOK_STRING) {
			*want = WANT_COLON;
			return FLOW_OK;
		}
		closes = closes && (*want == WANT_KEY_OR_END);
		break;
	case WANT_COLON:
		*want = WANT_VALUE;
		return (t->kind == TOK_COLON) ? FLOW_OK : FLOW_ERR_SYNTAX;
	case WANT_COMMA:
		if (t->kind == TOK_COMMA) {
			*want = in_object ? WANT_KEY : WANT_VALUE;
			return FLOW_OK;
		}
		break;
	case WANT_VALUE:
	case WANT_VALUE_OR_END:
	default:
		if (opens) {
			if (n->depth == FLOW_DEPTH_MAX) {
				return FLOW_ERR_DEPTH;
			}
			n->object[n->depth] = t->kind == TOK_OBJECT;
			n->depth++;
			*want = (t->kind == TOK_OBJECT) ? WANT_KEY_OR_END : WANT_VALUE_OR_END;
			return FLOW_OK;
		}
		if (t->kind >= TOK_STRING) {
			*want = WANT_COMMA;
			return FLOW_OK;
		}
		closes = closes && (*want == WANT_VALUE_OR_END);
		break;
	}
	if (!closes) {
		return FLOW_ERR_SYNTAX;
	}
	n->depth--;
	*want = WANT_COMMA;
	return FLOW_OK;
}

static int check_syntax(struct parser *p)
{
	struct nesting n = {.depth = 0U};
	enum expect want = WANT_VALUE;
	uint16_t pos = 0U;
	struct tok t;

	do {
		enum flow_err rc = read_tok(p, pos, &t);

		if (rc != FLOW_OK) {
			return fail(p, (struct flow_error){rc, FLOW_NO_NODE, t.next});
		}
		if ((pos == 0U) && (t.kind != TOK_OBJECT)) {
			rc = FLOW_ERR_SYNTAX;
		} else {
			rc = step(&n, &want, &t);
		}
		if (rc != FLOW_OK) {
			return fail(p, (struct flow_error){rc, FLOW_NO_NODE, t.start});
		}
		pos = t.next;
	} while (n.depth > 0U);
	if ((read_tok(p, pos, &t) != FLOW_OK) || (t.kind != TOK_END)) {
		return fail(p, (struct flow_error){FLOW_ERR_SYNTAX, FLOW_NO_NODE, t.start});
	}
	return 0;
}

/* ---- walking well-formed text ---- */

static struct tok tok_at(const struct parser *p, uint16_t pos)
{
	struct tok t;

	(void)read_tok(p, pos, &t); /* cannot fail after check_syntax */
	return t;
}

/* The offset after the value that starts with t. */
static uint16_t skip(const struct parser *p, struct tok t)
{
	uint8_t depth = 0U;

	for (;;) {
		if ((t.kind == TOK_OBJECT) || (t.kind == TOK_ARRAY)) {
			depth++;
		} else if ((t.kind == TOK_OBJECT_END) || (t.kind == TOK_ARRAY_END)) {
			depth--;
		} else {
			/* a value, a colon or a comma */
		}
		if (depth == 0U) {
			return t.next;
		}
		t = tok_at(p, t.next);
	}
}

/*
 * The next element of the array or object that contains *pos. *pos starts after the opening
 * bracket. False at the end. For an object *t is the key.
 */
static bool next_item(const struct parser *p, uint16_t *pos, struct tok *t)
{
	*t = tok_at(p, *pos);
	if (t->kind == TOK_COMMA) {
		*t = tok_at(p, t->next);
	}
	*pos = t->next;
	return (t->kind != TOK_ARRAY_END) && (t->kind != TOK_OBJECT_END);
}

/* The value after a key; *pos becomes the offset after the value. */
static struct tok value_of(const struct parser *p, const struct tok *key, uint16_t *pos)
{
	struct tok colon = tok_at(p, key->next);
	struct tok value = tok_at(p, colon.next);

	*pos = skip(p, value);
	return value;
}

/* ---- top level ---- */

static int copy_text(struct parser *p, const struct tok *t, enum flow_charset cs, char *out,
		     size_t max)
{
	if (t->kind != TOK_STRING) {
		return fail(p, (struct flow_error){FLOW_ERR_TYPE, FLOW_NO_NODE, t->start});
	}
	if (t->len > max) {
		return fail(p, (struct flow_error){FLOW_ERR_LIMIT_STRING, FLOW_NO_NODE, t->start});
	}
	if (!flow_charset_ok(cs, t->text, t->len)) {
		return fail(p, (struct flow_error){FLOW_ERR_CHARSET, FLOW_NO_NODE, t->start});
	}
	flow_copy(out, t->len, t->text);
	out[t->len] = '\0';
	return 0;
}

static int read_states(struct parser *p, const struct tok *array)
{
	uint16_t pos = array->next;
	struct tok t;

	if (array->kind != TOK_ARRAY) {
		return fail(p, (struct flow_error){FLOW_ERR_TYPE, FLOW_NO_NODE, array->start});
	}
	while (next_item(p, &pos, &t)) {
		if (p->doc->n_states == FLOW_STATES_MAX) {
			return fail(
			    p, (struct flow_error){FLOW_ERR_LIMIT_ROWS, FLOW_NO_NODE, t.start});
		}
		if (copy_text(p, &t, FLOW_CS_ID, p->doc->state_name[p->doc->n_states],
			      FLOW_ID_MAX) != 0) {
			return -EINVAL;
		}
		p->doc->n_states++;
	}
	return 0;
}

/* id and type; the parameters are read when all states are known. */
static int read_node(struct parser *p, const struct tok *object)
{
	static const char *const keys[] = {"id", "type", "params"};
	struct flow_node *node = &p->doc->nodes[p->doc->n_nodes];
	uint16_t pos = object->next;
	uint32_t seen = 0U;
	struct tok key;

	if (object->kind != TOK_OBJECT) {
		return fail(p, (struct flow_error){FLOW_ERR_TYPE, FLOW_NO_NODE, object->start});
	}
	node->src_off = object->start;
	while (next_item(p, &pos, &key)) {
		struct tok value = value_of(p, &key, &pos);
		uint8_t k = 0U;

		while ((k < 3U) && !flow_name_is(keys[k], key.text, key.len)) {
			k++;
		}
		if (k == 3U) {
			return fail(p, (struct flow_error){FLOW_ERR_UNKNOWN_KEY, p->doc->n_nodes,
							   key.start});
		}
		if ((seen & ((uint32_t)1U << k)) != 0U) {
			return fail(
			    p, (struct flow_error){FLOW_ERR_DUP_KEY, p->doc->n_nodes, key.start});
		}
		seen |= (uint32_t)1U << k;
		if (k == 0U) {
			if (copy_text(p, &value, FLOW_CS_ID, node->id, FLOW_ID_MAX) != 0) {
				p->err->node = p->doc->n_nodes;
				return -EINVAL;
			}
		} else if (value.kind != ((k == 1U) ? TOK_STRING : TOK_OBJECT)) {
			return fail(
			    p, (struct flow_error){FLOW_ERR_TYPE, p->doc->n_nodes, value.start});
		} else if (k == 1U) {
			node->type = flow_type_of(value.text, value.len);
			if (node->type == 0U) {
				return fail(p, (struct flow_error){FLOW_ERR_UNKNOWN_NODE,
								   p->doc->n_nodes, value.start});
			}
		} else {
			/* params: see read_params */
		}
	}
	return ((seen & 3U) == 3U)
		   ? 0
		   : fail(p, (struct flow_error){FLOW_ERR_SCHEMA, p->doc->n_nodes, object->start});
}

static int read_nodes(struct parser *p, const struct tok *array)
{
	uint16_t pos = array->next;
	struct tok t;

	if (array->kind != TOK_ARRAY) {
		return fail(p, (struct flow_error){FLOW_ERR_TYPE, FLOW_NO_NODE, array->start});
	}
	while (next_item(p, &pos, &t)) {
		if (p->doc->n_nodes == CONFIG_LUMNAL_FLOW_NODES_MAX) {
			return fail(
			    p, (struct flow_error){FLOW_ERR_LIMIT_NODES, FLOW_NO_NODE, t.start});
		}
		if (read_node(p, &t) != 0) {
			return -EINVAL;
		}
		p->doc->n_nodes++;
		pos = skip(p, t);
	}
	return 0;
}

/* The place of each wire; the names are read when all nodes are known. */
static int find_wires(struct parser *p, const struct tok *array)
{
	uint16_t pos = array->next;
	struct tok t;

	if (array->kind != TOK_ARRAY) {
		return fail(p, (struct flow_error){FLOW_ERR_TYPE, FLOW_NO_NODE, array->start});
	}
	while (next_item(p, &pos, &t)) {
		if (p->doc->n_wires == CONFIG_LUMNAL_FLOW_WIRES_MAX) {
			return fail(
			    p, (struct flow_error){FLOW_ERR_LIMIT_WIRES, FLOW_NO_NODE, t.start});
		}
		p->doc->wires[p->doc->n_wires].src_off = t.start;
		p->doc->n_wires++;
		pos = skip(p, t);
	}
	return 0;
}

enum top_key {
	KEY_SCHEMA,
	KEY_NAME,
	KEY_DESCRIPTION,
	KEY_AUTHOR,
	KEY_LICENCE,
	KEY_VERSION,
	KEY_STATES,
	KEY_NODES,
	KEY_WIRES,
	KEY_COUNT
};
#define KEYS_REQUIRED                                                                              \
	(((uint32_t)1U << KEY_SCHEMA) | ((uint32_t)1U << KEY_NAME) | ((uint32_t)1U << KEY_NODES) | \
	 ((uint32_t)1U << KEY_WIRES))

static int read_top_value(struct parser *p, enum top_key key, const struct tok *value)
{
	struct flow_doc *doc = p->doc;

	switch (key) {
	case KEY_SCHEMA:
		if (value->kind != TOK_STRING) {
			return fail(p,
				    (struct flow_error){FLOW_ERR_TYPE, FLOW_NO_NODE, value->start});
		}
		return flow_name_is(FLOW_SCHEMA, value->text, value->len)
			   ? 0
			   : fail(p,
				  (struct flow_error){FLOW_ERR_SCHEMA, FLOW_NO_NODE, value->start});
	case KEY_NAME:
		return copy_text(p, value, FLOW_CS_DISPLAY, doc->name, FLOW_NAME_MAX);
	case KEY_DESCRIPTION:
		return copy_text(p, value, FLOW_CS_DISPLAY, doc->description, FLOW_DESCR_MAX);
	case KEY_AUTHOR:
		return copy_text(p, value, FLOW_CS_DISPLAY, doc->author, FLOW_NAME_MAX);
	case KEY_LICENCE:
		return copy_text(p, value, FLOW_CS_DISPLAY, doc->licence, FLOW_NAME_MAX);
	case KEY_VERSION:
		return copy_text(p, value, FLOW_CS_DISPLAY, doc->version, FLOW_VERSION_MAX);
	case KEY_STATES:
		return read_states(p, value);
	case KEY_NODES:
		return read_nodes(p, value);
	case KEY_WIRES:
	case KEY_COUNT:
	default:
		return find_wires(p, value);
	}
}

static int read_top(struct parser *p)
{
	static const char *const keys[] = {"schema",  "name",	"description", "author", "licence",
					   "version", "states", "nodes",       "wires"};
	uint16_t pos = tok_at(p, 0U).next;
	uint32_t seen = 0U;
	struct tok key;

	while (next_item(p, &pos, &key)) {
		struct tok value = value_of(p, &key, &pos);
		uint8_t k = 0U;

		while ((k < (uint8_t)KEY_COUNT) && !flow_name_is(keys[k], key.text, key.len)) {
			k++;
		}
		if (k == (uint8_t)KEY_COUNT) {
			return fail(
			    p, (struct flow_error){FLOW_ERR_UNKNOWN_KEY, FLOW_NO_NODE, key.start});
		}
		if ((seen & ((uint32_t)1U << k)) != 0U) {
			return fail(p,
				    (struct flow_error){FLOW_ERR_DUP_KEY, FLOW_NO_NODE, key.start});
		}
		seen |= (uint32_t)1U << k;
		if (read_top_value(p, (enum top_key)k, &value) != 0) {
			return -EINVAL;
		}
	}
	if (((seen & KEYS_REQUIRED) != KEYS_REQUIRED) || (p->doc->name[0] == '\0') ||
	    (p->doc->n_nodes == 0U)) {
		return fail(p, (struct flow_error){FLOW_ERR_SCHEMA, FLOW_NO_NODE, 0U});
	}
	return 0;
}

/* ---- parameters ---- */

static enum flow_err put(struct flow_doc *doc, const void *bytes, size_t n)
{
	if (n > (sizeof(doc->pool) - doc->pool_len)) {
		return FLOW_ERR_LIMIT_POOL;
	}
	flow_copy(&doc->pool[doc->pool_len], n, bytes);
	doc->pool_len = (uint16_t)(doc->pool_len + n);
	return FLOW_OK;
}

static enum flow_err put_byte(struct flow_doc *doc, uint8_t b) { return put(doc, &b, 1U); }

static int hex_digit(char c)
{
	if ((c >= '0') && (c <= '9')) {
		return c - '0';
	}
	return ((c >= 'a') && (c <= 'f')) ? (c - 'a' + 10) : -1;
}

static enum flow_err put_colour(struct flow_doc *doc, const struct tok *t)
{
	uint8_t c[FLOW_COLOUR_LEN] = {FLOW_COLOUR_NONE, 0U, 0U, 0U};

	if (t->kind != TOK_STRING) {
		return FLOW_ERR_TYPE;
	}
	if (flow_name_is("none", t->text, t->len)) {
		return put(doc, c, sizeof(c));
	}
	c[0] = FLOW_COLOUR_RGB;
	for (uint8_t i = 0U; i < FLOW_N_COLOURS; i++) {
		if (flow_name_is(flow_colours[i].name, t->text, t->len)) {
			c[1] = flow_colours[i].r;
			c[2] = flow_colours[i].g;
			c[3] = flow_colours[i].b;
			return put(doc, c, sizeof(c));
		}
	}
	if ((t->len != 7U) || (t->text[0] != '#')) {
		return FLOW_ERR_PARAM_RANGE;
	}
	for (uint8_t i = 0U; i < 3U; i++) {
		int hi = hex_digit(t->text[1U + (2U * i)]);
		int lo = hex_digit(t->text[2U + (2U * i)]);

		if ((hi < 0) || (lo < 0)) {
			return FLOW_ERR_PARAM_RANGE;
		}
		c[1U + i] = (uint8_t)((hi * 16) + lo);
	}
	return put(doc, c, sizeof(c));
}

static enum flow_err put_const(struct flow_doc *doc, const struct tok *t)
{
	uint8_t b[5] = {FLOW_TAG_NUMBER, 0U, 0U, 0U, 0U};
	enum flow_err rc;

	if (t->kind == TOK_INT) {
		flow_put_le32(&b[1], t->num);
		return put(doc, b, sizeof(b));
	}
	if (t->kind == TOK_STRING) {
		if (t->len > FLOW_TEXT_MAX) {
			return FLOW_ERR_LIMIT_STRING;
		}
		b[0] = FLOW_TAG_TEXT;
		b[1] = (uint8_t)t->len;
		rc = put(doc, b, 2U);
		return (rc == FLOW_OK) ? put(doc, t->text, t->len) : rc;
	}
	if ((t->kind != TOK_TRUE) && (t->kind != TOK_FALSE)) {
		return FLOW_ERR_TYPE;
	}
	b[0] = FLOW_TAG_BOOL;
	b[1] = (t->kind == TOK_TRUE) ? 1U : 0U;
	return put(doc, b, 2U);
}

static enum flow_err put_state(struct flow_doc *doc, const struct tok *t)
{
	int id;

	if (t->kind != TOK_STRING) {
		return FLOW_ERR_TYPE;
	}
	id = flow_state_id(doc, t->text, t->len);
	return (id < 0) ? FLOW_ERR_STATE_NAME : put_byte(doc, (uint8_t)id);
}

/* One pair of map_state or map_colour. */
static enum flow_err put_row(struct parser *p, const struct tok *row, bool to_state)
{
	uint16_t pos = row->next;
	enum flow_err rc;
	struct tok key;
	struct tok value;
	struct tok end;

	if ((row->kind != TOK_ARRAY) || !next_item(p, &pos, &key)) {
		return FLOW_ERR_TYPE;
	}
	pos = skip(p, key);
	if (!next_item(p, &pos, &value)) {
		return FLOW_ERR_TYPE;
	}
	pos = skip(p, value);
	if (next_item(p, &pos, &end)) {
		return FLOW_ERR_TYPE;
	}
	rc = to_state ? put_const(p->doc, &key) : put_state(p->doc, &key);
	if (rc != FLOW_OK) {
		return rc;
	}
	return to_state ? put_state(p->doc, &value) : put_colour(p->doc, &value);
}

/* A count byte and the elements of stops or rows. */
static enum flow_err put_list(struct parser *p, uint8_t kind, const struct tok *array)
{
	bool stops = kind == (uint8_t)FLOW_K_STOPS;
	uint8_t max = stops ? FLOW_STOPS_MAX : FLOW_ROWS_MAX;
	uint16_t count_at = p->doc->pool_len;
	uint16_t pos = array->next;
	uint8_t count = 0U;
	enum flow_err rc;
	struct tok t;

	if (array->kind != TOK_ARRAY) {
		return FLOW_ERR_TYPE;
	}
	rc = put_byte(p->doc, 0U);
	while ((rc == FLOW_OK) && next_item(p, &pos, &t)) {
		if (count == max) {
			return stops ? FLOW_ERR_PARAM_RANGE : FLOW_ERR_LIMIT_ROWS;
		}
		rc = stops ? put_colour(p->doc, &t)
			   : put_row(p, &t, kind == (uint8_t)FLOW_K_ROWS_STATE);
		count++;
		pos = skip(p, t);
	}
	if (rc == FLOW_OK) {
		p->doc->pool[count_at] = count;
	}
	return rc;
}

static enum flow_err put_enum(struct flow_doc *doc, const struct flow_param_desc *desc,
			      const struct tok *t)
{
	if (t->kind != TOK_STRING) {
		return FLOW_ERR_TYPE;
	}
	for (int32_t i = 0; i <= desc->hi; i++) {
		if (flow_name_is(desc->names[i], t->text, t->len)) {
			return put_byte(doc, (uint8_t)i);
		}
	}
	return FLOW_ERR_PARAM_RANGE;
}

static enum flow_err put_value(struct parser *p, const struct flow_param_desc *desc,
			       const struct tok *t)
{
	uint8_t num[4];

	switch ((enum flow_param_kind)desc->kind) {
	case FLOW_K_INT:
		if (t->kind != TOK_INT) {
			return FLOW_ERR_TYPE;
		}
		flow_put_le32(num, t->num);
		return put(p->doc, num, sizeof(num));
	case FLOW_K_BOOL:
		if ((t->kind != TOK_TRUE) && (t->kind != TOK_FALSE)) {
			return FLOW_ERR_TYPE;
		}
		return put_byte(p->doc, (t->kind == TOK_TRUE) ? 1U : 0U);
	case FLOW_K_ENUM:
		return put_enum(p->doc, desc, t);
	case FLOW_K_CONST:
		return put_const(p->doc, t);
	case FLOW_K_COLOUR:
	case FLOW_K_COLOUR_ANY:
		return put_colour(p->doc, t);
	case FLOW_K_STOPS:
	case FLOW_K_ROWS_STATE:
	case FLOW_K_ROWS_COLOUR:
		return put_list(p, desc->kind, t);
	case FLOW_K_URL:
	case FLOW_K_POINTER:
	case FLOW_K_SLOT:
	default:
		if (t->kind != TOK_STRING) {
			return FLOW_ERR_TYPE;
		}
		if (t->len > FLOW_URL_MAX) { /* the longest text; the exact limits follow */
			return (desc->kind == (uint8_t)FLOW_K_SLOT) ? FLOW_ERR_SLOT
								    : FLOW_ERR_LIMIT_STRING;
		}
		return put(p->doc, t->text, t->len);
	}
}

/* One pool record: parameter id, length, value. */
static enum flow_err put_param(struct parser *p, const struct flow_param_desc *desc, uint8_t index,
			       const struct tok *t)
{
	struct flow_doc *doc = p->doc;
	uint8_t head[FLOW_REC_HEAD] = {(uint8_t)(index + 1U), 0U, 0U};
	uint16_t at = doc->pool_len;
	uint16_t value;
	enum flow_err rc = put(doc, head, sizeof(head));

	if (rc == FLOW_OK) {
		rc = put_value(p, desc, t);
	}
	if (rc != FLOW_OK) {
		return rc;
	}
	value = (uint16_t)(at + FLOW_REC_HEAD);
	flow_put_le16(&doc->pool[at + 1U], (uint16_t)(doc->pool_len - value));
	return flow_param_check(doc, desc, &doc->pool[value], (uint16_t)(doc->pool_len - value));
}

/* The params object of a node; kind TOK_END when the node has none. */
static struct tok find_params(const struct parser *p, uint16_t object)
{
	uint16_t pos = tok_at(p, object).next;
	struct tok key;

	while (next_item(p, &pos, &key)) {
		struct tok value = value_of(p, &key, &pos);

		if (flow_name_is("params", key.text, key.len)) {
			return value;
		}
	}
	return (struct tok){.kind = TOK_END};
}

static int read_params(struct parser *p, uint16_t n)
{
	struct flow_node *node = &p->doc->nodes[n];
	const struct flow_node_desc *desc = flow_desc(node->type);
	struct tok value[PARAMS_MAX] = {{.kind = TOK_END}};
	struct tok params = find_params(p, node->src_off);
	uint16_t pos = params.next;
	struct tok key;

	node->params_off = p->doc->pool_len;
	while ((params.kind == TOK_OBJECT) && next_item(p, &pos, &key)) {
		uint8_t k = 0U;

		while ((k < desc->n_params) &&
		       !flow_name_is(desc->params[k].name, key.text, key.len)) {
			k++;
		}
		if (k == desc->n_params) {
			return fail(p, (struct flow_error){FLOW_ERR_UNKNOWN_KEY, n, key.start});
		}
		if (value[k].kind != TOK_END) {
			return fail(p, (struct flow_error){FLOW_ERR_DUP_KEY, n, key.start});
		}
		value[k] = value_of(p, &key, &pos);
	}
	for (uint8_t k = 0U; k < desc->n_params; k++) {
		enum flow_err rc = (value[k].kind == TOK_END)
				       ? FLOW_OK
				       : put_param(p, &desc->params[k], k, &value[k]);

		if (rc != FLOW_OK) {
			return fail(p, (struct flow_error){rc, n, value[k].start});
		}
	}
	node->params_len = (uint16_t)(p->doc->pool_len - node->params_off);
	return 0;
}

/* ---- wires ---- */

struct end {
	uint8_t node;
	uint8_t port;
};

/* "node.port" */
static enum flow_err read_end(const struct parser *p, const struct tok *t, struct end *end)
{
	const struct flow_node_desc *desc;
	size_t id_len = 0U;

	while ((id_len < t->len) && (t->text[id_len] != '.')) {
		id_len++;
	}
	if (id_len == t->len) {
		return FLOW_ERR_SYNTAX;
	}
	for (uint16_t n = 0U; n < p->doc->n_nodes; n++) {
		if (flow_name_is(p->doc->nodes[n].id, t->text, id_len)) {
			desc = flow_desc(p->doc->nodes[n].type);
			for (uint8_t i = 0U; i < (desc->n_in + desc->n_out); i++) {
				if (flow_name_is(desc->ports[i].name, &t->text[id_len + 1U],
						 t->len - id_len - 1U)) {
					*end = (struct end){(uint8_t)n, i};
					return FLOW_OK;
				}
			}
			return FLOW_ERR_UNKNOWN_PORT;
		}
	}
	return FLOW_ERR_UNKNOWN_ID;
}

static int read_wire(struct parser *p, struct flow_wire *wire)
{
	struct tok pair = tok_at(p, wire->src_off);
	uint16_t pos = pair.next;
	enum flow_err rc = FLOW_ERR_SYNTAX;
	struct tok from;
	struct tok to;
	struct tok more;
	struct end a = {0U, 0U};
	struct end b = {0U, 0U};

	/* a string is one token, so the elements need no skip; another value is refused here */
	if ((pair.kind == TOK_ARRAY) && next_item(p, &pos, &from) && (from.kind == TOK_STRING) &&
	    next_item(p, &pos, &to) && (to.kind == TOK_STRING) && !next_item(p, &pos, &more)) {
		rc = read_end(p, &from, &a);
		rc = (rc == FLOW_OK) ? read_end(p, &to, &b) : rc;
	}
	if (rc != FLOW_OK) {
		return fail(p, (struct flow_error){rc, FLOW_NO_NODE, wire->src_off});
	}
	wire->from_node = a.node;
	wire->from_port = a.port;
	wire->to_node = b.node;
	wire->to_port = b.port;
	return 0;
}

int flow_parse(const char *text, size_t len, struct flow_doc *out, struct flow_error *err)
{
	struct parser p = {.text = text, .len = 0U, .doc = out, .err = err};

	*err = (struct flow_error){FLOW_OK, FLOW_NO_NODE, 0U};
	flow_clear(out, sizeof(*out));
	if (len > FLOW_FILE_MAX) {
		return fail(&p, (struct flow_error){FLOW_ERR_SIZE, FLOW_NO_NODE, FLOW_FILE_MAX});
	}
	p.len = (uint16_t)len;
	if ((check_syntax(&p) != 0) || (read_top(&p) != 0) ||
	    (flow_validate_states(out, err) != 0)) {
		return -EINVAL;
	}
	for (uint16_t n = 0U; n < out->n_nodes; n++) {
		if (read_params(&p, n) != 0) {
			return -EINVAL;
		}
	}
	if (flow_validate_nodes(out, err) != 0) {
		return -EINVAL;
	}
	for (uint16_t w = 0U; w < out->n_wires; w++) {
		if (read_wire(&p, &out->wires[w]) != 0) {
			return -EINVAL;
		}
	}
	return 0;
}
