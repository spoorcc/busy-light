/* SPDX-License-Identifier: Apache-2.0 */
/* See image_check.h. The numbers are those of MCUboot (bootutil/image.h). All values are
 * little-endian. */
#include "update/image_check.h"

#include <errno.h>
#include <stdbool.h>
#include <string.h>

#define HEADER_LEN 32U
#define MAGIC 0x96F3B83DU
#define AREA_LEN 4U	  /* the start of an area: magic, and the length with these 4 bytes */
#define AREA_SAFE 0x6908U /* the hash covers it */
#define AREA_OTHER 0x6907U
#define RECORD_LEN 4U /* the start of a record: type and length */
#define T_KEY_HASH 0x0001U
#define T_HASH 0x0010U
#define T_SIGNATURE 0x0022U
#define T_PRODUCT 0x00A0U /* TYPE in scripts/product_record.py */
#define PRODUCT_LEN 8U

struct record {
	uint16_t type, len;
	uint32_t at; /* of its value */
};

struct reader {
	const struct image_read *from;
	struct image_info *to;
	bool hash, product;
};

static uint16_t get16(const uint8_t *p) { return (uint16_t)(p[0] | ((uint32_t)p[1] << 8U)); }

static uint32_t get32(const uint8_t *p)
{
	return (uint32_t)get16(p) | ((uint32_t)get16(&p[2]) << 16U);
}

static int get(const struct reader *r, uint32_t at, uint8_t *to, size_t len)
{
	return (r->from->read(r->from->user, at, to, len) == 0) ? 0 : -EIO;
}

/* A second record of a type is damage: the bootloader could look at the other one. */
static int look_product(struct reader *r, const struct record *rec)
{
	static const uint8_t mark[4] = {'L', 'M', 'N', 'L'};
	uint8_t v[PRODUCT_LEN];
	int rc;

	if ((rec->type != T_PRODUCT) || r->product) {
		return -ENOEXEC;
	}
	if (rec->len != PRODUCT_LEN) {
		return -ENODEV;
	}
	rc = get(r, rec->at, v, sizeof(v));
	if (rc != 0) {
		return rc;
	}
	if (memcmp(v, mark, sizeof(mark)) != 0) {
		return -ENODEV;
	}
	r->product = true;
	r->to->hardware = get16(&v[4]);
	r->to->data_format = get16(&v[6]);
	return 0;
}

static int look_other(struct reader *r, const struct record *rec)
{
	if (rec->type == T_HASH) {
		if (r->hash || (rec->len != IMAGE_HASH_LEN)) {
			return -ENOEXEC;
		}
		r->hash = true;
		return get(r, rec->at, r->to->hash, IMAGE_HASH_LEN);
	}
	if (rec->type == T_KEY_HASH) {
		if (r->to->has_key || (rec->len != IMAGE_HASH_LEN)) {
			return -ENOEXEC;
		}
		r->to->has_key = true;
		return get(r, rec->at, r->to->key_hash, IMAGE_HASH_LEN);
	}
	if (rec->type == T_SIGNATURE) {
		if ((r->to->signature_len != 0U) || (rec->len == 0U) ||
		    (rec->len > IMAGE_SIGNATURE_MAX)) {
			return -ENOEXEC;
		}
		r->to->signature_len = rec->len;
		return get(r, rec->at, r->to->signature, rec->len);
	}
	return 0;
}

/* The records from *at. They must fill the area, and the area must be in the file. *at: after it.
 */
static int read_area(struct reader *r, uint16_t magic, uint32_t *at)
{
	uint8_t head[4];
	uint32_t left = r->to->file_size - *at;
	int rc;

	if (left < AREA_LEN) {
		return -ENOEXEC;
	}
	rc = get(r, *at, head, sizeof(head));
	if (rc != 0) {
		return rc;
	}
	if ((get16(head) != magic) || (get16(&head[2]) < AREA_LEN) || (get16(&head[2]) > left)) {
		return -ENOEXEC;
	}
	left = (uint32_t)get16(&head[2]) - AREA_LEN;
	*at += AREA_LEN;
	while (left > 0U) {
		struct record rec;

		if (left < RECORD_LEN) {
			return -ENOEXEC;
		}
		rc = get(r, *at, head, sizeof(head));
		if (rc != 0) {
			return rc;
		}
		rec = (struct record){get16(head), get16(&head[2]), *at + RECORD_LEN};
		left -= RECORD_LEN;
		if (rec.len > left) {
			return -ENOEXEC;
		}
		rc = (magic == AREA_SAFE) ? look_product(r, &rec) : look_other(r, &rec);
		if (rc != 0) {
			return rc;
		}
		left -= rec.len;
		*at = rec.at + rec.len;
	}
	return 0;
}

/* *safe: the length of the area with the protected records. */
static int read_header(const struct reader *r, uint32_t *safe)
{
	struct image_info *to = r->to;
	uint8_t h[HEADER_LEN];
	uint32_t header_len;
	uint32_t image_len;
	int rc;

	if (to->file_size < HEADER_LEN) {
		return -ENOEXEC;
	}
	rc = get(r, 0U, h, sizeof(h));
	if (rc != 0) {
		return rc;
	}
	header_len = get16(&h[8]);
	*safe = get16(&h[10]);
	image_len = get32(&h[12]);
	/* A flag is an image in another form (encrypted, compressed, for RAM), or one that does not
	 * start. */
	if ((get32(h) != MAGIC) || (header_len < HEADER_LEN) || (get32(&h[16]) != 0U)) {
		return -ENOEXEC;
	}
	if ((header_len > to->file_size) || (image_len == 0U) ||
	    (image_len > (to->file_size - header_len))) {
		return -ENOEXEC;
	}
	to->hashed_size = header_len + image_len;
	to->major = h[20];
	to->minor = h[21];
	to->revision = get16(&h[22]);
	to->build = get32(&h[24]);
	return 0;
}

/* *at: the end of the last area. */
static int read_all(struct reader *r, uint32_t *at)
{
	uint32_t safe = 0U;
	int rc = read_header(r, &safe);

	if (rc != 0) {
		return rc;
	}
	*at = r->to->hashed_size;
	if (safe != 0U) {
		rc = read_area(r, AREA_SAFE, at);
		if (rc != 0) {
			return rc;
		}
		/* the header and the area must agree: the bootloader takes the length of the header
		 */
		if ((*at - r->to->hashed_size) != safe) {
			return -ENOEXEC;
		}
		r->to->hashed_size = *at;
	}
	rc = read_area(r, AREA_OTHER, at);
	return ((rc == 0) && !r->hash) ? -ENOEXEC : rc;
}

int image_hash(const struct image_read *from, uint32_t max, uint8_t hash[IMAGE_HASH_LEN])
{
	struct image_info info = {.file_size = max};
	struct reader r = {.from = from, .to = &info};
	uint32_t end;
	int rc = read_all(&r, &end);

	for (uint32_t i = 0U; (rc == 0) && (i < IMAGE_HASH_LEN); i++) {
		hash[i] = info.hash[i];
	}
	return rc;
}

int image_check(const struct image_read *from, uint32_t file_size, const struct image_want *want,
		struct image_info *to)
{
	struct reader r = {.from = from, .to = to};
	uint32_t end = 0U;
	int rc;

	*to = (struct image_info){.file_size = file_size};
	if (file_size > want->max) {
		return -EFBIG;
	}
	rc = read_all(&r, &end);
	if (rc != 0) {
		return rc;
	}
	if (end != file_size) {
		return -ENOEXEC;
	}
	if (!r.product) {
		return -ENODEV;
	}
	if (to->hardware != want->hardware) {
		return -ENXIO;
	}
	if (to->data_format < want->data_format) {
		return -EPROTO;
	}
	return (memcmp(to->hash, want->hash, sizeof(to->hash)) == 0) ? -EALREADY : 0;
}
