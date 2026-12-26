/* SPDX-License-Identifier: Apache-2.0 */
/* TC-390 (SYS-034, SW-031; plan 39 N6): the hash of the web password against the known answers of
 * RFC 7914 section 11, and its record. */
#include <errno.h>
#include <string.h>

#include <psa/crypto.h>
#include <zephyr/ztest.h>

#include "web/web_hash.h"

#define GOOD "correct horse"

static bool no_random;
static uint8_t next;

psa_status_t __wrap_mbedtls_psa_external_get_random(void *context, uint8_t *p, size_t len,
						    size_t *got)
{
	ARG_UNUSED(context);
	if (no_random) {
		return PSA_ERROR_HARDWARE_FAILURE;
	}
	for (size_t i = 0U; i < len; i++) {
		p[i] = next;
		next = (uint8_t)(next + 1U);
	}
	*got = len;
	return PSA_SUCCESS;
}

static void *setup(void)
{
	zassert_equal(psa_crypto_init(), PSA_SUCCESS);
	return NULL;
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	no_random = false;
	next = 1U;
}

/* The value is from the module hmac of Python. */
ZTEST(web_hash, test_a_mark)
{
	static const uint8_t want[] = {0xea, 0x5a, 0x99, 0x5a, 0xe7, 0xc5, 0xcc, 0x33,
				       0x50, 0x94, 0xaa, 0xf7, 0x3a, 0x9d, 0xdb, 0xb1};
	uint8_t key[WEB_MARK_KEY];
	uint8_t id[WEB_MARK_ID];
	uint8_t got[WEB_MARK_MAC];

	for (size_t i = 0U; i < sizeof(key); i++) {
		key[i] = (uint8_t)i;
	}
	for (size_t i = 0U; i < sizeof(id); i++) {
		id[i] = (uint8_t)(100U + i);
	}
	zassert_ok(web_hash_mark(key, id, got));
	zassert_mem_equal(got, want, sizeof(got));
	zassert_ok(web_hash_random(id, sizeof(id)));
	zassert_equal(id[7], 8U, "the generator of the test");
	no_random = true;
	zassert_equal(web_hash_random(id, sizeof(id)), -EIO);
}

ZTEST(web_hash, test_known_answers)
{
	/* the first 32 bytes of the 64 of the RFC */
	static const uint8_t one[] = {0x55, 0xac, 0x04, 0x6e, 0x56, 0xe3, 0x08, 0x9f,
				      0xec, 0x16, 0x91, 0xc2, 0x25, 0x44, 0xb6, 0x05,
				      0xf9, 0x41, 0x85, 0x21, 0x6d, 0xde, 0x04, 0x65,
				      0xe6, 0x8b, 0x9d, 0x57, 0xc2, 0x0d, 0xac, 0xbc};
	static const uint8_t two[] = {0x4d, 0xdc, 0xd8, 0xf6, 0x0b, 0x98, 0xbe, 0x21,
				      0x83, 0x0c, 0xee, 0x5e, 0xf2, 0x27, 0x01, 0xf9,
				      0x64, 0x1a, 0x44, 0x18, 0xd0, 0x4c, 0x04, 0x14,
				      0xae, 0xff, 0x08, 0x87, 0x6b, 0x34, 0xab, 0x56};
	uint8_t got[WEB_HASH_LEN];

	zassert_ok(
	    web_hash_derive("passwd", &(struct web_salt){(const uint8_t *)"salt", 4U, 1U}, got));
	zassert_mem_equal(got, one, sizeof(got));
	zassert_ok(web_hash_derive("Password",
				   &(struct web_salt){(const uint8_t *)"NaCl", 4U, 80000U}, got));
	zassert_mem_equal(got, two, sizeof(got));
}

ZTEST(web_hash, test_make_and_compare)
{
	struct web_password p;
	struct web_password other;

	zassert_ok(web_hash_make(GOOD, &p));
	zassert_equal(p.rounds, 10000U);
	zassert_equal(p.salt[0], 1U, "the salt is random");
	zassert_equal(p.salt[15], 16U);
	zassert_true(web_hash_same(GOOD, &p));
	zassert_false(web_hash_same("correct horsf", &p));
	zassert_false(web_hash_same("correct hors", &p));
	zassert_false(web_hash_same("", &p));
	/* the same password, another salt */
	zassert_ok(web_hash_make(GOOD, &other));
	zassert_true(memcmp(p.hash, other.hash, sizeof(p.hash)) != 0);
	/* one byte or bit of each part */
	for (size_t i = 0U; i < WEB_HASH_LEN; i++) {
		other = p;
		other.hash[i] ^= 0x01U;
		zassert_false(web_hash_same(GOOD, &other));
	}
	other = p;
	other.salt[15] ^= 0x80U;
	zassert_false(web_hash_same(GOOD, &other));
	other = p;
	other.rounds++;
	zassert_false(web_hash_same(GOOD, &other));
}

ZTEST(web_hash, test_errors)
{
	struct web_password p = {0};

	no_random = true;
	zassert_equal(web_hash_make(GOOD, &p), -EIO);
	/* no rounds: PSA refuses it; a hash of zeros must not count as correct */
	zassert_equal(web_hash_derive(GOOD, &(struct web_salt){p.salt, 16U, 0U}, p.hash), -EIO);
	(void)memset(&p, 0, sizeof(p));
	zassert_false(web_hash_same(GOOD, &p));
}

ZTEST(web_hash, test_the_length_of_a_password)
{
	char text[70];

	zassert_false(web_password_ok(""));
	zassert_false(web_password_ok("123456789"));
	zassert_true(web_password_ok("1234567890"));
	/* nine and ten characters of two bytes */
	zassert_false(web_password_ok("\xC3\xA9\xC3\xA9\xC3\xA9\xC3\xA9\xC3\xA9\xC3\xA9\xC3\xA9"
				      "\xC3\xA9\xC3\xA9"));
	zassert_true(web_password_ok("\xC3\xA9\xC3\xA9\xC3\xA9\xC3\xA9\xC3\xA9\xC3\xA9\xC3\xA9"
				     "\xC3\xA9\xC3\xA9\xC3\xA9"));
	(void)memset(text, 'x', sizeof(text));
	text[64] = '\0';
	zassert_true(web_password_ok(text));
	text[64] = 'x';
	text[65] = '\0';
	zassert_false(web_password_ok(text));
}

ZTEST(web_hash, test_the_record)
{
	uint8_t raw[WEB_HASH_RECORD + 1U] = {0};
	struct web_password p;
	struct web_password back;
	static const uint8_t bad[][5] = {{0, 0x10, 0x27, 0, 0},
					 {2, 0x10, 0x27, 0, 0},
					 {1, 0, 0, 0, 0},
					 {1, 0x41, 0x42, 0x0F, 0}};

	zassert_ok(web_hash_make(GOOD, &p));
	web_hash_encode(&p, raw);
	zassert_mem_equal(raw, ((uint8_t[]){1, 0x10, 0x27, 0, 0, 1, 2, 3}), 8U);
	zassert_ok(web_hash_decode(raw, WEB_HASH_RECORD, &back));
	zassert_mem_equal(&back, &p, sizeof(p));
	zassert_equal(web_hash_decode(raw, WEB_HASH_RECORD - 1U, &back), -EINVAL);
	zassert_equal(web_hash_decode(raw, WEB_HASH_RECORD + 1U, &back), -EINVAL);
	zassert_equal(web_hash_decode(raw, 0U, &back), -EINVAL);
	for (size_t i = 0U; i < ARRAY_SIZE(bad); i++) {
		(void)memcpy(raw, bad[i], sizeof(bad[i]));
		zassert_equal(web_hash_decode(raw, WEB_HASH_RECORD, &back), -EINVAL, "%zu", i);
		zassert_equal(back.rounds, 0U);
	}
	/* the largest number of rounds */
	(void)memcpy(raw, ((uint8_t[]){1, 0x40, 0x42, 0x0F, 0}), 5U);
	zassert_ok(web_hash_decode(raw, WEB_HASH_RECORD, &back));
}

ZTEST_SUITE(web_hash, NULL, setup, before, NULL, NULL);
