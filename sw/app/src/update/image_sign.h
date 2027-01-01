/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The hash and the signature of a firmware file (SW-040, SYS-029, plan 40 section 4.3), after
 * image_check. Each check in the list of image_sign.c must be good, so a second mechanism is one
 * more entry (ADR-0052). The bootloader checks the ECDSA signature again.
 */
#ifndef LUMNAL_IMAGE_SIGN_H
#define LUMNAL_IMAGE_SIGN_H

#include <stdint.h>

#include <psa/crypto.h>

#include "update/image_check.h"

#define IMAGE_SIGN_PASS 16384U /* bytes in one step */
#define IMAGE_KEY_LEN 65U      /* a point of P-256, not compressed */

/* The public key of the bootloader. The build makes it: scripts/update_key_to_c.py. */
extern const uint8_t image_key[IMAGE_KEY_LEN];
/* SHA-256 of its DER form: with it, the bootloader finds the key of a file. */
extern const uint8_t image_key_hash[IMAGE_HASH_LEN];

struct image_sign {
	const struct image_read *from;
	const struct image_info *info;
	psa_hash_operation_t hash;
	uint32_t at;
	int result; /* 1: not ready */
};

/* from and *info must stay until the last step. 0, or -EIO. */
int image_sign_begin(struct image_sign *s, const struct image_read *from,
		     const struct image_info *i);
/* 1: go on, 0: good, -EBADMSG: wrong hash, -EACCES: wrong or no signature, -EIO. The result stays.
 */
int image_sign_step(struct image_sign *s);
/* Before the end only. After it nothing is open. */
void image_sign_stop(struct image_sign *s);

#endif
