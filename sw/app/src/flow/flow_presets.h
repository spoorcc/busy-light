/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The flows that ship with the firmware (SYS-061, plan 30 section 4.6). The build makes
 * flow_presets_data.c from presets/ with scripts/flow_presets_to_c.py. Each one is the canonical
 * text of a flow and goes through flow_parse and flow_validate like any other flow.
 */
#ifndef LUMNAL_FLOW_PRESETS_H
#define LUMNAL_FLOW_PRESETS_H

#include <stddef.h>

struct flow_preset {
	const char *name; /* the file name without its ending */
	const char *text; /* no NUL at the end */
	size_t len;
};
extern const struct flow_preset flow_presets[];
extern const size_t flow_presets_count;

#endif /* LUMNAL_FLOW_PRESETS_H */
