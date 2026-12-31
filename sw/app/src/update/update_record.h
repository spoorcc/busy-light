/* SPDX-License-Identifier: Apache-2.0 */
/*
 * What Lumnal knows about the last update after a restart (SW-043; plan 40 section 4.5): the
 * settings item CFG_ID_UPDATE. Pure C.
 */
#ifndef LUMNAL_UPDATE_RECORD_H
#define LUMNAL_UPDATE_RECORD_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "update/image_check.h"

#define UPDATE_RECORD_LEN 20U
#define UPDATE_HASH_PART 8U /* the first bytes of a hash */

/* The numbers are in the flash: they stay for ever. */
enum update_result {
	RESULT_NONE = 0,
	RESULT_TRIED = 1, /* the next start tries it, or it runs on trial */
	RESULT_OK = 2,
	RESULT_BACK = 3 /* the old firmware runs again */
};
#define REASON_NOT_KNOWN 0U
#define REASON_NOT_HEALTHY 1U /* the new firmware gave up after 25 s */

struct update_record {
	uint8_t result; /* enum update_result */
	uint8_t reason;
	uint8_t from[UPDATE_HASH_PART], to[UPDATE_HASH_PART];
};

/* 0, or -EBADMSG: not a record; then *to has RESULT_NONE. */
int update_record_read(const uint8_t *data, size_t len, struct update_record *to);
void update_record_write(const struct update_record *r, uint8_t to[UPDATE_RECORD_LEN]);

/* The result of a trial, from the firmware that runs. True: the record changed; store it. */
bool update_record_look(struct update_record *r, const uint8_t running[IMAGE_HASH_LEN],
			bool confirmed);

#endif
