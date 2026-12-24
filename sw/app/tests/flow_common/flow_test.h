/* SPDX-License-Identifier: Apache-2.0 */
/* Shared by the flow suites: the corpus and a generator with a fixed seed. */
#ifndef FLOW_TEST_H
#define FLOW_TEST_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "flow/flow_types.h"

struct corpus_case {
	const char *name;
	enum flow_err want;
	bool stored;
	const uint8_t *data;
	size_t len;
};

/* xorshift32: the same sequence on every host. */
static inline uint32_t test_rand(uint32_t *state)
{
	uint32_t x = *state;

	x ^= x << 13;
	x ^= x >> 17;
	x ^= x << 5;
	*state = x;
	return x;
}

#endif /* FLOW_TEST_H */
