/* SPDX-License-Identifier: Apache-2.0 */
/* See image_sign.h. */
#include "update/image_sign.h"

#include <errno.h>
#include <string.h>

#include <mbedtls/psa_util.h>
#include <zephyr/sys/util.h>

#define PIECE 512U /* on the stack of the server thread */
#define P256_BITS 256U
#define SIGNATURE_RAW 64U
#define GO_ON 1

/* A file that names another key: the bootloader would refuse it after the restart. */
static int check_key(const struct image_info *i)
{
	return (i->has_key && (memcmp(i->key_hash, image_key_hash, sizeof(i->key_hash)) == 0))
		   ? 0
		   : -EACCES;
}

/* 0 or -EACCES: a fault of the library is not a good signature. */
static int check_ecdsa(const struct image_info *i)
{
	psa_key_attributes_t a = PSA_KEY_ATTRIBUTES_INIT;
	psa_key_id_t key = PSA_KEY_ID_NULL;
	uint8_t raw[SIGNATURE_RAW];
	size_t len = 0U;
	psa_status_t s;

	if ((mbedtls_ecdsa_der_to_raw(P256_BITS, i->signature, i->signature_len, raw, sizeof(raw),
				      &len) != 0) ||
	    (len != sizeof(raw))) {
		return -EACCES;
	}
	psa_set_key_type(&a, PSA_KEY_TYPE_ECC_PUBLIC_KEY(PSA_ECC_FAMILY_SECP_R1));
	psa_set_key_bits(&a, P256_BITS);
	psa_set_key_usage_flags(&a, PSA_KEY_USAGE_VERIFY_HASH);
	psa_set_key_algorithm(&a, PSA_ALG_ECDSA(PSA_ALG_SHA_256));
	s = psa_import_key(&a, image_key, sizeof(image_key), &key);
	if (s == PSA_SUCCESS) {
		s = psa_verify_hash(key, PSA_ALG_ECDSA(PSA_ALG_SHA_256), i->hash, sizeof(i->hash),
				    raw, sizeof(raw));
		(void)psa_destroy_key(key);
	}
	return (s == PSA_SUCCESS) ? 0 : -EACCES;
}

/* All of them must be good (ADR-0052). */
static int (*const checks[])(const struct image_info *i) = {check_key, check_ecdsa};

static int finish(struct image_sign *s)
{
	uint8_t hash[IMAGE_HASH_LEN];
	size_t len = 0U;

	if ((psa_hash_finish(&s->hash, hash, sizeof(hash), &len) != PSA_SUCCESS) ||
	    (len != sizeof(hash))) {
		return -EIO;
	}
	if (memcmp(hash, s->info->hash, sizeof(hash)) != 0) {
		return -EBADMSG;
	}
	for (size_t i = 0U; i < ARRAY_SIZE(checks); i++) {
		int rc = checks[i](s->info);

		if (rc != 0) {
			return rc;
		}
	}
	return 0;
}

int image_sign_begin(struct image_sign *s, const struct image_read *from,
		     const struct image_info *i)
{
	*s = (struct image_sign){.from = from, .info = i, .hash = psa_hash_operation_init()};
	s->result = (psa_hash_setup(&s->hash, PSA_ALG_SHA_256) == PSA_SUCCESS) ? GO_ON : -EIO;
	return (s->result == GO_ON) ? 0 : s->result;
}

int image_sign_step(struct image_sign *s)
{
	uint8_t piece[PIECE];
	uint32_t end;

	if (s->result != GO_ON) {
		return s->result;
	}
	end = s->at + MIN(IMAGE_SIGN_PASS, s->info->hashed_size - s->at);
	while (s->at < end) {
		size_t len = MIN(sizeof(piece), end - s->at);

		if ((s->from->read(s->from->user, s->at, piece, len) != 0) ||
		    (psa_hash_update(&s->hash, piece, len) != PSA_SUCCESS)) {
			image_sign_stop(s);
			return s->result;
		}
		s->at += len;
	}
	if (s->at == s->info->hashed_size) {
		s->result = finish(s);
		(void)psa_hash_abort(&s->hash);
	}
	return s->result;
}

void image_sign_stop(struct image_sign *s)
{
	(void)psa_hash_abort(&s->hash);
	if (s->result == GO_ON) {
		s->result = -EIO;
	}
}
