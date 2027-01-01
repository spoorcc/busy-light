/* SPDX-License-Identifier: Apache-2.0 */
/* Plan 40 U2 (TC-402 for SW-040, TC-029 for SYS-029): files of imgtool, whole and changed. */
#include <errno.h>
#include <string.h>

#include <zephyr/sys/util.h>
#include <zephyr/ztest.h>

#include "files.h"
#include "update/image_sign.h"

#define AT_SAFE (32U + 40000U)
#define AT_OTHER (AT_SAFE + 16U)

static uint8_t file[sizeof(file_good) + 64U];
static uint32_t size;
static uint32_t bad_from; /* a read from here fails */
static uint32_t bytes;	  /* that were read */
static const struct image_want want = {.max = 1376256U, .hardware = 2U, .data_format = 1U};
static struct image_info info;
static struct image_sign sign;

static int read_file(void *user, uint32_t at, uint8_t *to, size_t len)
{
	ARG_UNUSED(user);
	zassert_true((at <= size) && (len <= (size - at)));
	if ((at + len) > bad_from) {
		return -EBUSY;
	}
	bytes += len;
	(void)memcpy(to, &file[at], len);
	return 0;
}
static const struct image_read reader = {.read = read_file};

static void use(const uint8_t *from, size_t len)
{
	zassert_true(len <= sizeof(file));
	(void)memcpy(file, from, len);
	size = (uint32_t)len;
	bad_from = UINT32_MAX;
}

static int run(void)
{
	int rc = image_sign_begin(&sign, &reader, &info);

	for (int i = 0; (rc == 0) && (i < 100); i++) {
		rc = image_sign_step(&sign);
		if (rc != 1) {
			zassert_equal(image_sign_step(&sign), rc, "the result stays");
			return rc;
		}
		rc = 0;
	}
	return rc;
}

static int check(void)
{
	zassert_ok(image_check(&reader, size, &want, &info));
	return run();
}

static void before(void *f)
{
	ARG_UNUSED(f);
	zassert_equal(psa_crypto_init(), PSA_SUCCESS);
	use(file_good, sizeof(file_good));
}

ZTEST(image_sign, test_a_good_file)
{
	zassert_ok(check());
	/* three passes, each with at most 16 KB */
	zassert_ok(image_sign_begin(&sign, &reader, &info));
	for (int i = 0; i < 2; i++) {
		bytes = 0U;
		zassert_equal(image_sign_step(&sign), 1);
		zassert_equal(bytes, IMAGE_SIGN_PASS);
	}
	zassert_ok(image_sign_step(&sign));
}

ZTEST(image_sign, test_keys)
{
	use(file_other_key, sizeof(file_other_key));
	zassert_equal(check(), -EACCES);
	use(file_no_signature, sizeof(file_no_signature));
	zassert_equal(check(), -EACCES);
}

/* A changed byte: in the version, the code, the last byte of it, the product record and the hash.
 */
ZTEST(image_sign, test_changed_bytes)
{
	static const uint32_t at[] = {27U, 32U, 20000U, AT_SAFE - 1U, AT_OTHER + 8U};

	for (size_t i = 0U; i < ARRAY_SIZE(at); i++) {
		use(file_good, sizeof(file_good));
		file[at[i]] ^= 1U;
		zassert_equal(check(), -EBADMSG, "byte %u", at[i]);
	}
	use(file_good, sizeof(file_good));
	file[AT_OTHER - 2U] = 2U; /* the data format */
	zassert_equal(check(), -EBADMSG);
}

/* The code is changed and the hash is made again: only the signature finds it. */
ZTEST(image_sign, test_a_new_hash)
{
	size_t len;

	file[1000] ^= 1U;
	zassert_equal(
	    psa_hash_compute(PSA_ALG_SHA_256, file, AT_OTHER, &file[AT_OTHER + 8U], 32U, &len),
	    PSA_SUCCESS);
	zassert_equal(check(), -EACCES);
}

ZTEST(image_sign, test_each_byte_of_the_signature)
{
	struct image_info good;

	zassert_ok(check());
	good = info;
	for (size_t i = 0U; i < good.signature_len; i++) {
		info = good;
		info.signature[i] ^= 1U;
		zassert_equal(run(), -EACCES, "byte %zu", i);
	}
	info = good;
	info.signature_len--;
	zassert_equal(run(), -EACCES);
	(void)memset(info.signature, 0, sizeof(info.signature));
	info.signature_len = 8U;
	(void)memcpy(info.signature, "\x30\x06\x02\x01\x00\x02\x01\x00", 8U); /* r and s are 0 */
	zassert_equal(run(), -EACCES);
}

/* The bootloader looks for the key with this hash, so a wrong one is found before the restart. */
ZTEST(image_sign, test_the_name_of_the_key)
{
	const uint32_t at_key = AT_OTHER + 4U + 36U;

	zassert_equal(file[at_key], 1U, "the record is here");
	for (uint32_t i = 0U; i < IMAGE_HASH_LEN; i++) {
		use(file_good, sizeof(file_good));
		file[at_key + 4U + i] ^= 1U;
		zassert_equal(check(), -EACCES, "byte %u", i);
	}
	use(file_good, sizeof(file_good));
	file[at_key] = 0x7FU; /* a record that nobody knows */
	zassert_equal(check(), -EACCES);
}

ZTEST(image_sign, test_a_flash_fault_and_a_stop)
{
	zassert_ok(image_check(&reader, size, &want, &info));
	bad_from = 20000U;
	zassert_ok(image_sign_begin(&sign, &reader, &info));
	zassert_equal(image_sign_step(&sign), 1);
	zassert_equal(image_sign_step(&sign), -EIO);
	bad_from = UINT32_MAX;
	zassert_equal(image_sign_step(&sign), -EIO, "it does not go on");
	zassert_ok(image_sign_begin(&sign, &reader, &info));
	zassert_equal(image_sign_step(&sign), 1);
	image_sign_stop(&sign);
	zassert_equal(image_sign_step(&sign), -EIO, "a stop is not a good end");
	zassert_ok(run());
	image_sign_stop(&sign);
	zassert_ok(image_sign_step(&sign));
}

ZTEST_SUITE(image_sign, NULL, NULL, before, NULL, NULL);
