/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The records in the payload of a settings image (SW-023; plan 33, section 4.1): number (2 bytes),
 * length (2 bytes), data, zero bytes up to a multiple of 4. Little endian. Pure C. The input is
 * untrusted: every length is checked before use.
 */
#ifndef LUMNAL_CFG_RECORDS_H
#define LUMNAL_CFG_RECORDS_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "cfg_store.h"

/* The numbers stay for ever: a stored number never gets another meaning. */
enum cfg_id {
	CFG_ID_FLOW = 1,	 /* name of the selected flow, 1 to 32 bytes, no zero at the end */
	CFG_ID_WIFI = 2,	 /* wifi/wifi_record.h */
	CFG_ID_WEB_PASSWORD = 3, /* web/web_hash.h */
	CFG_ID_MARK_KEY = 4,	 /* 32 random bytes */
	CFG_ID_DEVICE_NAME = 5,	 /* 1 to 32 characters, no zero at the end */
	CFG_ID_MAX_BRIGHTNESS = 6,	/* 1 byte, 10 to 100 */
	CFG_ID_NEW_TOKEN = 7,		/* 16 random bytes: goes before CFG_ID_PUSH_TOKEN */
	CFG_ID_RESET = 8,		/* 1 byte, enum reset_kind: it is not complete */
	CFG_ID_FALLBACK_PASSPHRASE = 9, /* the second copy of CFG_ID_PASSPHRASE (ADR-0049) */
	CFG_ID_UPDATE = 10,		/* update/update_record.h */
	/* in the partition of the identity only (SW-027) */
	CFG_ID_PRIVATE_KEY = 100, /* 32 bytes, P-256 */
	CFG_ID_CERTIFICATE = 101, /* DER, up to 512 bytes */
	CFG_ID_PUSH_TOKEN = 102,  /* 16 random bytes */
	CFG_ID_PASSPHRASE = 103,  /* 16 characters: the one on the label */
	/* in the partition of the connection only (SW-029) */
	CFG_ID_CONNECTION = 200 /* poll/connection.h */
};

/* n = 0 deletes the record. */
struct cfg_change {
	uint16_t id;
	const void *from;
	size_t n;
};

/* Length of the data, or -ENOENT, or -EMSGSIZE if it does not fit in cap. */
int cfg_records_get(const uint8_t *p, size_t len, uint16_t id, void *to, size_t cap);

/* True: the record has these n bytes, or n = 0 and there is no record. */
bool cfg_records_same(const uint8_t *p, size_t len, uint16_t id, const void *with, size_t n);

/* Replaces or adds a record; n = 0 deletes it. len is at most CFG_PAYLOAD_MAX. The new length of
 * the payload. Without a change: -ENOSPC; -EINVAL if the data has the text LMN1 at a multiple of 4
 * (plan 33, rule 14). The payload must have passed cfg_records_check. */
int cfg_records_set(uint8_t p[CFG_PAYLOAD_MAX], size_t len, uint16_t id, const void *from,
		    size_t n);

/* The same for more records together: all, or none. The numbers must differ. */
int cfg_records_set_all(uint8_t p[CFG_PAYLOAD_MAX], size_t len, const struct cfg_change *c,
			size_t count);

/* Length of the part before the first bad record: too long, or a number that occurred before. */
size_t cfg_records_check(const uint8_t *p, size_t len);

#endif /* LUMNAL_CFG_RECORDS_H */
