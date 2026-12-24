/* SPDX-License-Identifier: Apache-2.0 */
/* Types of the flow modules (plan 30 section 5.2; annex docs/schema/lumnal-flow-1-nodes.md). */
#ifndef LUMNAL_FLOW_TYPES_H
#define LUMNAL_FLOW_TYPES_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "flow_config.h"

#define FLOW_SCHEMA "lumnal.flow/1"
#define FLOW_UNWIRED 0xFFU
#define FLOW_NO_NODE 0xFFFFU

enum flow_type {
	FLOW_T_EVENT,
	FLOW_T_BOOL,
	FLOW_T_NUMBER,
	FLOW_T_COLOUR,
	FLOW_T_STATE,
	FLOW_T_TEXT
};

/* Annex section 3: built-in state ids; the states of a flow follow from FLOW_STATE_USER. */
enum flow_state {
	FLOW_STATE_UNKNOWN,
	FLOW_STATE_BUILDING,
	FLOW_STATE_SUCCESS,
	FLOW_STATE_UNSTABLE,
	FLOW_STATE_FAILURE,
	FLOW_STATE_ABORTED,
	FLOW_STATE_USER
};

/* Annex section 12. flow_err_name() gives the text; the two lists are in the same order. */
enum flow_err {
	FLOW_OK,
	FLOW_ERR_SIZE,
	FLOW_ERR_SYNTAX,
	FLOW_ERR_DEPTH,
	FLOW_ERR_DUP_KEY,
	FLOW_ERR_UNKNOWN_KEY,
	FLOW_ERR_UTF8,
	FLOW_ERR_CHARSET,
	FLOW_ERR_NUMBER,
	FLOW_ERR_SCHEMA,
	FLOW_ERR_UNKNOWN_NODE,
	FLOW_ERR_UNKNOWN_ID,
	FLOW_ERR_UNKNOWN_PORT,
	FLOW_ERR_WIRE_DIR,
	FLOW_ERR_PARAM_MISSING,
	FLOW_ERR_PARAM_RANGE,
	FLOW_ERR_TYPE,
	FLOW_ERR_CMP_OPERAND,
	FLOW_ERR_FANIN,
	FLOW_ERR_UNWIRED,
	FLOW_ERR_CYCLE,
	FLOW_ERR_DUP_ID,
	FLOW_ERR_DUP_ROW,
	FLOW_ERR_STATE_NAME,
	FLOW_ERR_LIMIT_NODES,
	FLOW_ERR_LIMIT_WIRES,
	FLOW_ERR_LIMIT_FX,
	FLOW_ERR_LIMIT_POLL,
	FLOW_ERR_LIMIT_FLOWS,
	FLOW_ERR_LIMIT_ROWS,
	FLOW_ERR_LIMIT_POOL,
	FLOW_ERR_LIMIT_STRING,
	FLOW_ERR_HOST,
	FLOW_ERR_SLOT,
	FLOW_ERR_COMPACT,
	FLOW_ERR_CRC,
	FLOW_ERR_NEWER,
	FLOW_ERR_COUNT
};

/*
 * node: index in the document, or FLOW_NO_NODE. offset: byte offset in the text, or in the compact
 * form; for a rule between nodes it is the offset of the node or wire at fault.
 */
struct flow_error {
	enum flow_err code;
	uint16_t node;
	uint16_t offset;
};

struct flow_node {
	uint8_t type; /* enum flow_node_type */
	char id[FLOW_ID_MAX + 1U];
	uint8_t n_in;
	uint8_t in_wire[FLOW_IN_MAX]; /* wire index or FLOW_UNWIRED */
	uint16_t params_off;	      /* records in the pool, in parameter order */
	uint16_t params_len;
	uint16_t src_off;
};

struct flow_wire {
	uint8_t from_node;
	uint8_t from_port;
	uint8_t to_node;
	uint8_t to_port;
	uint16_t src_off;
};

/* One flow. No pointers. After flow_validate the nodes and wires are in canonical order. */
struct flow_doc {
	char name[FLOW_NAME_MAX + 1U];
	char description[FLOW_DESCR_MAX + 1U];
	char author[FLOW_NAME_MAX + 1U];
	char licence[FLOW_NAME_MAX + 1U];
	char version[FLOW_VERSION_MAX + 1U];
	uint8_t n_states;
	char state_name[FLOW_STATES_MAX][FLOW_ID_MAX + 1U];
	uint16_t n_nodes;
	struct flow_node nodes[CONFIG_LUMNAL_FLOW_NODES_MAX];
	uint16_t n_wires;
	struct flow_wire wires[CONFIG_LUMNAL_FLOW_WIRES_MAX];
	uint16_t pool_len;
	uint8_t pool[CONFIG_LUMNAL_FLOW_POOL_MAX];
};

/* Bounded copy and clear for objects that do not overlap; the caller checked n. */
static inline void flow_copy(void *to, size_t n, const void *from)
{
	uint8_t *d = to;
	const uint8_t *s = from;

	for (size_t i = 0U; i < n; i++) {
		d[i] = s[i];
	}
}

static inline void flow_clear(void *to, size_t n)
{
	uint8_t *d = to;

	for (size_t i = 0U; i < n; i++) {
		d[i] = 0U;
	}
}

#endif /* LUMNAL_FLOW_TYPES_H */
