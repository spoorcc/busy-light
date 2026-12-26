/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-382, TC-393 (SW-027, SW-033, SYS-013, SYS-034; ADR-0008, ADR-0049; plan 36 N3, plan 39 N10):
 * the key, the certificate, the token and the unit passphrase of the device on a flash in RAM, with
 * power cuts, errors and random numbers of the test.
 */
#include <errno.h>
#include <string.h>

#include <mbedtls/x509_crt.h>
#include <psa/crypto.h>
#include <zephyr/net/tls_credentials.h>
#include <zephyr/ztest.h>

#include "cfg/cfg_records.h"
#include "cfg/cfg_service.h"
#include "fake_flash.h"
#include "net/identity.h"

static K_THREAD_STACK_DEFINE(stack, 16384);
static struct fake_flash f;
static struct fake_flash settings;
static uint8_t cert[IDENTITY_CERT_MAX];
static size_t cert_len;

static struct {
	uint32_t calls;
	uint32_t fail_from;  /* 0: never */
	uint32_t magic_left; /* so many tokens have the mark of the store in them */
} rnd;

psa_status_t __wrap_mbedtls_psa_external_get_random(void *context, uint8_t *p, size_t len,
						    size_t *got)
{
	ARG_UNUSED(context);
	rnd.calls++;
	if ((rnd.fail_from != 0U) && (rnd.calls >= rnd.fail_from)) {
		return PSA_ERROR_HARDWARE_FAILURE;
	}
	*got = len;
	for (size_t i = 0U; i < len; i++) {
		p[i] = (uint8_t)(fake_random(&f) >> 11);
	}
	/* The serial number and the token have this length; the mark in the first does no harm. */
	if ((len == 16U) && (rnd.magic_left > 0U)) {
		rnd.magic_left--;
		(void)memcpy(&p[4], "LMN1", 4U);
	}
	return PSA_SUCCESS;
}

static struct {
	uint32_t calls;
	uint32_t erases; /* of the flash at the last call */
	uint32_t random; /* calls of the random generator at the last call */
	int answer;
} radio;

static int radio_on(void)
{
	radio.calls++;
	radio.erases = f.erases;
	radio.random = rnd.calls;
	return radio.answer;
}

static int load_with(int (*on)(void))
{
	const struct identity_start from = {
	    .flash = &f.api, .mac = {0x10, 0x20, 0x30, 0xAB, 0x0C, 0xDE}, .radio_on = on};
	int rc = identity_load(&from, stack, K_THREAD_STACK_SIZEOF(stack));
	const uint8_t *slot = identity_test_slot();

	for (size_t i = 0U; i < CFG_SLOT_MAX; i++) {
		zassert_equal(slot[i], 0U, "byte %zu of the slot stays after %d", i, rc);
	}
	zassert_false(f.misuse);
	if (rc != 0) {
		zassert_str_equal(identity_get()->token, "");
		zassert_str_equal(identity_get()->pin, "");
		zassert_str_equal(identity_get()->passphrase, "");
		return rc;
	}
	cert_len = sizeof(cert);
	zassert_ok(tls_credential_get(CONFIG_LUMNAL_PUSH_SEC_TAG, TLS_CREDENTIAL_PUBLIC_CERTIFICATE,
				      cert, &cert_len));
	return 0;
}

static int load(void) { return load_with(radio_on); }

static void new_settings(void)
{
	fake_init(&settings, 7U);
	zassert_equal(cfg_service_init(CFG_SETTINGS, &settings.api), -ENOENT);
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	fake_init(&f, 77U);
	new_settings();
	(void)memset(&rnd, 0, sizeof(rnd));
	(void)memset(&radio, 0, sizeof(radio));
}

/* The registered certificate is correct, and its key is the registered one. */
static void check_credentials(void)
{
	static const uint8_t message[32] = {1U, 2U, 3U};
	psa_key_attributes_t a = PSA_KEY_ATTRIBUTES_INIT;
	uint8_t signature[64];
	uint8_t raw[32];
	char name[64];
	mbedtls_x509_crt x;
	psa_key_id_t key;
	size_t len = sizeof(key);
	uint32_t flags = 0U;

	zassert_ok(tls_credential_get(CONFIG_LUMNAL_PUSH_SEC_TAG, TLS_CREDENTIAL_PRIVATE_KEY_PSA,
				      &key, &len));
	mbedtls_x509_crt_init(&x);
	zassert_ok(mbedtls_x509_crt_parse_der(&x, cert, cert_len));
	zassert_equal(x.version, 3);
	zassert_equal(x.serial.len, 16U);
	zassert_equal(x.valid_from.year, 2000);
	zassert_equal(x.valid_to.year, 2049);
	zassert_true(mbedtls_x509_dn_gets(name, sizeof(name), &x.subject) > 0);
	zassert_str_equal(name, "CN=lumnal-ab0cde.local");
	zassert_true(mbedtls_x509_crt_has_ext_type(&x, MBEDTLS_X509_EXT_SUBJECT_ALT_NAME));
	zassert_equal(x.subject_alt_names.buf.len, 19U);
	zassert_mem_equal(x.subject_alt_names.buf.p, "lumnal-ab0cde.local", 19U);
	zassert_is_null(x.subject_alt_names.next);
	zassert_str_equal(identity_get()->host, "lumnal-ab0cde");
	zassert_str_equal(identity_get()->ssid, "Lumnal-AB0CDE");
	zassert_ok(psa_hash_compute(PSA_ALG_SHA_256, cert, cert_len, raw, sizeof(raw), &len));
	zassert_mem_equal(identity_get()->cert_hash, raw, sizeof(raw));
	len = sizeof(key);
	zassert_equal(x.subject_raw.len, x.issuer_raw.len);
	zassert_mem_equal(x.subject_raw.p, x.issuer_raw.p, x.subject_raw.len);
	/* signed by its own key */
	zassert_ok(mbedtls_x509_crt_verify(&x, &x, NULL, NULL, &flags, NULL, NULL), "0x%x", flags);
	zassert_ok(psa_sign_hash(key, PSA_ALG_ECDSA(PSA_ALG_SHA_256), message, sizeof(message),
				 signature, sizeof(signature), &len));
	zassert_equal(len, sizeof(signature));
	/* the key does not leave PSA */
	zassert_equal(psa_export_key(key, raw, sizeof(raw), &len), PSA_ERROR_NOT_PERMITTED);
	zassert_ok(psa_get_key_attributes(key, &a));
	zassert_equal(psa_get_key_bits(&a), 256U);
	mbedtls_x509_crt_free(&x);
}

/* A start with the present flash gives the same identity. */
static void check_stable(void)
{
	struct identity_public one = *identity_get();
	uint8_t first[IDENTITY_CERT_MAX];
	size_t len = cert_len;

	(void)memcpy(first, cert, sizeof(first));
	fake_power_on(&f);
	zassert_ok(load());
	zassert_str_equal(identity_get()->token, one.token);
	zassert_str_equal(identity_get()->pin, one.pin);
	zassert_str_equal(identity_get()->passphrase, one.passphrase);
	zassert_equal(cert_len, len);
	zassert_mem_equal(cert, first, len);
}

ZTEST(identity, test_the_first_and_the_second_start)
{
	const struct identity_public *id = identity_get();
	struct identity_public other;

	zassert_ok(load());
	zassert_equal(strlen(id->token), PUSH_TOKEN_LEN);
	zassert_equal(strspn(id->token, "0123456789abcdef"), PUSH_TOKEN_LEN);
	zassert_equal(strlen(id->pin), IDENTITY_PIN_LEN);
	zassert_true(cert_len < 420U, "%zu", cert_len);
	check_credentials();
	check_stable();
	check_credentials();
	zassert_equal(f.erases, 0U);
	zassert_equal(radio.calls, 1U, "a stored identity needs no radio");
	/* another device */
	other = *id;
	new_settings();
	fake_init(&f, 78U);
	zassert_ok(load());
	zassert_true(strcmp(id->token, other.token) != 0);
	zassert_true(strcmp(id->pin, other.pin) != 0);
	zassert_true(strcmp(id->passphrase, other.passphrase) != 0);
}

/* The flash has the key one time. */
ZTEST(identity, test_the_private_key_is_only_in_its_record)
{
	struct cfg_store st;
	static uint8_t payload[CFG_PAYLOAD_MAX];
	uint8_t key[IDENTITY_KEY_LEN];
	size_t len = 0U;
	uint32_t seen = 0U;

	zassert_ok(load());
	fake_power_on(&f);
	zassert_ok(cfg_store_start(&st, &f.api, payload, &len));
	zassert_equal(cfg_records_check(payload, len), len);
	zassert_equal(cfg_records_get(payload, len, CFG_ID_PRIVATE_KEY, key, sizeof(key)), 32);
	for (size_t i = 0U; i <= (FAKE_SIZE - sizeof(key)); i++) {
		seen += (memcmp(&f.mem[i], key, sizeof(key)) == 0) ? 1U : 0U;
	}
	zassert_equal(seen, 1U);
}

ZTEST(identity, test_a_power_cut_at_each_moment)
{
	uint32_t all;
	uint32_t complete = 0U;

	f.weak_bits = true;
	zassert_ok(load());
	all = f.work;
	/* The erases are the first part; there each 7th moment is enough. */
	for (uint32_t cut = 0U; cut <= all;
	     cut += (cut < (CFG_SECTORS * FAKE_ERASE_UNITS)) ? 7U : 1U) {
		struct identity_public one;
		int rc;

		fake_init(&f, 1000U + cut);
		new_settings();
		f.weak_bits = true;
		f.cut_at = cut;
		rc = load();
		one = *identity_get();
		zassert_equal(rc == 0, cut == all, "cut %u: %d", cut, rc);
		fake_power_on(&f);
		zassert_ok(load(), "cut %u", cut);
		if (rc == 0) {
			zassert_str_equal(identity_get()->token, one.token);
			complete++;
		}
		check_stable();
	}
	zassert_equal(complete, 1U);
}

ZTEST(identity, test_a_damaged_area_gives_a_new_identity)
{
	struct identity_public one;

	zassert_ok(load());
	one = *identity_get();
	fake_power_on(&f);
	for (size_t i = 0U; i < FAKE_SIZE; i++) {
		if (f.mem[i] != 0xFFU) {
			f.mem[i] ^= 0x10U;
		}
	}
	zassert_ok(load());
	zassert_true(strcmp(identity_get()->token, one.token) != 0);
	zassert_true(strcmp(identity_get()->pin, one.pin) != 0);
	/* the label stays true: the passphrase comes from the settings (ADR-0049) */
	zassert_str_equal(identity_get()->passphrase, one.passphrase);
	check_credentials();
	check_stable();
}

/* Not complete: a later firmware could store it so. */
ZTEST(identity, test_an_image_without_each_record)
{
	static const uint16_t ids[] = {CFG_ID_PRIVATE_KEY, CFG_ID_CERTIFICATE, CFG_ID_PUSH_TOKEN,
				       CFG_ID_PASSPHRASE};
	static uint8_t slot[CFG_SLOT_MAX];
	static struct cfg_store st;

	for (size_t i = 0U; i < ARRAY_SIZE(ids); i++) {
		struct identity_public one;
		size_t len = 0U;
		int n;

		fake_init(&f, 90U + i);
		zassert_ok(load());
		one = *identity_get();
		zassert_ok(cfg_store_start(&st, &f.api, &slot[CFG_HEAD], &len));
		n = cfg_records_set(&slot[CFG_HEAD], len, ids[i], NULL, 0U);
		zassert_true(n > 0);
		zassert_ok(cfg_store_put(&st, slot, (size_t)n));
		zassert_ok(load());
		zassert_true(strcmp(identity_get()->pin, one.pin) != 0, "record %zu", i);
		zassert_str_equal(identity_get()->passphrase, one.passphrase);
		check_credentials();
		check_stable();
	}
}

ZTEST(identity, test_errors_of_the_flash)
{
	struct identity_public one;

	zassert_equal(
	    identity_load(&(struct identity_start){0}, stack, K_THREAD_STACK_SIZEOF(stack)), -EIO);
	zassert_ok(load());
	one = *identity_get();
	/* a fault makes no new identity, because the old one can be there again later */
	fake_power_on(&f);
	f.bad_read = 0xFFU;
	zassert_equal(load(), -EIO);
	zassert_equal(f.writes + f.erases, 0U);
	fake_power_on(&f);
	zassert_ok(load());
	zassert_str_equal(identity_get()->token, one.token);
	/* a new device that cannot write */
	fake_init(&f, 5U);
	f.bad_write = true;
	zassert_true(load() < 0);
	fake_init(&f, 5U);
	f.bad_erase = 0xFFU;
	(void)memset(f.mem, 0, sizeof(f.mem));
	zassert_true(load() < 0);
}

ZTEST(identity, test_a_wipe_that_is_not_complete)
{
	static uint8_t slot[CFG_SLOT_MAX];
	static struct cfg_store st;
	uint32_t at = 0U;
	size_t len = 0U;
	size_t size = 0U;

	zassert_ok(load());
	zassert_ok(cfg_store_start(&st, &f.api, &slot[CFG_HEAD], &len));
	zassert_ok(cfg_store_begin(&st, slot, 0U, true, &at, &size));
	zassert_ok(f.api.write(&f, at, slot, size));
	fake_power_on(&f);
	f.bad_erase = 0xFFU;
	zassert_equal(load(), -ENOTEMPTY);
	fake_power_on(&f);
	zassert_ok(load(), "after a complete wipe: a new identity");
	check_stable();
}

ZTEST(identity, test_no_random_numbers)
{
	uint32_t all;

	zassert_ok(load());
	all = rnd.calls;
	zassert_true(all >= 4U);
	for (uint32_t i = 1U; i <= all; i++) {
		fake_init(&f, 77U);
		new_settings();
		rnd.calls = 0U;
		rnd.fail_from = i;
		zassert_true(load() < 0, "no numbers from call %u", i);
		/* nothing is stored: the next start makes it */
		rnd.fail_from = 0U;
		fake_power_on(&f);
		zassert_ok(load());
	}
}

ZTEST(identity, test_random_data_that_the_store_refuses)
{
	/* a serial number and a token in each of the first two attempts */
	rnd.magic_left = 4U;
	zassert_ok(load());
	zassert_equal(rnd.magic_left, 0U);
	zassert_is_null(strstr(identity_get()->token, "4c4d4e31"));
	check_credentials();
	check_stable();
	fake_init(&f, 6U);
	rnd.magic_left = 6U;
	zassert_equal(load(), -EINVAL, "three attempts");
	zassert_equal(rnd.magic_left, 0U);
}

/* Each start frees the key of the start before: PSA has few places. */
ZTEST(identity, test_many_starts)
{
	zassert_ok(load());
	for (uint32_t i = 0U; i < 50U; i++) {
		check_stable();
	}
}

/* ADR-0008 item 2 */
ZTEST(identity, test_no_identity_without_the_radio)
{
	(void)memset(f.mem, 0, sizeof(f.mem)); /* each sector needs an erase */
	radio.answer = -ETIMEDOUT;
	zassert_equal(load(), -ENOTSUP);
	zassert_equal(radio.calls, 1U);
	zassert_equal(load_with(NULL), -ENOTSUP);
	zassert_equal(rnd.calls, 0U);
	zassert_equal(cfg_service_get(CFG_SETTINGS, CFG_ID_FALLBACK_PASSPHRASE, cert, 16U),
		      -ENOENT);
	/* the next start tries again: all erases are before the radio, all numbers after it */
	fake_init(&f, 77U);
	(void)memset(f.mem, 0, sizeof(f.mem));
	radio.answer = 0;
	zassert_ok(load());
	zassert_equal(f.erases, CFG_SECTORS);
	zassert_equal(radio.erases, CFG_SECTORS);
	zassert_equal(radio.random, 0U);
	zassert_true(rnd.calls > 0U);
}

/* SYS-013: 16 characters of 32. */
ZTEST(identity, test_the_passphrase)
{
	static char seen[1000][IDENTITY_PASSPHRASE_LEN + 1U];
	uint32_t used[128] = {0};
	uint32_t kinds = 0U;

	for (size_t i = 0U; i < ARRAY_SIZE(seen); i++) {
		fake_init(&f, 5000U + (uint32_t)i);
		new_settings();
		zassert_ok(load());
		(void)strcpy(seen[i], identity_get()->passphrase);
		zassert_equal(strlen(seen[i]), 16U);
		zassert_equal(strspn(seen[i], "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"), 16U);
		for (size_t k = 0U; k < i; k++) {
			zassert_true(strcmp(seen[i], seen[k]) != 0);
		}
		for (size_t k = 0U; k < 16U; k++) {
			used[(uint8_t)seen[i][k]]++;
		}
	}
	for (size_t c = 0U; c < ARRAY_SIZE(used); c++) {
		kinds += (used[c] > 0U) ? 1U : 0U;
		/* 500 of each; five times the standard deviation */
		zassert_true((used[c] == 0U) || ((used[c] > 390U) && (used[c] < 610U)));
	}
	zassert_equal(kinds, 32U);
}

/* ADR-0049: two copies, and the one of the identity counts. */
ZTEST(identity, test_the_second_copy)
{
	char got[IDENTITY_PASSPHRASE_LEN + 1U] = {0};
	struct identity_public one;

	zassert_ok(load());
	one = *identity_get();
	zassert_equal(cfg_service_get(CFG_SETTINGS, CFG_ID_FALLBACK_PASSPHRASE, got, 16U), 16);
	zassert_str_equal(got, one.passphrase);
	/* another one, and none */
	for (uint32_t i = 0U; i < 2U; i++) {
		zassert_ok(cfg_service_set(CFG_SETTINGS, CFG_ID_FALLBACK_PASSPHRASE,
					   "ABCDEFGHJKLMNPQR", (i == 0U) ? 16U : 0U));
		fake_power_on(&f);
		zassert_ok(load());
		zassert_str_equal(identity_get()->passphrase, one.passphrase);
		(void)cfg_service_get(CFG_SETTINGS, CFG_ID_FALLBACK_PASSPHRASE, got, 16U);
		zassert_str_equal(got, one.passphrase);
	}
	/* a wrong copy is no copy: too short, or with another character */
	for (uint32_t i = 0U; i < 2U; i++) {
		fake_init(&f, 60U + i);
		zassert_ok(cfg_service_set(CFG_SETTINGS, CFG_ID_FALLBACK_PASSPHRASE,
					   "ABCDEFGHJKLMNPQ0", 15U + i));
		zassert_ok(load());
		zassert_is_null(strstr(identity_get()->passphrase, "ABCDEFGHJKLMNPQ"));
	}
	/* settings that take no change: the identity works */
	one = *identity_get();
	zassert_equal(cfg_service_init(CFG_SETTINGS, NULL), -EIO);
	fake_power_on(&f);
	zassert_ok(load());
	zassert_str_equal(identity_get()->passphrase, one.passphrase);
}

/* SW-027: the token of the user replaces the one of the identity, also after a start. */
ZTEST(identity, test_a_new_token)
{
	struct identity_public one;
	char second[PUSH_TOKEN_LEN + 1U];

	zassert_ok(load());
	one = *identity_get();
	zassert_ok(identity_new_token());
	(void)strcpy(second, identity_get()->token);
	zassert_equal(strspn(second, "0123456789abcdef"), PUSH_TOKEN_LEN);
	zassert_true(strcmp(second, one.token) != 0);
	zassert_str_equal(identity_get()->pin, one.pin, "the certificate stays");
	check_stable();
	zassert_str_equal(identity_get()->token, second);
	/* no random numbers, and no room: the token stays */
	rnd.fail_from = rnd.calls + 1U;
	zassert_equal(identity_new_token(), -EIO);
	zassert_str_equal(identity_get()->token, second);
	rnd.fail_from = 0U;
	zassert_equal(cfg_service_init(CFG_SETTINGS, NULL), -EIO);
	zassert_not_equal(identity_new_token(), 0);
	zassert_str_equal(identity_get()->token, second);
	/* a record of another length is no token */
	new_settings();
	zassert_ok(cfg_service_set(CFG_SETTINGS, CFG_ID_NEW_TOKEN, "123456789012345", 15U));
	fake_power_on(&f);
	zassert_ok(load());
	zassert_str_equal(identity_get()->token, one.token);
}

ZTEST_SUITE(identity, NULL, NULL, before, NULL, NULL);
