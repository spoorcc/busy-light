/* SPDX-License-Identifier: Apache-2.0 */
/* The rules of a flow (SW-012; annex sections 3, 8 and 12). This is the oracle for the format. */
#ifndef LUMNAL_FLOW_VALIDATE_H
#define LUMNAL_FLOW_VALIDATE_H

#include <stddef.h>

#include "flow_types.h"

struct flow_param_desc;

/*
 * Checks every rule of one flow and puts nodes and wires in canonical order (annex section 2).
 * Returns 0, or -EINVAL with *err. After an error the document has no meaning.
 */
int flow_validate(struct flow_doc *doc, struct flow_error *err);

/* The names of the declared states: characters, and no repeated or built-in name. */
int flow_validate_states(const struct flow_doc *doc, struct flow_error *err);
/* The checks before the wires: texts, ids, parameters (the parser runs them before the wires). */
int flow_validate_nodes(const struct flow_doc *doc, struct flow_error *err);

/* Form, characters and range of one parameter value. FLOW_ERR_COMPACT: not the form of a value. */
enum flow_err flow_param_check(const struct flow_doc *doc, const struct flow_param_desc *desc,
			       const uint8_t *value, uint16_t len);

enum flow_charset { FLOW_CS_DISPLAY, FLOW_CS_ID, FLOW_CS_SLOT, FLOW_CS_ASCII };
bool flow_charset_ok(enum flow_charset cs, const char *text, size_t len);

/* Writes n_in and in_wire of every node from the wires. Checks ids, ports, direction and fan-in. */
int flow_link_wires(struct flow_doc *doc, struct flow_error *err);

/*
 * The limits over all enabled flows, one document at a time. Clear the accumulator with memset
 * before the first document. A document that does not fit leaves it unchanged.
 */
struct flow_set_acc {
	uint16_t nodes;
	uint16_t wires;
	uint16_t cells; /* output ports */
	uint16_t arena; /* bytes of decoded parameters */
	uint8_t fx;
	uint8_t poll;
	uint8_t manual;
	uint8_t flows;
};
int flow_set_add(struct flow_set_acc *acc, const struct flow_doc *doc, struct flow_error *err);

/* The bytes that the decoded parameters of a node need in the engine; a multiple of 4. */
uint16_t flow_decoded_size(const struct flow_doc *doc, const struct flow_node *node);

#endif /* LUMNAL_FLOW_VALIDATE_H */
