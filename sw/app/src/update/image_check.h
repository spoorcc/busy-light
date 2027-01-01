/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Reads a firmware file (SW-040, SW-041, plan 40 section 4.2): the header of MCUboot, the image,
 * the records that the signature covers, and the other records. Pure C. The file is untrusted
 * input: anybody can make it, so each number in it is compared with the size of the file before its
 * use.
 *
 * It accepts less than MCUboot does. A record under the signature that it does not know is refused;
 * an unknown record outside is skipped, for a second signature later (ADR-0052). It does not check
 * the hash or the signature: see image_sign.h.
 */
#ifndef LUMNAL_IMAGE_CHECK_H
#define LUMNAL_IMAGE_CHECK_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define IMAGE_HASH_LEN 32U
#define IMAGE_SIGNATURE_MAX 72U /* ECDSA P-256 in DER */

struct image_info {
	uint32_t file_size;   /* header, image and records */
	uint32_t hashed_size; /* what the hash covers */
	uint8_t major, minor;
	uint16_t revision;
	uint32_t build;
	uint16_t hardware, data_format;
	uint8_t hash[IMAGE_HASH_LEN];
	bool has_key;			  /* the file names its key */
	uint8_t key_hash[IMAGE_HASH_LEN]; /* the bootloader looks for this key */
	uint16_t signature_len;		  /* 0: the file has no signature */
	uint8_t signature[IMAGE_SIGNATURE_MAX];
};

/* 0, or a negative error. */
struct image_read {
	int (*read)(void *user, uint32_t at, uint8_t *to, size_t len);
	void *user;
};

/* What this device takes, and the hash of the firmware that runs. */
struct image_want {
	uint32_t max; /* of a file */
	uint16_t hardware, data_format;
	uint8_t hash[IMAGE_HASH_LEN];
};

/*
 * 0, or: -EFBIG (too large), -ENOEXEC (not a firmware file, or damaged), -ENODEV (another product),
 * -ENXIO (other hardware), -EPROTO (an older data format), -EALREADY (the firmware that runs), -EIO
 * (it cannot be read).
 */
int image_check(const struct image_read *from, uint32_t file_size, const struct image_want *want,
		struct image_info *to);

/* The hash of an image in a slot of max bytes, for the firmware that runs: what follows the image
 * does not matter. 0, -ENOEXEC or -EIO, or -ENODEV: the product record is not ours. */
int image_hash(const struct image_read *from, uint32_t max, uint8_t hash[IMAGE_HASH_LEN]);

#endif
