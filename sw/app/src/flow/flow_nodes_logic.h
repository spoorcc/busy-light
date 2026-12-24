/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The image of the enabled flows in RAM and the evaluation of one node (SYS-056; annex sections 3,
 * 4 and 6; detailed design sections 2.2, 4.3 and 6.4). No queue, no pass and no effect here:
 * flow_engine.c owns those.
 */
#ifndef LUMNAL_FLOW_NODES_LOGIC_H
#define LUMNAL_FLOW_NODES_LOGIC_H

#include "flow_desc.h"

#define FLOW_NO_CELL 0xFFFFU
/* No node has more than 3 outputs, only src.poll has 5. */
#define FLOW_CELLS_MAX                                                                             \
	((3U * (uint32_t)CONFIG_LUMNAL_FLOW_NODES_MAX) +                                           \
	 (2U * (uint32_t)CONFIG_LUMNAL_FLOW_POLL_MAX))

#define FLOW_CELL_VALID 1U
#define FLOW_CELL_NONE 2U  /* the colour "none" */
#define FLOW_CELL_FRESH 4U /* emitted in this pass; for an event: fired in this pass */

/* One output value. The type is fixed at load. */
struct flow_cell {
	uint8_t type; /* enum flow_type */
	uint8_t flags;
	uint16_t text; /* text slot of a text value */
	uint32_t produced_ms;
	int32_t v; /* number, bool (0 or 1), state id; a colour is 0x00RRGGBB */
};

struct flow_rt_node {
	uint8_t type; /* enum flow_node_type */
	uint8_t flow;
	uint8_t n_in;
	bool armed;		       /* due_ms counts */
	uint16_t in_cell[FLOW_IN_MAX]; /* FLOW_NO_CELL: unwired */
	uint16_t out_cell;	       /* the first output; the others follow */
	uint16_t par;		       /* first parameter word in the arena */
	uint8_t held_flags; /* delay, debounce: the waiting value; edge: the last input */
	int32_t held_v;
	uint32_t due_ms;
};

struct flow_image {
	uint16_t n_nodes;
	uint16_t n_cells;
	uint16_t n_words; /* used words of the arena */
	uint8_t n_texts;
	uint8_t n_flows;
	uint16_t node_end[CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX];
	uint16_t cell_end[CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX];
	struct flow_rt_node node[CONFIG_LUMNAL_FLOW_NODES_MAX];
	struct flow_cell cell[FLOW_CELLS_MAX];
	/*
	 * One word per parameter of a node in table order. An integer, boolean or enum is the value
	 * or its default. Any other kind is the arena byte offset of length (2) and bytes, padded
	 * to 4, or 0 when it is absent.
	 */
	uint32_t arena[CONFIG_LUMNAL_FLOW_ARENA_MAX / 4];
	char text[CONFIG_LUMNAL_FLOW_POLL_MAX][FLOW_TEXT_MAX + 1U];
	uint8_t n_states[CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX];
	char state_name[CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX][FLOW_STATES_MAX][FLOW_ID_MAX + 1U];
};

enum flow_eval {
	FLOW_EV_NONE,	 /* did not compute */
	FLOW_EV_HELD,	 /* computed, and emits later or not at all */
	FLOW_EV_EMITTED, /* its output cell is fresh */
	FLOW_EV_EFFECT	 /* an fx node computed: the engine starts or stops the effect */
};

/* A parameter by its position in the table (flow_desc). */
int32_t flow_par_int(const struct flow_image *img, const struct flow_rt_node *node, uint8_t param);
/* The bytes of a url, pointer, slot, constant, colour, stops or rows. NULL when absent. */
const uint8_t *flow_par_bytes(const struct flow_image *img, const struct flow_rt_node *node,
			      uint8_t param, uint16_t *len);

const char *flow_image_state_text(const struct flow_image *img, uint8_t flow, int32_t id);
/* The state with this name in a flow, or FLOW_STATE_UNKNOWN. */
int32_t flow_image_state_id(const struct flow_image *img, uint8_t flow, const char *name);

/* The cell of an input. An unwired input reads as a cell that is not valid. */
const struct flow_cell *flow_node_in(const struct flow_image *img, const struct flow_rt_node *node,
				     uint8_t port);

/* Writes an output cell and marks it fresh. */
struct flow_emit {
	int32_t v;
	uint32_t produced_ms;
	uint8_t none; /* FLOW_CELL_NONE or 0 */
};
void flow_cell_emit(struct flow_cell *cell, struct flow_emit out);

/* The state of a node before the initial pass (annex sections 3, 6.0 and 6.4). */
void flow_node_start(struct flow_image *img, uint32_t now_ms, struct flow_rt_node *node);
bool flow_node_due(const struct flow_rt_node *node, uint32_t now_ms);
/* A timed node whose time has come: it emits what it holds (annex rule 10). */
enum flow_eval flow_node_fire(struct flow_image *img, uint32_t now_ms, struct flow_rt_node *node);
/*
 * Runs a node when an input is fresh, or always in the initial pass, and when its inputs allow it
 * (annex rules 0 and 2). A source never runs here.
 */
enum flow_eval flow_node_input(struct flow_image *img, uint32_t now_ms, struct flow_rt_node *node,
			       bool initial);

#endif /* LUMNAL_FLOW_NODES_LOGIC_H */
