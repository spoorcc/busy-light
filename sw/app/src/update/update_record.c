/* SPDX-License-Identifier: Apache-2.0 */
/* See update_record.h. */
#include "update/update_record.h"

#include <errno.h>
#include <string.h>

#define AT_FROM 4U /* after the result, the reason and two zero bytes */
#define AT_TO (AT_FROM + UPDATE_HASH_PART)

int update_record_read(const uint8_t *data, size_t len, struct update_record *to)
{
	*to = (struct update_record){.result = (uint8_t)RESULT_NONE};
	if ((len != UPDATE_RECORD_LEN) || (data[0] < (uint8_t)RESULT_TRIED) ||
	    (data[0] > (uint8_t)RESULT_BACK)) {
		return -EBADMSG;
	}
	to->result = data[0];
	to->reason = data[1];
	for (size_t i = 0U; i < UPDATE_HASH_PART; i++) {
		to->from[i] = data[AT_FROM + i];
		to->to[i] = data[AT_TO + i];
	}
	return 0;
}

void update_record_write(const struct update_record *r, uint8_t to[UPDATE_RECORD_LEN])
{
	to[0] = r->result;
	to[1] = r->reason;
	to[2] = 0U;
	to[3] = 0U;
	for (size_t i = 0U; i < UPDATE_HASH_PART; i++) {
		to[AT_FROM + i] = r->from[i];
		to[AT_TO + i] = r->to[i];
	}
}

bool update_record_look(struct update_record *r, const uint8_t running[IMAGE_HASH_LEN],
			bool confirmed)
{
	if (r->result != (uint8_t)RESULT_TRIED) {
		return false;
	}
	if (memcmp(running, r->to, UPDATE_HASH_PART) == 0) {
		r->result = confirmed ? (uint8_t)RESULT_OK : r->result;
		return confirmed;
	}
	if (memcmp(running, r->from, UPDATE_HASH_PART) == 0) {
		r->result = (uint8_t)RESULT_BACK;
	} else { /* someone flashed it over USB */
		*r = (struct update_record){.result = (uint8_t)RESULT_NONE};
	}
	return true;
}
