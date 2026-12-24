/* SPDX-License-Identifier: Apache-2.0 */
/* The table of node types and the parameter records, see flow_desc.h. */
#include "flow_desc.h"

#include <string.h>

#define COUNT(a) ((uint8_t)(sizeof(a) / sizeof((a)[0])))
#define SCALE_MAX 1073741824

static const char *const names_zone[] = {"ring", "arc_a", "arc_b", "centre"};
static const char *const names_curve[] = {"linear", "ease"};
static const char *const names_cmp[] = {"eq", "ne", "lt", "le", "gt", "ge"};
static const char *const names_math[] = {"add", "sub", "mul", "min", "max"};
static const char *const names_edge[] = {"rise", "fall", "both"};

#define REQ_INT(n, lo, hi)                                                                         \
	{                                                                                          \
		n, (uint8_t)FLOW_K_INT, true, lo, hi, 0, NULL                                      \
	}
#define OPT_INT(n, lo, hi, def)                                                                    \
	{                                                                                          \
		n, (uint8_t)FLOW_K_INT, false, lo, hi, def, NULL                                   \
	}
#define OPT_BOOL(n, def)                                                                           \
	{                                                                                          \
		n, (uint8_t)FLOW_K_BOOL, false, 0, 1, def, NULL                                    \
	}
#define REQ_ENUM(n, list)                                                                          \
	{                                                                                          \
		n, (uint8_t)FLOW_K_ENUM, true, 0, (int32_t)COUNT(list) - 1, 0, list                \
	}
#define OPT_ENUM(n, list)                                                                          \
	{                                                                                          \
		n, (uint8_t)FLOW_K_ENUM, false, 0, (int32_t)COUNT(list) - 1, 0, list               \
	}
#define PARAM(n, kind, req)                                                                        \
	{                                                                                          \
		n, (uint8_t)(kind), req, 0, 0, 0, NULL                                             \
	}
#define IN(n, rule)                                                                                \
	{                                                                                          \
		n, (uint8_t)(rule), false                                                          \
	}
#define IN_OPT(n, rule)                                                                            \
	{                                                                                          \
		n, (uint8_t)(rule), true                                                           \
	}
#define OUT(n, rule)                                                                               \
	{                                                                                          \
		n, (uint8_t)(rule), false                                                          \
	}

#define P_ZONE REQ_ENUM("zone", names_zone)
#define P_PRIORITY REQ_INT("priority", 0, 7)
#define P_EXPIRY OPT_INT("expiry_ms", 1, INT32_MAX, 0) /* 0: no end */

static const struct flow_port_desc ports_push[] = {
    OUT("state", FLOW_P_STATE), OUT("level", FLOW_P_NUMBER), OUT("heartbeat", FLOW_P_EVENT)};
static const struct flow_port_desc ports_poll[] = {
    OUT("value", FLOW_P_NUMBER), OUT("text", FLOW_P_TEXT), OUT("ok", FLOW_P_BOOL),
    OUT("error", FLOW_P_EVENT), OUT("state", FLOW_P_STATE)};
static const struct flow_port_desc ports_jenkins[] = {OUT("state", FLOW_P_STATE),
						      OUT("error", FLOW_P_EVENT)};
static const struct flow_port_desc ports_event[] = {OUT("out", FLOW_P_EVENT)};
static const struct flow_port_desc ports_cmp[] = {IN("a", FLOW_P_CMP), IN_OPT("b", FLOW_P_CMP),
						  OUT("out", FLOW_P_BOOL)};
static const struct flow_port_desc ports_num_bool[] = {IN("in", FLOW_P_NUMBER),
						       OUT("out", FLOW_P_BOOL)};
static const struct flow_port_desc ports_logic[] = {IN("a", FLOW_P_BOOL), IN("b", FLOW_P_BOOL),
						    OUT("out", FLOW_P_BOOL)};
static const struct flow_port_desc ports_not[] = {IN("in", FLOW_P_BOOL), OUT("out", FLOW_P_BOOL)};
static const struct flow_port_desc ports_edge[] = {IN("in", FLOW_P_BOOL), OUT("out", FLOW_P_EVENT)};
static const struct flow_port_desc ports_map_state[] = {IN("in", FLOW_P_MAP),
							OUT("out", FLOW_P_STATE)};
static const struct flow_port_desc ports_map_colour[] = {IN("in", FLOW_P_STATE),
							 OUT("out", FLOW_P_COLOUR)};
static const struct flow_port_desc ports_scale[] = {IN("in", FLOW_P_NUMBER),
						    OUT("out", FLOW_P_NUMBER)};
static const struct flow_port_desc ports_math[] = {IN("a", FLOW_P_NUMBER), IN("b", FLOW_P_NUMBER),
						   OUT("out", FLOW_P_NUMBER)};
static const struct flow_port_desc ports_latch[] = {
    IN("set", FLOW_P_EVENT), IN("reset", FLOW_P_EVENT), OUT("out", FLOW_P_BOOL)};
static const struct flow_port_desc ports_same[] = {IN("in", FLOW_P_ANY), OUT("out", FLOW_P_SAME)};
static const struct flow_port_desc ports_stale[] = {IN("in", FLOW_P_ANY), OUT("out", FLOW_P_BOOL)};
static const struct flow_port_desc ports_latest[] = {IN("a", FLOW_P_LATEST), IN("b", FLOW_P_LATEST),
						     OUT("out", FLOW_P_SAME)};
static const struct flow_port_desc ports_select[] = {IN("cond", FLOW_P_BOOL),
						     IN("a", FLOW_P_SELECT), IN("b", FLOW_P_SELECT),
						     OUT("out", FLOW_P_SAME)};
static const struct flow_port_desc ports_fx[] = {IN("colour", FLOW_P_COLOUR)};
static const struct flow_port_desc ports_gradient[] = {IN_OPT("enable", FLOW_P_BOOL)};
static const struct flow_port_desc ports_level[] = {IN("level", FLOW_P_NUMBER),
						    IN_OPT("start", FLOW_P_NUMBER)};
static const struct flow_port_desc ports_off[] = {IN("trigger", FLOW_P_EVENT)};

static const struct flow_param_desc params_poll[] = {
    PARAM("url", FLOW_K_URL, true), REQ_INT("interval_ms", 10000, FLOW_TIME_MAX_MS),
    PARAM("pointer", FLOW_K_POINTER, false), PARAM("credential", FLOW_K_SLOT, false)};
static const struct flow_param_desc params_jenkins[] = {
    PARAM("url", FLOW_K_URL, true), REQ_INT("interval_ms", 10000, FLOW_TIME_MAX_MS),
    PARAM("credential", FLOW_K_SLOT, false)};
static const struct flow_param_desc params_timer[] = {
    REQ_INT("interval_ms", 1000, FLOW_TIME_MAX_MS), OPT_BOOL("once", 0)};
static const struct flow_param_desc params_cmp[] = {REQ_ENUM("op", names_cmp),
						    PARAM("value", FLOW_K_CONST, false)};
static const struct flow_param_desc params_in_range[] = {REQ_INT("min", INT32_MIN, INT32_MAX),
							 REQ_INT("max", INT32_MIN, INT32_MAX)};
static const struct flow_param_desc params_edge[] = {OPT_ENUM("on", names_edge)};
static const struct flow_param_desc params_map_state[] = {PARAM("rows", FLOW_K_ROWS_STATE, true)};
static const struct flow_param_desc params_map_colour[] = {PARAM("rows", FLOW_K_ROWS_COLOUR, true)};
static const struct flow_param_desc params_scale[] = {
    REQ_INT("in_min", -SCALE_MAX, SCALE_MAX), REQ_INT("in_max", -SCALE_MAX, SCALE_MAX),
    OPT_INT("out_min", -SCALE_MAX, SCALE_MAX, 0), OPT_INT("out_max", -SCALE_MAX, SCALE_MAX, 1000)};
static const struct flow_param_desc params_math[] = {REQ_ENUM("op", names_math)};
static const struct flow_param_desc params_hyst[] = {REQ_INT("high", INT32_MIN, INT32_MAX),
						     REQ_INT("low", INT32_MIN, INT32_MAX)};
static const struct flow_param_desc params_delay[] = {REQ_INT("delay_ms", 1, FLOW_TIME_MAX_MS)};
static const struct flow_param_desc params_debounce[] = {REQ_INT("stable_ms", 1, FLOW_TIME_MAX_MS)};
static const struct flow_param_desc params_stale[] = {REQ_INT("after_ms", 1, FLOW_TIME_MAX_MS)};
static const struct flow_param_desc params_solid[] = {P_ZONE, P_PRIORITY, P_EXPIRY};
static const struct flow_param_desc params_fade[] = {P_ZONE, P_PRIORITY, P_EXPIRY,
						     REQ_INT("duration_ms", 1, FLOW_TIME_MAX_MS),
						     OPT_ENUM("curve", names_curve)};
static const struct flow_param_desc params_blink[] = {P_ZONE,
						      P_PRIORITY,
						      P_EXPIRY,
						      REQ_INT("on_ms", 1, FLOW_TIME_MAX_MS),
						      REQ_INT("off_ms", 1, FLOW_TIME_MAX_MS),
						      OPT_INT("count", 0, 1000, 0)};
static const struct flow_param_desc params_pulse[] = {
    P_ZONE, P_PRIORITY, P_EXPIRY, REQ_INT("period_ms", FLOW_FLASH_PERIOD_MIN_MS, FLOW_TIME_MAX_MS),
    OPT_INT("min_percent", 0, 100, 10)};
/* turn_ms 0 is "fixed"; the values 1 to 99 are refused in the relations of the validator */
static const struct flow_param_desc params_gradient[] = {
    P_ZONE, P_PRIORITY, P_EXPIRY, PARAM("stops", FLOW_K_STOPS, true),
    OPT_INT("turn_ms", 0, FLOW_TIME_MAX_MS, 0)};
static const struct flow_param_desc params_rotate[] = {P_ZONE, P_PRIORITY, P_EXPIRY,
						       REQ_INT("turn_ms", 100, FLOW_TIME_MAX_MS),
						       OPT_INT("tail", 1, 8, 3)};
static const struct flow_param_desc params_level[] = {
    P_PRIORITY, P_EXPIRY, PARAM("colour", FLOW_K_COLOUR, true),
    PARAM("background", FLOW_K_COLOUR_ANY, false)};
static const struct flow_param_desc params_off[] = {P_ZONE, P_PRIORITY};

#define NODE(name, ports, n_in, params)                                                            \
	{                                                                                          \
		name, ports, params, n_in, (uint8_t)(COUNT(ports) - (n_in)), COUNT(params)         \
	}
#define NODE_BARE(name, ports, n_in)                                                               \
	{                                                                                          \
		name, ports, NULL, n_in, (uint8_t)(COUNT(ports) - (n_in)), 0U                      \
	}

static const struct flow_node_desc table[] = {
    NODE_BARE("src.push", ports_push, 0U),
    NODE("src.poll", ports_poll, 0U, params_poll),
    NODE("src.jenkins", ports_jenkins, 0U, params_jenkins),
    NODE("src.timer", ports_event, 0U, params_timer),
    NODE_BARE("src.manual", ports_event, 0U),
    NODE("cmp", ports_cmp, 2U, params_cmp),
    NODE("in_range", ports_num_bool, 1U, params_in_range),
    NODE_BARE("and", ports_logic, 2U),
    NODE_BARE("or", ports_logic, 2U),
    NODE_BARE("not", ports_not, 1U),
    NODE("edge", ports_edge, 1U, params_edge),
    NODE("map_state", ports_map_state, 1U, params_map_state),
    NODE("map_colour", ports_map_colour, 1U, params_map_colour),
    NODE("scale", ports_scale, 1U, params_scale),
    NODE("math", ports_math, 2U, params_math),
    NODE("hyst", ports_num_bool, 1U, params_hyst),
    NODE_BARE("latch", ports_latch, 2U),
    NODE("delay", ports_same, 1U, params_delay),
    NODE("debounce", ports_same, 1U, params_debounce),
    NODE("stale", ports_stale, 1U, params_stale),
    NODE_BARE("latest", ports_latest, 2U),
    NODE_BARE("select", ports_select, 3U),
    NODE("fx.solid", ports_fx, 1U, params_solid),
    NODE("fx.fade", ports_fx, 1U, params_fade),
    NODE("fx.blink", ports_fx, 1U, params_blink),
    NODE("fx.pulse", ports_fx, 1U, params_pulse),
    NODE("fx.gradient", ports_gradient, 1U, params_gradient),
    NODE("fx.rotate", ports_fx, 1U, params_rotate),
    NODE("fx.level", ports_level, 2U, params_level),
    NODE("fx.off", ports_off, 1U, params_off),
};
_Static_assert((sizeof(table) / sizeof(table[0])) == ((size_t)FLOW_N_END - 1U), "node types");

const struct flow_colour_name flow_colours[FLOW_N_COLOURS] = {
    {"red", 0xFFU, 0U, 0U},	  {"green", 0U, 0xFFU, 0U},	{"blue", 0U, 0U, 0xFFU},
    {"yellow", 0xFFU, 0xD0U, 0U}, {"orange", 0xFFU, 0x60U, 0U}, {"white", 0xFFU, 0xFFU, 0xFFU},
    {"purple", 0xA0U, 0U, 0xFFU}, {"cyan", 0U, 0xFFU, 0xFFU},	{"off", 0U, 0U, 0U},
};

static const char *const state_names[] = {"unknown",  "building", "success",
					  "unstable", "failure",  "aborted"};
_Static_assert((sizeof(state_names) / sizeof(state_names[0])) == (size_t)FLOW_STATE_USER, "states");

static const char *const err_names[] = {
    "FLOW_OK",
    "FLOW_ERR_SIZE",
    "FLOW_ERR_SYNTAX",
    "FLOW_ERR_DEPTH",
    "FLOW_ERR_DUP_KEY",
    "FLOW_ERR_UNKNOWN_KEY",
    "FLOW_ERR_UTF8",
    "FLOW_ERR_CHARSET",
    "FLOW_ERR_NUMBER",
    "FLOW_ERR_SCHEMA",
    "FLOW_ERR_UNKNOWN_NODE",
    "FLOW_ERR_UNKNOWN_ID",
    "FLOW_ERR_UNKNOWN_PORT",
    "FLOW_ERR_WIRE_DIR",
    "FLOW_ERR_PARAM_MISSING",
    "FLOW_ERR_PARAM_RANGE",
    "FLOW_ERR_TYPE",
    "FLOW_ERR_CMP_OPERAND",
    "FLOW_ERR_FANIN",
    "FLOW_ERR_UNWIRED",
    "FLOW_ERR_CYCLE",
    "FLOW_ERR_DUP_ID",
    "FLOW_ERR_DUP_ROW",
    "FLOW_ERR_STATE_NAME",
    "FLOW_ERR_LIMIT_NODES",
    "FLOW_ERR_LIMIT_WIRES",
    "FLOW_ERR_LIMIT_FX",
    "FLOW_ERR_LIMIT_POLL",
    "FLOW_ERR_LIMIT_FLOWS",
    "FLOW_ERR_LIMIT_ROWS",
    "FLOW_ERR_LIMIT_POOL",
    "FLOW_ERR_LIMIT_STRING",
    "FLOW_ERR_HOST",
    "FLOW_ERR_SLOT",
    "FLOW_ERR_COMPACT",
    "FLOW_ERR_CRC",
    "FLOW_ERR_NEWER",
};
_Static_assert((sizeof(err_names) / sizeof(err_names[0])) == (size_t)FLOW_ERR_COUNT, "error names");

const struct flow_node_desc *flow_desc(uint8_t type)
{
	return ((type >= 1U) && (type < (uint8_t)FLOW_N_END)) ? &table[type - 1U] : NULL;
}

bool flow_name_is(const char *name, const char *text, size_t len)
{
	return (strlen(name) == len) && (memcmp(name, text, len) == 0);
}

uint8_t flow_type_of(const char *name, size_t len)
{
	for (uint8_t type = 1U; type < (uint8_t)FLOW_N_END; type++) {
		if (flow_name_is(table[type - 1U].name, name, len)) {
			return type;
		}
	}
	return 0U;
}

const char *flow_err_name(enum flow_err err)
{
	return ((unsigned int)err < (unsigned int)FLOW_ERR_COUNT) ? err_names[err] : "FLOW_ERR_?";
}

bool flow_is_fx(uint8_t type)
{
	return (type >= (uint8_t)FLOW_N_FX_SOLID) && (type <= (uint8_t)FLOW_N_FX_OFF);
}

bool flow_is_poll(uint8_t type)
{
	return (type == (uint8_t)FLOW_N_SRC_POLL) || (type == (uint8_t)FLOW_N_SRC_JENKINS);
}

uint16_t flow_get_le16(const uint8_t *p)
{
	return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

void flow_put_le16(uint8_t *p, uint16_t v)
{
	p[0] = (uint8_t)(v & 0xFFU);
	p[1] = (uint8_t)(v >> 8);
}

int32_t flow_get_le32(const uint8_t *p)
{
	uint32_t u = (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) |
		     ((uint32_t)p[3] << 24);

	/* without an implementation-defined conversion of a value above INT32_MAX */
	return (u <= (uint32_t)INT32_MAX) ? (int32_t)u : (-(int32_t)(UINT32_MAX - u) - 1);
}

void flow_put_le32(uint8_t *p, int32_t v)
{
	uint32_t u = (uint32_t)v;

	p[0] = (uint8_t)(u & 0xFFU);
	p[1] = (uint8_t)((u >> 8) & 0xFFU);
	p[2] = (uint8_t)((u >> 16) & 0xFFU);
	p[3] = (uint8_t)(u >> 24);
}

bool flow_rec_next(const struct flow_doc *doc, const struct flow_node *node, uint16_t *pos,
		   struct flow_rec *rec)
{
	const uint8_t *p = &doc->pool[node->params_off];
	uint32_t left = (uint32_t)node->params_len - *pos;

	if (left < FLOW_REC_HEAD) {
		return false;
	}
	rec->param = (uint8_t)(p[*pos] - 1U);
	rec->len = flow_get_le16(&p[*pos + 1U]);
	rec->value = &p[*pos + FLOW_REC_HEAD];
	if (rec->len > (left - FLOW_REC_HEAD)) {
		return false;
	}
	*pos = (uint16_t)(*pos + FLOW_REC_HEAD + rec->len);
	return true;
}

bool flow_rec_find(const struct flow_doc *doc, const struct flow_node *node, uint8_t param,
		   struct flow_rec *rec)
{
	uint16_t pos = 0U;

	while (flow_rec_next(doc, node, &pos, rec)) {
		if (rec->param == param) {
			return true;
		}
	}
	return false;
}

int32_t flow_param_int(const struct flow_doc *doc, const struct flow_node *node, uint8_t param)
{
	const struct flow_param_desc *desc = &flow_desc(node->type)->params[param];
	struct flow_rec rec;

	if (!flow_rec_find(doc, node, param, &rec)) {
		return desc->dflt;
	}
	return (desc->kind == (uint8_t)FLOW_K_INT) ? flow_get_le32(rec.value)
						   : (int32_t)rec.value[0];
}

uint16_t flow_const_len(const uint8_t *p, uint16_t max)
{
	uint16_t len = 0U;

	if (max >= 2U) {
		if (p[0] == FLOW_TAG_NUMBER) {
			len = 5U;
		} else if (p[0] == FLOW_TAG_BOOL) {
			len = (p[1] <= 1U) ? 2U : 0U;
		} else if (p[0] == FLOW_TAG_TEXT) {
			len = (p[1] <= FLOW_TEXT_MAX) ? (uint16_t)(2U + p[1]) : 0U;
		} else {
			/* an unknown tag */
		}
	}
	return (len <= max) ? len : 0U;
}

int flow_state_id(const struct flow_doc *doc, const char *name, size_t len)
{
	for (int i = 0; i < (int)FLOW_STATE_USER; i++) {
		if (flow_name_is(state_names[i], name, len)) {
			return i;
		}
	}
	for (int i = 0; i < (int)doc->n_states; i++) {
		if (flow_name_is(doc->state_name[i], name, len)) {
			return (int)FLOW_STATE_USER + i;
		}
	}
	return -1;
}

const char *flow_state_builtin(uint8_t id) { return state_names[id]; }

const char *flow_state_text(const struct flow_doc *doc, uint8_t id)
{
	if (id < (uint8_t)FLOW_STATE_USER) {
		return state_names[id];
	}
	return ((id - (uint8_t)FLOW_STATE_USER) < (int)doc->n_states)
		   ? doc->state_name[id - (uint8_t)FLOW_STATE_USER]
		   : NULL;
}
