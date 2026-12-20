/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Restricted JSON extraction for the status sources (ADR-0005 items 2 and 3, SYS-006). The caller gives a
 * JSON text and a pointer to one scalar; the result is that scalar. Pure C, no OS calls, no allocation.
 *
 * Limits: input 8 KiB; nesting 32 levels, also in parts that are skipped; pointer at most 64 characters and
 * 8 segments; a segment is an object key or an array index; no escapes (~) and no wildcards in a pointer.
 * A target number is an integer that fits 32 bits, or a decimal with at most 6 fractional digits, without an
 * exponent. A target text is at most 64 characters. A document with a syntax error anywhere is refused.
 * Duplicate keys on the pointer's path are refused; duplicate keys elsewhere are skipped.
 */
#ifndef LUMNAL_CORE_STATUS_JSON_H
#define LUMNAL_CORE_STATUS_JSON_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define STATUS_JSON_MAX_INPUT 8192U
#define STATUS_JSON_MAX_DEPTH 32U
#define STATUS_JSON_MAX_PATH 64U
#define STATUS_JSON_MAX_SEGMENTS 8U
#define STATUS_JSON_MAX_TEXT 64U

enum status_value_type {
	STATUS_VALUE_TEXT = 0,
	STATUS_VALUE_NUMBER,
	STATUS_VALUE_BOOL,
	STATUS_VALUE_NULL,
};

struct status_value {
	enum status_value_type type;
	char text[STATUS_JSON_MAX_TEXT + 1U];
	size_t text_len;
	int64_t micro; /* a number times 10^6 */
	bool boolean;
};

/* Checks a restricted pointer. Returns 0, -EINVAL (syntax) or -EMSGSIZE (length or segment count). */
int status_json_check_pointer(const char *pointer);

/*
 * Extracts the scalar at pointer. Returns 0; -ENOENT when the path does not exist or the value is not
 * on it; -EINVAL for a syntax error, a duplicate key on the path, a container as target, or a target
 * outside the number and text rules; -EMSGSIZE for a limit.
 */
int status_json_extract(const char *text, size_t len, const char *pointer, struct status_value *out);

#endif /* LUMNAL_CORE_STATUS_JSON_H */
