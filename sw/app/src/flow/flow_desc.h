/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The one table of node types (annex section 8, detailed design section 3.2) and the access to the
 * parameter records of a document (annex section 13). scripts/check_flow_annex.py compares the
 * table with the annex.
 */
#ifndef LUMNAL_FLOW_DESC_H
#define LUMNAL_FLOW_DESC_H

#include <stddef.h>

#include "flow_types.h"

/* The position in the table of annex section 8, counted from 1: part of the stored form. */
enum flow_node_type {
	FLOW_N_SRC_PUSH = 1,
	FLOW_N_SRC_POLL,
	FLOW_N_SRC_JENKINS,
	FLOW_N_SRC_TIMER,
	FLOW_N_SRC_MANUAL,
	FLOW_N_CMP,
	FLOW_N_IN_RANGE,
	FLOW_N_AND,
	FLOW_N_OR,
	FLOW_N_NOT,
	FLOW_N_EDGE,
	FLOW_N_MAP_STATE,
	FLOW_N_MAP_COLOUR,
	FLOW_N_SCALE,
	FLOW_N_MATH,
	FLOW_N_HYST,
	FLOW_N_LATCH,
	FLOW_N_DELAY,
	FLOW_N_DEBOUNCE,
	FLOW_N_STALE,
	FLOW_N_LATEST,
	FLOW_N_SELECT,
	FLOW_N_FX_SOLID,
	FLOW_N_FX_FADE,
	FLOW_N_FX_BLINK,
	FLOW_N_FX_PULSE,
	FLOW_N_FX_GRADIENT,
	FLOW_N_FX_ROTATE,
	FLOW_N_FX_LEVEL,
	FLOW_N_FX_OFF,
	FLOW_N_END
};

/* What a port takes or gives: a type, or a rule that needs the type of the wire. */
enum flow_port_rule {
	FLOW_P_EVENT = FLOW_T_EVENT,
	FLOW_P_BOOL = FLOW_T_BOOL,
	FLOW_P_NUMBER = FLOW_T_NUMBER,
	FLOW_P_COLOUR = FLOW_T_COLOUR,
	FLOW_P_STATE = FLOW_T_STATE,
	FLOW_P_TEXT = FLOW_T_TEXT,
	FLOW_P_CMP,    /* number, state or text */
	FLOW_P_MAP,    /* number, text (also a state) or bool */
	FLOW_P_ANY,    /* any type but text */
	FLOW_P_LATEST, /* any type but event and text */
	FLOW_P_SELECT, /* number, colour or state */
	FLOW_P_SAME    /* an output: the type of the data input */
};

struct flow_port_desc {
	const char *name;
	uint8_t rule; /* enum flow_port_rule */
	bool optional;
};

enum flow_param_kind {
	FLOW_K_INT,	   /* int32 */
	FLOW_K_BOOL,	   /* 1 byte */
	FLOW_K_ENUM,	   /* 1 byte, position in names */
	FLOW_K_URL,	   /* text */
	FLOW_K_POINTER,	   /* text */
	FLOW_K_SLOT,	   /* text */
	FLOW_K_CONST,	   /* a tag byte and a value */
	FLOW_K_COLOUR,	   /* kind, r, g, b */
	FLOW_K_COLOUR_ANY, /* the same, and "none" is allowed */
	FLOW_K_STOPS,	   /* a count and colours */
	FLOW_K_ROWS_STATE, /* a count and rows: tagged value, state id */
	FLOW_K_ROWS_COLOUR /* a count and rows: state id, colour */
};

struct flow_param_desc {
	const char *name;
	uint8_t kind; /* enum flow_param_kind */
	bool required;
	int32_t lo;
	int32_t hi; /* for an enum: the number of names less 1 */
	int32_t dflt;
	const char *const *names;
};

struct flow_node_desc {
	const char *name;
	const struct flow_port_desc *ports; /* inputs, then outputs */
	const struct flow_param_desc *params;
	uint8_t n_in;
	uint8_t n_out;
	uint8_t n_params;
};

/* Tag bytes of a constant; a colour starts with its kind. */
#define FLOW_TAG_NUMBER 0U
#define FLOW_TAG_TEXT 1U
#define FLOW_TAG_BOOL 2U
#define FLOW_COLOUR_NONE 0U
#define FLOW_COLOUR_RGB 1U
#define FLOW_COLOUR_LEN 4U
#define FLOW_REC_HEAD 3U /* parameter id and length */

struct flow_colour_name {
	const char *name;
	uint8_t r;
	uint8_t g;
	uint8_t b;
};
#define FLOW_N_COLOURS 9U
extern const struct flow_colour_name flow_colours[FLOW_N_COLOURS]; /* annex section 4, in order */

/* NULL when the type does not exist. */
const struct flow_node_desc *flow_desc(uint8_t type);
/* 0 when no node type has this name. */
uint8_t flow_type_of(const char *name, size_t len);
const char *flow_err_name(enum flow_err err);
bool flow_name_is(const char *name, const char *text, size_t len);

bool flow_is_fx(uint8_t type);
bool flow_is_poll(uint8_t type); /* src.poll and src.jenkins */

int32_t flow_get_le32(const uint8_t *p);
void flow_put_le32(uint8_t *p, int32_t v);
uint16_t flow_get_le16(const uint8_t *p);
void flow_put_le16(uint8_t *p, uint16_t v);

/* One parameter record; value points into the pool. */
struct flow_rec {
	uint8_t param; /* position in the parameter list of the node, from 0 */
	uint16_t len;
	const uint8_t *value;
};
/* Reads the record at *pos of a node and moves *pos. False at the end or when it does not fit. */
bool flow_rec_next(const struct flow_doc *doc, const struct flow_node *node, uint16_t *pos,
		   struct flow_rec *rec);
bool flow_rec_find(const struct flow_doc *doc, const struct flow_node *node, uint8_t param,
		   struct flow_rec *rec);
/* The int32 value of an integer, boolean or enum parameter, or its default. */
int32_t flow_param_int(const struct flow_doc *doc, const struct flow_node *node, uint8_t param);

/* The length of a tagged constant at p, or 0 when it is wrong or longer than max. */
uint16_t flow_const_len(const uint8_t *p, uint16_t max);
/* A built-in or declared state; -1 when there is none with this name. */
int flow_state_id(const struct flow_doc *doc, const char *name, size_t len);
/* The name of a built-in state; id is below FLOW_STATE_USER. */
const char *flow_state_builtin(uint8_t id);
/* NULL when the id does not exist in this flow. */
const char *flow_state_text(const struct flow_doc *doc, uint8_t id);

#endif /* LUMNAL_FLOW_DESC_H */
