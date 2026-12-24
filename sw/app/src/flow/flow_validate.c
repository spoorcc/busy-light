/* SPDX-License-Identifier: Apache-2.0 */
/* The rules of a flow, see flow_validate.h (SW-012, annex sections 3, 8 and 12). */
#include "flow_validate.h"

#include <errno.h>
#include <string.h>

#include "flow_desc.h"
#include "flow_hosts.h"

#define FLASH_PERIOD_MIN_MS 334 /* annex section 8: 3 per second */
#define TURN_MIN_MS 100
#define N_NODES CONFIG_LUMNAL_FLOW_NODES_MAX
#define NOT_TYPED 0xFFU

static int fail(struct flow_error *err, struct flow_error what)
{
	*err = what;
	return -EINVAL;
}

static int fail_node(const struct flow_doc *doc, struct flow_error *err, enum flow_err code,
		     uint16_t node)
{
	return fail(err, (struct flow_error){code, node, doc->nodes[node].src_off});
}

/* ---- characters ---- */

static bool is_lower(char c) { return (c >= 'a') && (c <= 'z'); }

static bool is_digit(char c) { return (c >= '0') && (c <= '9'); }

static bool char_ok(enum flow_charset cs, char c, bool first)
{
	switch (cs) {
	case FLOW_CS_DISPLAY:
		return is_lower(c) || is_digit(c) || ((c >= 'A') && (c <= 'Z')) || (c == ' ') ||
		       (c == '_') || (c == '.') || (c == '-');
	case FLOW_CS_ID:
		return is_lower(c) || (!first && (is_digit(c) || (c == '_')));
	case FLOW_CS_SLOT:
		return is_lower(c) || (!first && (is_digit(c) || (c == '-')));
	case FLOW_CS_ASCII:
	default:
		return (c >= ' ') && (c <= '~') && (c != '"') && (c != '\\');
	}
}

bool flow_charset_ok(enum flow_charset cs, const char *text, size_t len)
{
	for (size_t i = 0U; i < len; i++) {
		if (!char_ok(cs, text[i], i == 0U)) {
			return false;
		}
	}
	/* an id and a slot name have at least one character */
	return (len > 0U) || (cs == FLOW_CS_DISPLAY) || (cs == FLOW_CS_ASCII);
}

/* ---- parameter values ---- */

static enum flow_err check_url(const char *text, size_t len)
{
	char url[FLOW_URL_MAX + 1U];
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port;
	size_t path;
	bool https;

	flow_copy(url, len, text);
	url[len] = '\0';
	return (flow_url_split(url, &https, host, sizeof(host), &port, &path) == 0) ? FLOW_OK
										    : FLOW_ERR_HOST;
}

/* The restricted JSON Pointer of ADR-0005 item 2: "" or "/key/0", with ~0 and ~1 only. */
static enum flow_err check_pointer(const char *text, size_t len)
{
	size_t depth = 0U;

	if ((len > 0U) && (text[0] != '/')) {
		return FLOW_ERR_PARAM_RANGE;
	}
	for (size_t i = 0U; i < len; i++) {
		if (text[i] == '/') {
			depth++;
		} else if ((text[i] == '~') && (((i + 1U) == len) ||
						((text[i + 1U] != '0') && (text[i + 1U] != '1')))) {
			return FLOW_ERR_PARAM_RANGE;
		} else {
			/* a character of a key */
		}
	}
	return (depth <= FLOW_POINTER_DEPTH_MAX) ? FLOW_OK : FLOW_ERR_PARAM_RANGE;
}

static enum flow_err check_text(uint8_t kind, const char *text, size_t len)
{
	size_t max = (kind == (uint8_t)FLOW_K_URL)	 ? FLOW_URL_MAX
		     : (kind == (uint8_t)FLOW_K_POINTER) ? FLOW_POINTER_MAX
							 : FLOW_ID_MAX;
	enum flow_charset cs = (kind == (uint8_t)FLOW_K_SLOT) ? FLOW_CS_SLOT : FLOW_CS_ASCII;

	if (kind == (uint8_t)FLOW_K_SLOT) {
		return ((len <= max) && flow_charset_ok(cs, text, len)) ? FLOW_OK : FLOW_ERR_SLOT;
	}
	if (len > max) {
		return FLOW_ERR_LIMIT_STRING;
	}
	if (!flow_charset_ok(cs, text, len)) {
		return FLOW_ERR_CHARSET;
	}
	if (kind == (uint8_t)FLOW_K_URL) {
		return check_url(text, len);
	}
	return check_pointer(text, len);
}

static enum flow_err check_colour(const uint8_t *p, bool none_ok)
{
	if (p[0] == FLOW_COLOUR_RGB) {
		return FLOW_OK;
	}
	if ((p[0] != FLOW_COLOUR_NONE) || ((p[1] | p[2] | p[3]) != 0U)) {
		return FLOW_ERR_COMPACT;
	}
	return none_ok ? FLOW_OK : FLOW_ERR_PARAM_RANGE;
}

static enum flow_err check_const(const uint8_t *p, uint16_t max, uint16_t *used)
{
	*used = flow_const_len(p, max);
	if (*used == 0U) {
		return FLOW_ERR_COMPACT;
	}
	return ((p[0] == FLOW_TAG_TEXT) &&
		!flow_charset_ok(FLOW_CS_ASCII, (const char *)&p[2], p[1]))
		   ? FLOW_ERR_CHARSET
		   : FLOW_OK;
}

static enum flow_err check_stops(const uint8_t *p, uint16_t len)
{
	if ((len == 0U) || (len != (1U + ((uint32_t)p[0] * FLOW_COLOUR_LEN)))) {
		return FLOW_ERR_COMPACT;
	}
	if ((p[0] < FLOW_STOPS_MIN) || (p[0] > FLOW_STOPS_MAX)) {
		return FLOW_ERR_PARAM_RANGE;
	}
	for (uint8_t i = 0U; i < p[0]; i++) {
		enum flow_err rc = check_colour(&p[1U + ((uint32_t)i * FLOW_COLOUR_LEN)], false);

		if (rc != FLOW_OK) {
			return rc;
		}
	}
	return FLOW_OK;
}

static enum flow_err check_rows(const struct flow_doc *doc, bool to_state, const uint8_t *p,
				uint16_t len)
{
	uint16_t pos = 1U;

	if (len == 0U) {
		return FLOW_ERR_COMPACT;
	}
	if (p[0] == 0U) {
		return FLOW_ERR_PARAM_RANGE;
	}
	if (p[0] > FLOW_ROWS_MAX) {
		return FLOW_ERR_LIMIT_ROWS;
	}
	for (uint8_t i = 0U; i < p[0]; i++) {
		enum flow_err rc = FLOW_OK;
		uint16_t used = 1U;
		uint8_t state = 0U;

		if (to_state) {
			rc = check_const(&p[pos], (uint16_t)(len - pos), &used);
		} else if (pos < len) {
			state = p[pos];
		} else {
			rc = FLOW_ERR_COMPACT;
		}
		if (rc != FLOW_OK) {
			return rc;
		}
		pos = (uint16_t)(pos + used);
		used = to_state ? 1U : FLOW_COLOUR_LEN;
		if ((uint16_t)(len - pos) < used) {
			return FLOW_ERR_COMPACT;
		}
		if (to_state) {
			state = p[pos];
		} else {
			rc = check_colour(&p[pos], true);
		}
		if (rc != FLOW_OK) {
			return rc;
		}
		if (flow_state_text(doc, state) == NULL) {
			return FLOW_ERR_COMPACT;
		}
		pos = (uint16_t)(pos + used);
	}
	return (pos == len) ? FLOW_OK : FLOW_ERR_COMPACT;
}

enum flow_err flow_param_check(const struct flow_doc *doc, const struct flow_param_desc *desc,
			       const uint8_t *value, uint16_t len)
{
	uint16_t used;
	enum flow_err rc;

	switch ((enum flow_param_kind)desc->kind) {
	case FLOW_K_INT:
		if (len != 4U) {
			return FLOW_ERR_COMPACT;
		}
		return ((flow_get_le32(value) >= desc->lo) && (flow_get_le32(value) <= desc->hi))
			   ? FLOW_OK
			   : FLOW_ERR_PARAM_RANGE;
	case FLOW_K_BOOL:
	case FLOW_K_ENUM:
		return ((len == 1U) && ((int32_t)value[0] <= desc->hi)) ? FLOW_OK
									: FLOW_ERR_COMPACT;
	case FLOW_K_CONST:
		rc = check_const(value, len, &used);
		return ((rc == FLOW_OK) && (used != len)) ? FLOW_ERR_COMPACT : rc;
	case FLOW_K_COLOUR:
	case FLOW_K_COLOUR_ANY:
		return (len == FLOW_COLOUR_LEN)
			   ? check_colour(value, desc->kind == (uint8_t)FLOW_K_COLOUR_ANY)
			   : FLOW_ERR_COMPACT;
	case FLOW_K_STOPS:
		return check_stops(value, len);
	case FLOW_K_ROWS_STATE:
	case FLOW_K_ROWS_COLOUR:
		return check_rows(doc, desc->kind == (uint8_t)FLOW_K_ROWS_STATE, value, len);
	case FLOW_K_URL:
	case FLOW_K_POINTER:
	case FLOW_K_SLOT:
	default:
		return check_text(desc->kind, (const char *)value, len);
	}
}

/* ---- step 1: the document and each node ---- */

static int check_node(const struct flow_doc *doc, uint16_t n, struct flow_error *err)
{
	const struct flow_node *node = &doc->nodes[n];
	const struct flow_node_desc *desc = flow_desc(node->type);
	struct flow_rec rec;
	uint16_t pos = 0U;
	uint8_t next = 0U; /* the records are in parameter order, each at most once */

	if (!flow_charset_ok(FLOW_CS_ID, node->id, strlen(node->id))) {
		return fail_node(doc, err, FLOW_ERR_CHARSET, n);
	}
	for (uint16_t other = 0U; other < n; other++) {
		if (strcmp(doc->nodes[other].id, node->id) == 0) {
			return fail_node(doc, err, FLOW_ERR_DUP_ID, n);
		}
	}
	while (flow_rec_next(doc, node, &pos, &rec)) {
		enum flow_err rc;

		if ((rec.param < next) || (rec.param >= desc->n_params)) {
			return fail_node(doc, err, FLOW_ERR_COMPACT, n);
		}
		for (; next < rec.param; next++) {
			if (desc->params[next].required) {
				return fail_node(doc, err, FLOW_ERR_PARAM_MISSING, n);
			}
		}
		next = (uint8_t)(rec.param + 1U);
		rc = flow_param_check(doc, &desc->params[rec.param], rec.value, rec.len);
		if (rc != FLOW_OK) {
			return fail_node(doc, err, rc, n);
		}
	}
	if (pos != node->params_len) {
		return fail_node(doc, err, FLOW_ERR_COMPACT, n);
	}
	for (; next < desc->n_params; next++) {
		if (desc->params[next].required) {
			return fail_node(doc, err, FLOW_ERR_PARAM_MISSING, n);
		}
	}
	return 0;
}

int flow_validate_states(const struct flow_doc *doc, struct flow_error *err)
{
	for (uint8_t i = 0U; i < doc->n_states; i++) {
		const char *name = doc->state_name[i];

		if (!flow_charset_ok(FLOW_CS_ID, name, strlen(name))) {
			return fail(err, (struct flow_error){FLOW_ERR_CHARSET, FLOW_NO_NODE, 0U});
		}
		/* the first match is this entry only when the name is new */
		if (flow_state_id(doc, name, strlen(name)) != ((int)FLOW_STATE_USER + (int)i)) {
			return fail(err,
				    (struct flow_error){FLOW_ERR_STATE_NAME, FLOW_NO_NODE, 0U});
		}
	}
	return 0;
}

int flow_validate_nodes(const struct flow_doc *doc, struct flow_error *err)
{
	const char *const texts[] = {doc->name, doc->description, doc->author, doc->licence,
				     doc->version};

	if ((doc->name[0] == '\0') || (doc->n_nodes == 0U)) {
		return fail(err, (struct flow_error){FLOW_ERR_SCHEMA, FLOW_NO_NODE, 0U});
	}
	for (size_t i = 0U; i < (sizeof(texts) / sizeof(texts[0])); i++) {
		if (!flow_charset_ok(FLOW_CS_DISPLAY, texts[i], strlen(texts[i]))) {
			return fail(err, (struct flow_error){FLOW_ERR_CHARSET, FLOW_NO_NODE, 0U});
		}
	}
	if (flow_validate_states(doc, err) != 0) {
		return -EINVAL;
	}
	for (uint16_t n = 0U; n < doc->n_nodes; n++) {
		if (check_node(doc, n, err) != 0) {
			return -EINVAL;
		}
	}
	return 0;
}

/* ---- step 2: wires ---- */

int flow_link_wires(struct flow_doc *doc, struct flow_error *err)
{
	for (uint16_t n = 0U; n < doc->n_nodes; n++) {
		doc->nodes[n].n_in = flow_desc(doc->nodes[n].type)->n_in;
		for (uint8_t i = 0U; i < FLOW_IN_MAX; i++) {
			doc->nodes[n].in_wire[i] = FLOW_UNWIRED;
		}
	}
	for (uint16_t w = 0U; w < doc->n_wires; w++) {
		const struct flow_wire *wire = &doc->wires[w];
		const struct flow_node_desc *from;
		struct flow_node *to;
		enum flow_err rc = FLOW_OK;

		if ((wire->from_node >= doc->n_nodes) || (wire->to_node >= doc->n_nodes)) {
			return fail(err, (struct flow_error){FLOW_ERR_UNKNOWN_ID, FLOW_NO_NODE,
							     wire->src_off});
		}
		from = flow_desc(doc->nodes[wire->from_node].type);
		to = &doc->nodes[wire->to_node];
		if ((wire->from_port >= (from->n_in + from->n_out)) ||
		    (wire->to_port >= (to->n_in + flow_desc(to->type)->n_out))) {
			rc = FLOW_ERR_UNKNOWN_PORT;
		} else if ((wire->from_port < from->n_in) || (wire->to_port >= to->n_in)) {
			rc = FLOW_ERR_WIRE_DIR;
		} else if (to->in_wire[wire->to_port] != FLOW_UNWIRED) {
			rc = FLOW_ERR_FANIN;
		} else {
			to->in_wire[wire->to_port] = (uint8_t)w;
		}
		if (rc != FLOW_OK) {
			return fail(err, (struct flow_error){rc, wire->to_node, wire->src_off});
		}
	}
	return 0;
}

/* ---- step 3: order ---- */

/* Kahn's algorithm; from the nodes that are ready it takes the smallest id. order[i] is the node
 * at position i. */
static int find_order(const struct flow_doc *doc, uint8_t *order, struct flow_error *err)
{
	bool placed[N_NODES] = {false};

	for (uint16_t i = 0U; i < doc->n_nodes; i++) {
		uint16_t best = FLOW_NO_NODE;
		uint16_t rest = FLOW_NO_NODE;

		for (uint16_t n = 0U; n < doc->n_nodes; n++) {
			bool ready = !placed[n];

			for (uint8_t p = 0U; ready && (p < doc->nodes[n].n_in); p++) {
				uint8_t w = doc->nodes[n].in_wire[p];

				ready = (w == FLOW_UNWIRED) || placed[doc->wires[w].from_node];
			}
			if (ready && ((best == FLOW_NO_NODE) ||
				      (strcmp(doc->nodes[n].id, doc->nodes[best].id) < 0))) {
				best = n;
			}
			if (!placed[n] && (rest == FLOW_NO_NODE)) {
				rest = n;
			}
		}
		if (best == FLOW_NO_NODE) {
			return fail_node(doc, err, FLOW_ERR_CYCLE, rest);
		}
		placed[best] = true;
		order[i] = (uint8_t)best;
	}
	return 0;
}

/* ---- step 4: types ---- */

static bool is_number(uint8_t type)
{
	return (type == (uint8_t)FLOW_T_NUMBER) || (type == (uint8_t)FLOW_T_BOOL);
}

static bool is_text(uint8_t type)
{
	return (type == (uint8_t)FLOW_T_TEXT) || (type == (uint8_t)FLOW_T_STATE);
}

static bool accepts(uint8_t rule, uint8_t type)
{
	switch ((enum flow_port_rule)rule) {
	case FLOW_P_BOOL:
	case FLOW_P_NUMBER:
		return is_number(type);
	case FLOW_P_CMP:
	case FLOW_P_MAP:
		return is_number(type) || is_text(type);
	case FLOW_P_ANY:
		return type != (uint8_t)FLOW_T_TEXT;
	case FLOW_P_LATEST:
		return (type != (uint8_t)FLOW_T_TEXT) && (type != (uint8_t)FLOW_T_EVENT);
	case FLOW_P_SELECT:
		return (type == (uint8_t)FLOW_T_NUMBER) || (type == (uint8_t)FLOW_T_COLOUR) ||
		       (type == (uint8_t)FLOW_T_STATE);
	case FLOW_P_EVENT:
	case FLOW_P_COLOUR:
	case FLOW_P_STATE:
	case FLOW_P_TEXT:
	case FLOW_P_SAME:
	default:
		return type == rule;
	}
}

/* A constant of a comparison or of a map_state row fits the type of the input. */
static enum flow_err const_fits(const struct flow_doc *doc, const uint8_t *p, uint8_t type)
{
	uint8_t want = FLOW_TAG_TEXT;

	if (type == (uint8_t)FLOW_T_NUMBER) {
		want = FLOW_TAG_NUMBER;
	} else if (type == (uint8_t)FLOW_T_BOOL) {
		want = FLOW_TAG_BOOL;
	} else {
		/* a state is written as a text */
	}
	if (p[0] != want) {
		return FLOW_ERR_TYPE;
	}
	return ((type != (uint8_t)FLOW_T_STATE) ||
		(flow_state_id(doc, (const char *)&p[2], p[1]) >= 0))
		   ? FLOW_OK
		   : FLOW_ERR_STATE_NAME;
}

static enum flow_err check_cmp(const struct flow_doc *doc, const struct flow_node *node,
			       const uint8_t *in_type)
{
	struct flow_rec value;
	bool has_value = flow_rec_find(doc, node, 1U, &value);
	int32_t op = flow_param_int(doc, node, 0U);

	if (has_value == (node->in_wire[1] != FLOW_UNWIRED)) {
		return FLOW_ERR_CMP_OPERAND;
	}
	if ((op >= 2) && !is_number(in_type[0])) { /* lt, le, gt, ge */
		return FLOW_ERR_TYPE;
	}
	if (has_value) {
		return const_fits(doc, value.value, in_type[0]);
	}
	return (is_number(in_type[0]) == is_number(in_type[1])) ? FLOW_OK : FLOW_ERR_TYPE;
}

static enum flow_err check_map_keys(const struct flow_doc *doc, const struct flow_node *node,
				    uint8_t type)
{
	struct flow_rec rows;
	uint16_t pos = 1U;
	enum flow_err rc = FLOW_OK;

	(void)flow_rec_find(doc, node, 0U, &rows);
	for (uint8_t i = 0U; (i < rows.value[0]) && (rc == FLOW_OK); i++) {
		rc = const_fits(doc, &rows.value[pos], type);
		pos = (uint16_t)(pos +
				 flow_const_len(&rows.value[pos], (uint16_t)(rows.len - pos)) + 1U);
	}
	return rc;
}

/* same[n]: the type of the FLOW_P_SAME output of node n. */
static enum flow_err infer(const struct flow_doc *doc, uint8_t n, uint8_t *same)
{
	const struct flow_node *node = &doc->nodes[n];
	const struct flow_node_desc *desc = flow_desc(node->type);
	uint8_t in_type[FLOW_IN_MAX] = {NOT_TYPED, NOT_TYPED, NOT_TYPED};

	for (uint8_t p = 0U; p < desc->n_in; p++) {
		uint8_t w = node->in_wire[p];

		if (w == FLOW_UNWIRED) {
			if (!desc->ports[p].optional) {
				return FLOW_ERR_UNWIRED;
			}
		} else {
			const struct flow_wire *wire = &doc->wires[w];
			uint8_t rule = flow_desc(doc->nodes[wire->from_node].type)
					   ->ports[wire->from_port]
					   .rule;

			in_type[p] = (rule == (uint8_t)FLOW_P_SAME) ? same[wire->from_node] : rule;
			if (!accepts(desc->ports[p].rule, in_type[p])) {
				return FLOW_ERR_TYPE;
			}
		}
	}
	/* the last input is data for every node with a FLOW_P_SAME output */
	same[n] = (desc->n_in > 0U) ? in_type[desc->n_in - 1U] : NOT_TYPED;
	if (((node->type == (uint8_t)FLOW_N_LATEST) && (in_type[0] != in_type[1])) ||
	    ((node->type == (uint8_t)FLOW_N_SELECT) && (in_type[1] != in_type[2]))) {
		return FLOW_ERR_TYPE;
	}
	if (node->type == (uint8_t)FLOW_N_CMP) {
		return check_cmp(doc, node, in_type);
	}
	return (node->type == (uint8_t)FLOW_N_MAP_STATE) ? check_map_keys(doc, node, in_type[0])
							 : FLOW_OK;
}

/* ---- step 5: relations ---- */

static bool same_bytes(const uint8_t *a, uint16_t a_len, const uint8_t *b, uint16_t b_len)
{
	return (a_len == b_len) && (memcmp(a, b, a_len) == 0);
}

static bool duplicate_rows(const struct flow_doc *doc, const struct flow_node *node, bool to_state)
{
	struct flow_rec rows;
	uint16_t start[FLOW_ROWS_MAX];
	uint16_t len[FLOW_ROWS_MAX];
	uint16_t pos = 1U;

	(void)flow_rec_find(doc, node, 0U, &rows);
	for (uint8_t i = 0U; i < rows.value[0]; i++) {
		start[i] = pos;
		len[i] =
		    to_state ? flow_const_len(&rows.value[pos], (uint16_t)(rows.len - pos)) : 1U;
		pos = (uint16_t)(pos + len[i] + (to_state ? 1U : FLOW_COLOUR_LEN));
		for (uint8_t k = 0U; k < i; k++) {
			if (same_bytes(&rows.value[start[i]], len[i], &rows.value[start[k]],
				       len[k])) {
				return true;
			}
		}
	}
	return false;
}

/* Plan 30 Q-I: a credential goes over https only. */
static bool credential_on_http(const struct flow_doc *doc, const struct flow_node *node,
			       uint8_t credential)
{
	struct flow_rec rec;

	if (!flow_rec_find(doc, node, credential, &rec)) {
		return false;
	}
	(void)flow_rec_find(doc, node, 0U, &rec); /* the url is required, so it is there */
	return memcmp(rec.value, "http:", 5U) == 0;
}

static enum flow_err check_relations(const struct flow_doc *doc, const struct flow_node *node)
{
	bool range_ok = true;

	switch ((enum flow_node_type)node->type) {
	case FLOW_N_SRC_POLL:
		return credential_on_http(doc, node, 3U) ? FLOW_ERR_HOST : FLOW_OK;
	case FLOW_N_SRC_JENKINS:
		return credential_on_http(doc, node, 2U) ? FLOW_ERR_HOST : FLOW_OK;
	case FLOW_N_MAP_STATE:
		return duplicate_rows(doc, node, true) ? FLOW_ERR_DUP_ROW : FLOW_OK;
	case FLOW_N_MAP_COLOUR:
		return duplicate_rows(doc, node, false) ? FLOW_ERR_DUP_ROW : FLOW_OK;
	case FLOW_N_IN_RANGE:
		range_ok = flow_param_int(doc, node, 0U) <= flow_param_int(doc, node, 1U);
		break;
	case FLOW_N_SCALE:
		range_ok = flow_param_int(doc, node, 0U) != flow_param_int(doc, node, 1U);
		break;
	case FLOW_N_HYST:
		range_ok = flow_param_int(doc, node, 0U) >= flow_param_int(doc, node, 1U);
		break;
	case FLOW_N_FX_BLINK:
		range_ok = (flow_param_int(doc, node, 3U) + flow_param_int(doc, node, 4U)) >=
			   FLASH_PERIOD_MIN_MS;
		break;
	case FLOW_N_FX_GRADIENT:
		range_ok = (flow_param_int(doc, node, 4U) == 0) ||
			   (flow_param_int(doc, node, 4U) >= TURN_MIN_MS);
		break;
	default:
		/* no rule between the parameters of this node */
		break;
	}
	return range_ok ? FLOW_OK : FLOW_ERR_PARAM_RANGE;
}

/* ---- step 6: canonical order ---- */

static bool wire_before(const struct flow_wire *a, const struct flow_wire *b)
{
	/* one wire for each input: the target alone decides */
	return (a->to_node != b->to_node) ? (a->to_node < b->to_node) : (a->to_port < b->to_port);
}

/* Moves every node to its position in place, by following the cycles of the permutation. */
static void reorder(struct flow_doc *doc, uint8_t *order)
{
	uint8_t new_index[N_NODES];

	for (uint16_t i = 0U; i < doc->n_nodes; i++) {
		new_index[order[i]] = (uint8_t)i;
	}
	for (uint16_t w = 0U; w < doc->n_wires; w++) {
		doc->wires[w].from_node = new_index[doc->wires[w].from_node];
		doc->wires[w].to_node = new_index[doc->wires[w].to_node];
	}
	for (uint16_t i = 0U; i < doc->n_nodes; i++) {
		struct flow_node spare = doc->nodes[i];
		uint16_t hole = i;

		while (order[hole] != i) {
			uint16_t next = order[hole];

			doc->nodes[hole] = doc->nodes[next];
			order[hole] = (uint8_t)hole;
			hole = next;
		}
		doc->nodes[hole] = spare;
		order[hole] = (uint8_t)hole;
	}
	for (uint16_t w = 1U; w < doc->n_wires; w++) {
		struct flow_wire wire = doc->wires[w];
		uint16_t k = w;

		while ((k > 0U) && wire_before(&wire, &doc->wires[k - 1U])) {
			doc->wires[k] = doc->wires[k - 1U];
			k--;
		}
		doc->wires[k] = wire;
	}
	for (uint16_t w = 0U; w < doc->n_wires; w++) {
		doc->nodes[doc->wires[w].to_node].in_wire[doc->wires[w].to_port] = (uint8_t)w;
	}
}

/* ---- limits ---- */

uint16_t flow_decoded_size(const struct flow_doc *doc, const struct flow_node *node)
{
	const struct flow_node_desc *desc = flow_desc(node->type);
	uint32_t size = 4U * (uint32_t)desc->n_params;
	struct flow_rec rec;
	uint16_t pos = 0U;

	while (flow_rec_next(doc, node, &pos, &rec)) {
		uint8_t kind = desc->params[rec.param].kind;

		if ((kind != (uint8_t)FLOW_K_INT) && (kind != (uint8_t)FLOW_K_BOOL) &&
		    (kind != (uint8_t)FLOW_K_ENUM)) {
			size += (rec.len + 2U + 3U) & ~3U; /* length and value */
		}
	}
	return (uint16_t)size;
}

int flow_set_add(struct flow_set_acc *acc, const struct flow_doc *doc, struct flow_error *err)
{
	struct flow_set_acc sum = *acc;
	uint32_t arena = acc->arena;
	enum flow_err rc = FLOW_OK;

	sum.flows++;
	sum.nodes = (uint16_t)(sum.nodes + doc->n_nodes);
	sum.wires = (uint16_t)(sum.wires + doc->n_wires);
	for (uint16_t n = 0U; n < doc->n_nodes; n++) {
		uint8_t type = doc->nodes[n].type;

		sum.cells = (uint16_t)(sum.cells + flow_desc(type)->n_out);
		sum.fx = (uint8_t)(sum.fx + (flow_is_fx(type) ? 1U : 0U));
		sum.poll = (uint8_t)(sum.poll + (flow_is_poll(type) ? 1U : 0U));
		sum.manual =
		    (uint8_t)(sum.manual + ((type == (uint8_t)FLOW_N_SRC_MANUAL) ? 1U : 0U));
		arena += flow_decoded_size(doc, &doc->nodes[n]);
	}
	if (sum.flows > CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX) {
		rc = FLOW_ERR_LIMIT_FLOWS;
	} else if ((sum.nodes > N_NODES) || (sum.manual > CONFIG_LUMNAL_FLOW_MANUAL_MAX)) {
		rc = FLOW_ERR_LIMIT_NODES;
	} else if (sum.wires > CONFIG_LUMNAL_FLOW_WIRES_MAX) {
		rc = FLOW_ERR_LIMIT_WIRES;
	} else if (sum.fx > CONFIG_LUMNAL_FLOW_FX_MAX) {
		rc = FLOW_ERR_LIMIT_FX;
	} else if (sum.poll > CONFIG_LUMNAL_FLOW_POLL_MAX) {
		rc = FLOW_ERR_LIMIT_POLL;
	} else if (arena > CONFIG_LUMNAL_FLOW_ARENA_MAX) {
		rc = FLOW_ERR_LIMIT_POOL;
	} else {
		sum.arena = (uint16_t)arena;
		*acc = sum;
	}
	return (rc == FLOW_OK) ? 0 : fail(err, (struct flow_error){rc, FLOW_NO_NODE, 0U});
}

int flow_validate(struct flow_doc *doc, struct flow_error *err)
{
	uint8_t order[N_NODES];
	uint8_t same[N_NODES];
	struct flow_set_acc alone = {0};

	*err = (struct flow_error){FLOW_OK, FLOW_NO_NODE, 0U};
	if ((flow_validate_nodes(doc, err) != 0) || (flow_link_wires(doc, err) != 0) ||
	    (find_order(doc, order, err) != 0)) {
		return -EINVAL;
	}
	for (uint16_t i = 0U; i < doc->n_nodes; i++) {
		enum flow_err rc = infer(doc, order[i], same);

		if (rc != FLOW_OK) {
			return fail_node(doc, err, rc, order[i]);
		}
	}
	for (uint16_t n = 0U; n < doc->n_nodes; n++) {
		enum flow_err rc = check_relations(doc, &doc->nodes[n]);

		if (rc != FLOW_OK) {
			return fail_node(doc, err, rc, n);
		}
	}
	if (flow_set_add(&alone, doc, err) != 0) {
		return -EINVAL;
	}
	reorder(doc, order);
	return 0;
}
