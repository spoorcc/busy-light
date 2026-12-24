/* SPDX-License-Identifier: Apache-2.0 */
/* Shared by the files of this suite: one engine, a recording effect port and a scripted clock. */
#ifndef HARNESS_H
#define HARNESS_H

#include "flow/flow_engine.h"

#define SEEN_MAX 64

struct seen {
	uint16_t node;
	uint8_t type;
	uint32_t now_ms;
	struct flow_cell in[2];
};

struct harness {
	struct flow_engine e;
	struct seen seen[SEEN_MAX]; /* effect commands since the last clear, in order */
	unsigned int n_seen;
	unsigned int n_stop;
	uint32_t clock_us;
	uint32_t step_us[8]; /* added by each read of the clock, one after the other */
	unsigned int reads;
	int depth; /* of the lock */
	unsigned int locks;
};
extern struct harness h;

/* A fresh engine with the recording port and the counting lock. */
void harness_init(void);
int flow_parse_ok(const char *json, struct flow_doc *doc, struct flow_error *err);
/* Loads the flows as one set and expects success. */
void harness_load(uint32_t now_ms, const char *const *flows, size_t n);
/* The id of a source: the kind and its number in the set, from 0. */
uint16_t source_of(uint8_t kind, unsigned int nth);
struct flow_value num_value(int32_t v, uint32_t ms);
struct flow_value state_value(int32_t state, uint32_t ms);
struct flow_value text_value(const char *text, uint32_t ms);
struct flow_value event_value(uint32_t ms);

#endif /* HARNESS_H */
