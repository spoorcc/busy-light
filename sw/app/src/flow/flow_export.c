/* SPDX-License-Identifier: Apache-2.0 */
/* The canonical text and the stored form of a flow, see flow_export.h. */
#include "flow_export.h"

#include <errno.h>
#include <string.h>

#include "flow_desc.h"
#include "flow_validate.h"

#define SCHEMA_NUMBER 1U
#define CRC_POLY 0xEDB88320U

static const uint8_t magic[4] = {(uint8_t)'L', (uint8_t)'F', (uint8_t)'L', (uint8_t)'1'};

/* ---- a buffer that only counts after it is full ---- */

struct out {
	uint8_t *buf;
	size_t cap;
	size_t len;
};

static void put(struct out *o, const void *bytes, size_t n)
{
	if ((o->len <= o->cap) && (n <= (o->cap - o->len))) {
		flow_copy(&o->buf[o->len], n, bytes);
	}
	o->len += n;
}

static int finish(const struct out *o, size_t *len)
{
	*len = o->len;
	return (o->len <= o->cap) ? 0 : -ENOSPC;
}

/* ---- text ---- */

static void put_str(struct out *o, const char *s) { put(o, s, strlen(s)); }

static void put_quoted(struct out *o, const char *s, size_t n)
{
	put_str(o, "\"");
	put(o, s, n);
	put_str(o, "\"");
}

static void put_name(struct out *o, const char *s) { put_quoted(o, s, strlen(s)); }

static void put_int(struct out *o, int32_t v)
{
	char digits[10];
	size_t i = sizeof(digits);
	uint32_t u = (v < 0) ? (0U - (uint32_t)v) : (uint32_t)v;

	do {
		i--;
		digits[i] = (char)('0' + (char)(u % 10U));
		u /= 10U;
	} while (u > 0U);
	if (v < 0) {
		put_str(o, "-");
	}
	put(o, &digits[i], sizeof(digits) - i);
}

static void put_colour(struct out *o, const uint8_t *c)
{
	static const char hex[] = "0123456789abcdef";
	char text[7] = {'#'};

	if (c[0] == FLOW_COLOUR_NONE) {
		put_name(o, "none");
		return;
	}
	for (uint8_t i = 0U; i < FLOW_N_COLOURS; i++) {
		if ((flow_colours[i].r == c[1]) && (flow_colours[i].g == c[2]) &&
		    (flow_colours[i].b == c[3])) {
			put_name(o, flow_colours[i].name);
			return;
		}
	}
	for (uint8_t i = 0U; i < 3U; i++) {
		text[1U + (2U * i)] = hex[c[1U + i] >> 4];
		text[2U + (2U * i)] = hex[c[1U + i] & 0x0FU];
	}
	put_quoted(o, text, sizeof(text));
}

/* Returns the length of the constant. */
static uint16_t put_const(struct out *o, const uint8_t *p, uint16_t max)
{
	if (p[0] == FLOW_TAG_NUMBER) {
		put_int(o, flow_get_le32(&p[1]));
	} else if (p[0] == FLOW_TAG_TEXT) {
		put_quoted(o, (const char *)&p[2], p[1]);
	} else {
		put_str(o, (p[1] != 0U) ? "true" : "false");
	}
	return flow_const_len(p, max);
}

static void put_rows(struct out *o, const struct flow_doc *doc, bool to_state,
		     const struct flow_rec *rec)
{
	uint16_t pos = 1U;

	put_str(o, "[");
	for (uint8_t i = 0U; i < rec->value[0]; i++) {
		put_str(o, (i == 0U) ? "[" : ",[");
		if (to_state) {
			pos = (uint16_t)(pos + put_const(o, &rec->value[pos],
							 (uint16_t)(rec->len - pos)));
			put_str(o, ",");
			put_name(o, flow_state_text(doc, rec->value[pos]));
			pos++;
		} else {
			put_name(o, flow_state_text(doc, rec->value[pos]));
			put_str(o, ",");
			put_colour(o, &rec->value[pos + 1U]);
			pos = (uint16_t)(pos + 1U + FLOW_COLOUR_LEN);
		}
		put_str(o, "]");
	}
	put_str(o, "]");
}

static void put_value(struct out *o, const struct flow_doc *doc, const struct flow_param_desc *desc,
		      const struct flow_rec *rec)
{
	switch ((enum flow_param_kind)desc->kind) {
	case FLOW_K_INT:
		put_int(o, flow_get_le32(rec->value));
		break;
	case FLOW_K_BOOL:
		put_str(o, (rec->value[0] != 0U) ? "true" : "false");
		break;
	case FLOW_K_ENUM:
		put_name(o, desc->names[rec->value[0]]);
		break;
	case FLOW_K_CONST:
		(void)put_const(o, rec->value, rec->len);
		break;
	case FLOW_K_COLOUR:
	case FLOW_K_COLOUR_ANY:
		put_colour(o, rec->value);
		break;
	case FLOW_K_STOPS:
		put_str(o, "[");
		for (uint8_t i = 0U; i < rec->value[0]; i++) {
			put_str(o, (i == 0U) ? "" : ",");
			put_colour(o, &rec->value[1U + ((uint32_t)i * FLOW_COLOUR_LEN)]);
		}
		put_str(o, "]");
		break;
	case FLOW_K_ROWS_STATE:
	case FLOW_K_ROWS_COLOUR:
		put_rows(o, doc, desc->kind == (uint8_t)FLOW_K_ROWS_STATE, rec);
		break;
	case FLOW_K_URL:
	case FLOW_K_POINTER:
	case FLOW_K_SLOT:
	default:
		put_quoted(o, (const char *)rec->value, rec->len);
		break;
	}
}

static void put_node(struct out *o, const struct flow_doc *doc, const struct flow_node *node)
{
	const struct flow_node_desc *desc = flow_desc(node->type);
	struct flow_rec rec;
	uint16_t pos = 0U;
	bool first = true;

	put_str(o, "{\"id\":");
	put_name(o, node->id);
	put_str(o, ",\"type\":");
	put_name(o, desc->name);
	while (flow_rec_next(doc, node, &pos, &rec)) {
		put_str(o, first ? ",\"params\":{" : ",");
		first = false;
		put_name(o, desc->params[rec.param].name);
		put_str(o, ":");
		put_value(o, doc, &desc->params[rec.param], &rec);
	}
	put_str(o, first ? "}" : "}}");
}

static void put_end(struct out *o, const struct flow_doc *doc, uint8_t node, uint8_t port)
{
	put_str(o, "\"");
	put_str(o, doc->nodes[node].id);
	put_str(o, ".");
	put_str(o, flow_desc(doc->nodes[node].type)->ports[port].name);
	put_str(o, "\"");
}

static void put_member(struct out *o, const char *key, const char *text)
{
	if (text[0] != '\0') {
		put_str(o, ",");
		put_name(o, key);
		put_str(o, ":");
		put_name(o, text);
	}
}

int flow_export_text(const struct flow_doc *doc, char *buf, size_t cap, size_t *len)
{
	struct out o = {(uint8_t *)buf, cap, 0U};

	put_str(&o, "{\"schema\":\"" FLOW_SCHEMA "\"");
	put_member(&o, "name", doc->name);
	put_member(&o, "description", doc->description);
	put_member(&o, "author", doc->author);
	put_member(&o, "licence", doc->licence);
	put_member(&o, "version", doc->version);
	for (uint8_t i = 0U; i < doc->n_states; i++) {
		put_str(&o, (i == 0U) ? ",\"states\":[" : ",");
		put_name(&o, doc->state_name[i]);
	}
	put_str(&o, (doc->n_states > 0U) ? "],\"nodes\":[" : ",\"nodes\":[");
	for (uint16_t n = 0U; n < doc->n_nodes; n++) {
		put_str(&o, (n == 0U) ? "" : ",");
		put_node(&o, doc, &doc->nodes[n]);
	}
	put_str(&o, "],\"wires\":[");
	for (uint16_t w = 0U; w < doc->n_wires; w++) {
		const struct flow_wire *wire = &doc->wires[w];

		put_str(&o, (w == 0U) ? "[" : ",[");
		put_end(&o, doc, wire->from_node, wire->from_port);
		put_str(&o, ",");
		put_end(&o, doc, wire->to_node, wire->to_port);
		put_str(&o, "]");
	}
	put_str(&o, "]}\n");
	return finish(&o, len);
}

/* ---- stored form ---- */

uint32_t flow_crc32(const uint8_t *p, size_t len)
{
	uint32_t crc = 0xFFFFFFFFU;

	for (size_t i = 0U; i < len; i++) {
		crc ^= p[i];
		for (uint8_t bit = 0U; bit < 8U; bit++) {
			crc = (crc >> 1) ^ (((crc & 1U) != 0U) ? CRC_POLY : 0U);
		}
	}
	return ~crc;
}

static void put_u8(struct out *o, uint8_t v) { put(o, &v, 1U); }

static void put_u16(struct out *o, uint16_t v)
{
	uint8_t b[2];

	flow_put_le16(b, v);
	put(o, b, sizeof(b));
}

/* Text fields in a document are zero after the NUL only when a reader wrote them: pad here. */
static void put_padded(struct out *o, const char *text, size_t size)
{
	static const uint8_t zero[FLOW_DESCR_MAX + 1U] = {0};
	size_t n = strlen(text);

	put(o, text, n);
	put(o, zero, size - n);
}

int flow_export_compact(const struct flow_doc *doc, uint8_t *buf, size_t cap, size_t *len)
{
	static const uint8_t zero[FLOW_COMPACT_HEAD] = {0};
	struct out o = {buf, cap, 0U};
	uint16_t pool = 0U;

	put(&o, zero, sizeof(zero)); /* the header, filled in at the end */
	put_u16(&o, doc->n_nodes);
	put_u16(&o, doc->n_wires);
	put_u8(&o, doc->n_states);
	put(&o, zero, 3U);
	for (uint16_t n = 0U; n < doc->n_nodes; n++) {
		const struct flow_node *node = &doc->nodes[n];

		put_u8(&o, node->type);
		put_padded(&o, node->id, sizeof(node->id));
		put_u8(&o, node->n_in);
		put(&o, node->in_wire, sizeof(node->in_wire));
		put_u16(&o, pool);
		put_u16(&o, node->params_len);
		pool = (uint16_t)(pool + node->params_len);
	}
	for (uint16_t w = 0U; w < doc->n_wires; w++) {
		const uint8_t b[4] = {doc->wires[w].from_node, doc->wires[w].from_port,
				      doc->wires[w].to_node, doc->wires[w].to_port};

		put(&o, b, sizeof(b));
	}
	for (uint8_t i = 0U; i < doc->n_states; i++) {
		put_padded(&o, doc->state_name[i], sizeof(doc->state_name[i]));
	}
	put_padded(&o, doc->name, sizeof(doc->name));
	put_padded(&o, doc->description, sizeof(doc->description));
	put_padded(&o, doc->author, sizeof(doc->author));
	put_padded(&o, doc->licence, sizeof(doc->licence));
	put_padded(&o, doc->version, sizeof(doc->version));
	put_u16(&o, pool);
	for (uint16_t n = 0U; n < doc->n_nodes; n++) {
		put(&o, &doc->pool[doc->nodes[n].params_off], doc->nodes[n].params_len);
	}
	if (o.len <= cap) {
		uint32_t crc = flow_crc32(&buf[FLOW_COMPACT_HEAD], o.len - FLOW_COMPACT_HEAD);

		flow_copy(buf, sizeof(magic), magic);
		flow_put_le16(&buf[4], SCHEMA_NUMBER);
		flow_put_le32(&buf[8], (int32_t)o.len);
		flow_put_le16(&buf[12], (uint16_t)(crc & 0xFFFFU));
		flow_put_le16(&buf[14], (uint16_t)(crc >> 16));
	}
	return finish(&o, len);
}

struct in {
	const uint8_t *buf;
	size_t len;
	size_t pos;
	bool ok; /* false after a read over the end or a wrong field */
};

/* n bytes, or NULL (and ok false) when they are not there. */
static const uint8_t *get(struct in *i, size_t n)
{
	const uint8_t *p = &i->buf[i->pos];

	if (!i->ok || (n > (i->len - i->pos))) {
		i->ok = false;
		return NULL;
	}
	i->pos += n;
	return p;
}

static uint8_t get_u8(struct in *i)
{
	const uint8_t *p = get(i, 1U);

	return (p != NULL) ? p[0] : 0U;
}

static uint16_t get_u16(struct in *i)
{
	const uint8_t *p = get(i, 2U);

	return (p != NULL) ? flow_get_le16(p) : 0U;
}

/* A text field: a NUL inside the field, and zeros after it, so that one flow has one stored form.
 */
static void get_padded(struct in *i, char *out, size_t size)
{
	const uint8_t *p = get(i, size);
	size_t n = 0U;

	if (p == NULL) {
		return;
	}
	while ((n < size) && (p[n] != 0U)) {
		n++;
	}
	i->ok = n < size;
	for (size_t k = n; k < size; k++) {
		i->ok = i->ok && (p[k] == 0U);
	}
	if (i->ok) {
		flow_copy(out, size, p);
	}
}

static enum flow_err check_head(const uint8_t *buf, size_t len)
{
	uint32_t crc;

	if ((len < FLOW_COMPACT_HEAD) || (memcmp(buf, magic, sizeof(magic)) != 0) ||
	    (flow_get_le16(&buf[6]) != 0U) || (flow_get_le32(&buf[8]) < 0) ||
	    ((size_t)flow_get_le32(&buf[8]) != len)) {
		return FLOW_ERR_COMPACT;
	}
	crc = (uint32_t)flow_get_le16(&buf[12]) | ((uint32_t)flow_get_le16(&buf[14]) << 16);
	if (crc != flow_crc32(&buf[FLOW_COMPACT_HEAD], len - FLOW_COMPACT_HEAD)) {
		return FLOW_ERR_CRC;
	}
	if (flow_get_le16(&buf[4]) > SCHEMA_NUMBER) {
		return FLOW_ERR_NEWER;
	}
	return (flow_get_le16(&buf[4]) == SCHEMA_NUMBER) ? FLOW_OK : FLOW_ERR_COMPACT;
}

/* The counts are inside the limits when this returns with ok true. */
static void get_counts(struct in *i, struct flow_doc *doc)
{
	doc->n_nodes = get_u16(i);
	doc->n_wires = get_u16(i);
	doc->n_states = get_u8(i);
	i->ok = i->ok && (get_u8(i) == 0U) && (get_u16(i) == 0U) &&
		(doc->n_nodes <= CONFIG_LUMNAL_FLOW_NODES_MAX) &&
		(doc->n_wires <= CONFIG_LUMNAL_FLOW_WIRES_MAX) &&
		(doc->n_states <= FLOW_STATES_MAX);
}

static void get_body(struct in *i, struct flow_doc *doc)
{
	const uint8_t *pool;
	uint32_t next = 0U; /* the parameters of the nodes follow each other without a gap */

	for (uint16_t n = 0U; i->ok && (n < doc->n_nodes); n++) {
		struct flow_node *node = &doc->nodes[n];
		const uint8_t *in_wire;

		node->src_off = (uint16_t)i->pos;
		node->type = get_u8(i);
		get_padded(i, node->id, sizeof(node->id));
		node->n_in = get_u8(i);
		in_wire = get(i, sizeof(node->in_wire));
		if (in_wire != NULL) {
			flow_copy(node->in_wire, sizeof(node->in_wire), in_wire);
		}
		node->params_off = get_u16(i);
		node->params_len = get_u16(i);
		i->ok = i->ok && (flow_desc(node->type) != NULL) && (node->params_off == next);
		next += node->params_len;
	}
	for (uint16_t w = 0U; i->ok && (w < doc->n_wires); w++) {
		struct flow_wire *wire = &doc->wires[w];

		wire->src_off = (uint16_t)i->pos;
		wire->from_node = get_u8(i);
		wire->from_port = get_u8(i);
		wire->to_node = get_u8(i);
		wire->to_port = get_u8(i);
		i->ok = i->ok && (wire->from_node < doc->n_nodes) && (wire->to_node < doc->n_nodes);
	}
	for (uint8_t s = 0U; i->ok && (s < doc->n_states); s++) {
		get_padded(i, doc->state_name[s], sizeof(doc->state_name[s]));
	}
	get_padded(i, doc->name, sizeof(doc->name));
	get_padded(i, doc->description, sizeof(doc->description));
	get_padded(i, doc->author, sizeof(doc->author));
	get_padded(i, doc->licence, sizeof(doc->licence));
	get_padded(i, doc->version, sizeof(doc->version));
	doc->pool_len = get_u16(i);
	i->ok = i->ok && (doc->pool_len == next) && (doc->pool_len <= sizeof(doc->pool));
	pool = get(i, doc->pool_len);
	if (pool != NULL) {
		flow_copy(doc->pool, doc->pool_len, pool);
	}
	i->ok = i->ok && (i->pos == i->len);
}

/* The stored n_in and in_wire agree with the wire table. */
static int check_links(struct flow_doc *doc, struct flow_error *err)
{
	for (uint16_t n = 0U; n < doc->n_nodes; n++) {
		const struct flow_node *node = &doc->nodes[n];
		bool same = node->n_in == flow_desc(node->type)->n_in;

		for (uint8_t p = 0U; p < FLOW_IN_MAX; p++) {
			uint8_t want = FLOW_UNWIRED;

			for (uint16_t w = 0U; w < doc->n_wires; w++) {
				if ((doc->wires[w].to_node == n) && (doc->wires[w].to_port == p)) {
					want = (uint8_t)w;
				}
			}
			same = same && (node->in_wire[p] == want);
		}
		if (!same) {
			*err = (struct flow_error){FLOW_ERR_COMPACT, n, node->src_off};
			return -EINVAL;
		}
	}
	return 0;
}

int flow_import_compact(const uint8_t *buf, size_t len, struct flow_doc *out,
			struct flow_error *err)
{
	struct in i = {buf, len, FLOW_COMPACT_HEAD, true};
	enum flow_err rc = check_head(buf, len);

	*err = (struct flow_error){rc, FLOW_NO_NODE, 0U};
	flow_clear(out, sizeof(*out));
	if (rc != FLOW_OK) {
		return -EINVAL;
	}
	get_counts(&i, out);
	if (i.ok) {
		get_body(&i, out);
	}
	if (!i.ok) {
		/* at most FLOW_COMPACT_MAX bytes are read before a count or a length is refused */
		*err = (struct flow_error){FLOW_ERR_COMPACT, FLOW_NO_NODE, (uint16_t)i.pos};
		return -EINVAL;
	}
	return (check_links(out, err) == 0) ? flow_validate(out, err) : -EINVAL;
}
