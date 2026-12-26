/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The JSON bodies that the pages of the device send (SYS-012, SYS-014, SW-026; plan 39 section
 * 4.9): one object with known members, without objects or lists in it. Pure C. The input is
 * untrusted.
 */
#ifndef LUMNAL_WEB_JSON_H
#define LUMNAL_WEB_JSON_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define WEB_FIELDS_MAX 32U

/* A text as it stands in the body. */
struct web_raw {
	const uint8_t *at;
	size_t len;
};

/* One of text, raw, flag and number is not NULL. */
struct web_field {
	const char *name;
	char *text; /* gets the text with a zero at its end; no zero byte is in it */
	size_t cap;
	struct web_raw *raw; /* for a long text without an escape, such as base64 */
	bool *flag;
	uint32_t *number; /* 1 to 6 digits */
	bool optional;
};

/*
 * NULL: the body is good. Else the name of the field that is wrong or not there, or "" for a body
 * that is no such object, has another member, or has one two times. *given: a bit for each field
 * that the body has. After an error the texts can have a part of the input.
 */
const char *web_json_read(const uint8_t *body, size_t len, const struct web_field *fields,
			  size_t count, uint32_t *given);

#endif /* LUMNAL_WEB_JSON_H */
