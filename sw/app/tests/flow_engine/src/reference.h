/* SPDX-License-Identifier: Apache-2.0 */
/*
 * A second, simple interpreter of one flow, written from annex section 6 and not from the engine
 * (plan 30 T4). It works on the document, looks every wire up by a search and keeps whole values.
 * It takes the tables of the format (flow_desc) as given; the suite flow_validate checks those.
 */
#ifndef REFERENCE_H
#define REFERENCE_H

#include "flow/flow_desc.h"

struct ref_value {
	bool valid;
	bool fresh;
	bool none;
	enum flow_type type;
	int64_t num;
	char text[FLOW_TEXT_MAX + 1U]; /* of a text; of a state its name */
	uint32_t ms;
};

struct ref_effect {
	uint16_t node;
	struct ref_value in[2];
};

struct ref_flow {
	const struct flow_doc *doc;
	struct ref_value out[CONFIG_LUMNAL_FLOW_NODES_MAX][FLOW_OUT_MAX];
	struct {
		bool waits;
		uint32_t due;
		struct ref_value held;
		bool last;
	} own[CONFIG_LUMNAL_FLOW_NODES_MAX];
	uint16_t n_effects;
	struct ref_effect effect[CONFIG_LUMNAL_FLOW_FX_MAX];
};

enum ref_pass { REF_START, REF_INPUT, REF_TIME };

/* How often a node of each type gave an output or an effect. */
extern unsigned long ref_used[FLOW_N_END];

void ref_load(struct ref_flow *r, const struct flow_doc *doc, uint32_t now);
/* Before the outputs of a source are set. */
void ref_begin(struct ref_flow *r);
void ref_number(struct ref_flow *r, uint16_t node, uint8_t port, int64_t num, uint32_t ms);
void ref_text(struct ref_flow *r, uint16_t node, uint8_t port, const char *text, uint32_t ms);
void ref_pass(struct ref_flow *r, enum ref_pass kind, uint32_t now);

#endif /* REFERENCE_H */
