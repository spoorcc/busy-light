/* SPDX-License-Identifier: Apache-2.0 */
/* The text form of a flow to a document (SW-012, SW-013; annex sections 1, 8 and 12). */
#ifndef LUMNAL_FLOW_PARSE_H
#define LUMNAL_FLOW_PARSE_H

#include <stddef.h>

#include "flow_types.h"

/*
 * Reads one flow. text needs no NUL at the end. No recursion and no pointer into text in *out.
 * Returns 0, or -EINVAL with *err; then *out has no meaning. Call flow_validate next.
 */
int flow_parse(const char *text, size_t len, struct flow_doc *out, struct flow_error *err);

#endif /* LUMNAL_FLOW_PARSE_H */
