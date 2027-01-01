/* SPDX-License-Identifier: Apache-2.0 */
/* Plan 40 U1 (TC-402 for SW-040): files of imgtool, files with one fault, and random damage. */
#include <errno.h>
#include <stdlib.h>
#include <string.h>

#include <zephyr/sys/byteorder.h>
#include <zephyr/sys/util.h>
#include <zephyr/ztest.h>

#include "files.h"
#include "update/image_check.h"

#define HEADER 32U
#define CODE 100U
#define SAFE 0x6908U
#define OTHER 0x6907U
#define FUZZ_SEED 0x40C4EC4U
#define FUZZ_RUNS 200000U

/* Where the parts of the small file are. */
#define AT_SAFE (HEADER + CODE)
#define AT_PRODUCT (AT_SAFE + 4U)
#define AT_OTHER (AT_PRODUCT + 12U)
#define AT_HASH (AT_OTHER + 4U)
#define AT_KEY_HASH (AT_HASH + 36U)
#define AT_SIGN (AT_KEY_HASH + 36U)
#define SIGN_LEN 71U
#define FILE_LEN (AT_SIGN + 4U + SIGN_LEN)

static uint8_t file[1024];
static const uint8_t *data = file;
static uint32_t size;
static int fail_after; /* reads; negative: none fails */
static const struct image_want want = {.max = 1376256U, .hardware = 2U, .data_format = 1U};
static struct image_info info;

static int read_file(void *user, uint32_t at, uint8_t *to, size_t len)
{
	ARG_UNUSED(user);
	zassert_true((at <= size) && (len <= (size - at)), "outside: %u + %zu of %u", at, len,
		     size);
	if (fail_after == 0) {
		return -EBUSY;
	}
	fail_after -= (fail_after > 0) ? 1 : 0;
	(void)memcpy(to, &data[at], len);
	return 0;
}
static const struct image_read reader = {.read = read_file};

static uint32_t put(uint32_t at, uint16_t a, uint16_t b)
{
	sys_put_le16(a, &file[at]);
	sys_put_le16(b, &file[at + 2U]);
	return at + 4U;
}

static void set(uint32_t at, uint16_t value) { sys_put_le16(value, &file[at]); }

/* A good file. */
static void make(void)
{
	(void)memset(file, 0xA5, sizeof(file));
	(void)memset(file, 0, HEADER);
	sys_put_le32(0x96F3B83DU, file);
	set(8U, HEADER);
	set(10U, 16U);
	sys_put_le32(CODE, &file[12]);
	file[20] = 1U;
	file[21] = 2U;
	set(22U, 3U);
	sys_put_le32(4U, &file[24]);
	(void)put(AT_SAFE, SAFE, 16U);
	(void)memcpy(&file[put(AT_PRODUCT, 0xA0U, 8U)], "LMNL\2\0\1\0", 8U);
	(void)put(AT_OTHER, OTHER, FILE_LEN - AT_OTHER);
	(void)put(AT_HASH, 0x10U, 32U);
	(void)put(AT_KEY_HASH, 0x01U, 32U);
	(void)put(AT_SIGN, 0x22U, SIGN_LEN);
	data = file;
	size = FILE_LEN;
	fail_after = -1;
}

static int check(void) { return image_check(&reader, size, &want, &info); }

static void before(void *f)
{
	ARG_UNUSED(f);
	make();
}

ZTEST(image_check, test_a_good_file)
{
	zassert_ok(check());
	zassert_equal(info.file_size, FILE_LEN);
	zassert_equal(info.hashed_size, AT_OTHER);
	zassert_equal(info.major, 1U);
	zassert_equal(info.minor, 2U);
	zassert_equal(info.revision, 3U);
	zassert_equal(info.build, 4U);
	zassert_equal(info.hardware, 2U);
	zassert_equal(info.data_format, 1U);
	zassert_mem_equal(info.hash, &file[AT_HASH + 4U], 32U);
	zassert_equal(info.signature_len, SIGN_LEN);
	zassert_mem_equal(info.signature, &file[AT_SIGN + 4U], SIGN_LEN);
	zassert_true(info.has_key);
	zassert_mem_equal(info.key_hash, &file[AT_KEY_HASH + 4U], 32U);
}

static int check_real(const uint8_t *from, size_t len)
{
	data = from;
	size = (uint32_t)len;
	return check();
}

ZTEST(image_check, test_files_of_imgtool)
{
	zassert_ok(check_real(file_good, sizeof(file_good)));
	zassert_equal(info.hashed_size, 32U + 40000U + 16U);
	zassert_equal(info.major, 1U);
	zassert_equal(info.minor, 2U);
	zassert_equal(info.revision, 3U);
	zassert_equal(info.build, 4U);
	zassert_true(info.signature_len >= 68U);
	/* image_sign refuses these two */
	zassert_ok(check_real(file_other_key, sizeof(file_other_key)));
	zassert_ok(check_real(file_no_signature, sizeof(file_no_signature)));
	zassert_equal(info.signature_len, 0U);
	/* a sample program with the public key */
	zassert_equal(check_real(file_no_record, sizeof(file_no_record)), -ENODEV);
	/* a record under the signature that this version does not know */
	zassert_equal(check_real(file_extra, sizeof(file_extra)), -ENOEXEC);
	zassert_equal(check_real(file_p384, sizeof(file_p384)), -ENOEXEC);
}

ZTEST(image_check, test_product_hardware_and_format)
{
	file[AT_PRODUCT + 4U] = 'X';
	zassert_equal(check(), -ENODEV);
	make();
	set(AT_PRODUCT + 8U, 1U);
	zassert_equal(check(), -ENXIO);
	set(AT_PRODUCT + 8U, 0x0102U);
	zassert_equal(check(), -ENXIO, "both bytes count");
	make();
	set(AT_PRODUCT + 10U, 0U);
	zassert_equal(check(), -EPROTO);
	set(AT_PRODUCT + 10U, 2U);
	zassert_ok(check(), "a newer format");
	set(AT_PRODUCT + 10U, 0x0100U);
	zassert_ok(check());
}

/* The record is of another length: 7 bytes, and then one byte is too much. */
ZTEST(image_check, test_a_product_record_of_another_length)
{
	set(AT_PRODUCT + 2U, 7U);
	zassert_equal(check(), -ENODEV);
}

ZTEST(image_check, test_the_firmware_that_runs)
{
	struct image_want same = want;

	(void)memcpy(same.hash, &file[AT_HASH + 4U], 32U);
	zassert_equal(image_check(&reader, size, &same, &info), -EALREADY);
	same.hash[31] ^= 1U;
	zassert_ok(image_check(&reader, size, &same, &info));
}

ZTEST(image_check, test_the_size)
{
	struct image_want small = want;

	small.max = FILE_LEN;
	zassert_ok(image_check(&reader, size, &small, &info));
	small.max = FILE_LEN - 1U;
	fail_after = 0; /* before a read */
	zassert_equal(image_check(&reader, size, &small, &info), -EFBIG);
	fail_after = -1;
	/* each cut file, and one byte more */
	for (size = 0U; size < FILE_LEN; size++) {
		zassert_equal(check(), -ENOEXEC, "%u", size);
	}
	size = FILE_LEN + 1U;
	zassert_equal(check(), -ENOEXEC);
}

/* One changed value of two bytes. */
struct change {
	uint32_t at;
	uint16_t value;
};

ZTEST(image_check, test_a_damaged_file)
{
	static const struct change changes[] = {
	    {0U, 0U}, /* magic */
	    {2U, 0U},
	    {8U, HEADER - 1U}, /* length of the header */
	    {8U, 0U},
	    {8U, 0xFFFFU},
	    {8U, HEADER + 1U},
	    {10U, 0U}, /* length of the protected area */
	    {10U, 12U},
	    {10U, 20U},
	    {10U, 0xFFFFU},
	    {12U, 0U}, /* length of the image */
	    {12U, CODE - 1U},
	    {12U, CODE + 1U},
	    {14U, 1U},
	    {14U, 0xFFFFU},
	    {16U, 4U},	   /* flags: encrypted */
	    {16U, 0x10U},  /* does not start */
	    {16U, 0x20U},  /* for RAM */
	    {16U, 0x200U}, /* compressed */
	    {18U, 1U},
	    {AT_SAFE, OTHER},
	    {AT_SAFE + 2U, 0U},
	    {AT_SAFE + 2U, 3U},
	    {AT_SAFE + 2U, 4U},
	    {AT_SAFE + 2U, 6U},
	    {AT_SAFE + 2U, 15U},
	    {AT_SAFE + 2U, 0xFFFFU},
	    {AT_PRODUCT, 0xA1U},
	    {AT_PRODUCT, 0x01A0U},
	    {AT_PRODUCT + 2U, 9U},
	    {AT_PRODUCT + 2U, 0xFFFFU},
	    {AT_OTHER, SAFE},
	    {AT_OTHER + 2U, 3U},
	    {AT_OTHER + 2U, 4U},
	    {AT_OTHER + 2U, FILE_LEN - AT_OTHER - 1U},
	    {AT_OTHER + 2U, FILE_LEN - AT_OTHER + 1U},
	    {AT_HASH, 0x11U}, /* no hash */
	    {AT_HASH + 2U, 31U},
	    {AT_HASH + 2U, 33U},
	    {AT_KEY_HASH, 0x10U}, /* two hashes */
	    {AT_KEY_HASH + 2U, 0xFFFFU},
	    {AT_KEY_HASH, 0x22U}, /* two signatures */
	    {AT_KEY_HASH + 2U, 31U},
	    {AT_SIGN + 2U, 0U},
	    {AT_SIGN + 2U, SIGN_LEN - 1U},
	    {AT_SIGN + 2U, SIGN_LEN + 1U},
	    {AT_SIGN + 2U, 73U},
	};

	for (size_t i = 0U; i < ARRAY_SIZE(changes); i++) {
		make();
		set(changes[i].at, changes[i].value);
		zassert_equal(check(), -ENOEXEC, "change %zu", i);
	}
}

/* Two product records: the first one could be the one that the check sees. */
ZTEST(image_check, test_two_product_records)
{
	(void)memmove(&file[AT_OTHER + 12U], &file[AT_OTHER], FILE_LEN - AT_OTHER);
	(void)memcpy(&file[AT_OTHER], &file[AT_PRODUCT], 12U);
	set(AT_SAFE + 2U, 28U);
	set(10U, 28U);
	size += 12U;
	zassert_equal(check(), -ENOEXEC);
}

/* A second signature later (ADR-0052). A product record there has no signature, so it does not
 * count. */
ZTEST(image_check, test_records_outside_the_signature)
{
	uint32_t at = put(FILE_LEN, 0xA1U, 200U);

	set(AT_OTHER + 2U, (uint16_t)(at + 200U - AT_OTHER));
	size = at + 200U;
	zassert_ok(check());
	zassert_equal(info.signature_len, SIGN_LEN);
	make();
	(void)memmove(&file[AT_SAFE], &file[AT_OTHER], FILE_LEN - AT_OTHER);
	size = FILE_LEN - 16U;
	at = put(size, 0xA0U, 8U);
	(void)memcpy(&file[at], "LMNL\2\0\1\0", 8U);
	set(10U, 0U);
	set(AT_SAFE + 2U, (uint16_t)(at + 8U - AT_SAFE));
	size = at + 8U;
	zassert_equal(check(), -ENODEV);
}

ZTEST(image_check, test_a_longer_header)
{
	set(8U, HEADER + 20U);
	sys_put_le32(CODE - 20U, &file[12]);
	zassert_ok(check());
	zassert_equal(info.hashed_size, AT_OTHER);
}

ZTEST(image_check, test_a_flash_fault)
{
	int reads;

	for (reads = 0; reads < 100; reads++) {
		int rc;

		fail_after = reads;
		rc = check();
		if (rc == 0) {
			break;
		}
		zassert_equal(rc, -EIO, "read %d", reads);
	}
	/* header, 2 areas, 4 records and their values */
	zassert_equal(reads, 11);
}

/* read_file fails the test when a read goes outside the file. */
/* The firmware that runs is in a slot that is larger than its file. */
ZTEST(image_check, test_the_hash_in_a_slot)
{
	uint8_t hash[IMAGE_HASH_LEN] = {0};

	size = sizeof(file);
	(void)memset(&file[FILE_LEN], 0xFF, sizeof(file) - FILE_LEN);
	zassert_ok(image_hash(&reader, size, hash));
	zassert_mem_equal(hash, &file[AT_HASH + 4U], sizeof(hash));
	(void)memset(hash, 0, sizeof(hash));
	set(AT_HASH, 0x0077U); /* a record that we skip */
	zassert_equal(image_hash(&reader, size, hash), -ENOEXEC);
	(void)memset(file, 0xFF, sizeof(file));
	zassert_equal(image_hash(&reader, size, hash), -ENOEXEC, "an empty slot");
	zassert_equal(hash[0], 0U, "not changed");
}

ZTEST(image_check, test_fuzz)
{
	const char *count = getenv("IMAGE_FUZZ_RUNS");
	uint32_t runs = (count != NULL) ? (uint32_t)strtoul(count, NULL, 0) : FUZZ_RUNS;
	uint32_t good = 0U;

	srand(FUZZ_SEED);
	for (uint32_t i = 0U; i < runs; i++) {
		int rc;

		make();
		for (int n = 1 + (rand() % 4); n > 0; n--) {
			/* half of the changes are in the header and the starts of the records */
			static const uint16_t at[] = {8U,	   10U,
						      12U,	   14U,
						      AT_SAFE,	   AT_SAFE + 2U,
						      AT_PRODUCT,  AT_PRODUCT + 2U,
						      AT_OTHER,	   AT_OTHER + 2U,
						      AT_HASH,	   AT_HASH + 2U,
						      AT_KEY_HASH, AT_KEY_HASH + 2U,
						      AT_SIGN,	   AT_SIGN + 2U};

			if ((rand() % 2) == 0) {
				file[rand() % FILE_LEN] = (uint8_t)rand();
			} else {
				set(at[(size_t)rand() % ARRAY_SIZE(at)], (uint16_t)(rand() % 200));
			}
		}
		size = ((rand() % 4) == 0) ? ((uint32_t)rand() % (sizeof(file) + 1U)) : FILE_LEN;
		rc = check();
		zassert_true(rc <= 0);
		if (rc == 0) {
			good++;
			zassert_true(info.hashed_size < size);
			zassert_true(info.signature_len <= IMAGE_SIGNATURE_MAX);
			zassert_equal(info.hardware, 2U);
		}
	}
	zassert_true((good > 0U) && (good < runs));
}

ZTEST_SUITE(image_check, NULL, NULL, before, NULL, NULL);
