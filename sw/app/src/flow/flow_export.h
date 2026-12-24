/* SPDX-License-Identifier: Apache-2.0 */
/* The canonical text and the stored form of a flow (SYS-059, SW-017; annex sections 2 and 13). */
#ifndef LUMNAL_FLOW_EXPORT_H
#define LUMNAL_FLOW_EXPORT_H

#include <stddef.h>

#include "flow_types.h"

#define FLOW_COMPACT_HEAD 16U
#define FLOW_COMPACT_NODE 26U
/* The longest stored form of one flow. */
#define FLOW_COMPACT_MAX                                                                           \
	(FLOW_COMPACT_HEAD + 8U + (CONFIG_LUMNAL_FLOW_NODES_MAX * FLOW_COMPACT_NODE) +             \
	 (CONFIG_LUMNAL_FLOW_WIRES_MAX * 4U) + (FLOW_STATES_MAX * (FLOW_ID_MAX + 1U)) + 245U +     \
	 2U + CONFIG_LUMNAL_FLOW_POOL_MAX)

/* Both writers need a document that flow_validate accepted. -ENOSPC when buf is too small; then the
 * content of buf has no meaning. The text has no NUL at the end. */
int flow_export_text(const struct flow_doc *doc, char *buf, size_t cap, size_t *len);
int flow_export_compact(const struct flow_doc *doc, uint8_t *buf, size_t cap, size_t *len);

/* Reads untrusted bytes: checks every length, count and index, the CRC, and then flow_validate.
 * Returns 0, or -EINVAL with *err. */
int flow_import_compact(const uint8_t *buf, size_t len, struct flow_doc *out,
			struct flow_error *err);

/* CRC-32 of annex section 13. */
uint32_t flow_crc32(const uint8_t *p, size_t len);

#endif /* LUMNAL_FLOW_EXPORT_H */
