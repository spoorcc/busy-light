/* SPDX-License-Identifier: Apache-2.0 */
/* TC-387 (SYS-030, SYS-031; plan 38 M6b): which certificate a connection can have, and the reason
 * for the flags of Mbed TLS. */
#include <errno.h>
#include <stdlib.h>
#include <string.h>

#include <mbedtls/x509_crt.h>
#include <zephyr/ztest.h>

#include "poll/poll_cert.h"

#include "certs.h"

static struct poll_cert_info info;

/* The input is a copy of its exact size, so that ASan sees a read behind the end. */
static int check(const uint8_t *der, size_t len)
{
	uint8_t *copy = malloc((len > 0U) ? len : 1U);
	int rc;

	zassert_not_null(copy);
	(void)memcpy(copy, der, len);
	rc = poll_cert_check(copy, len, &info);
	free(copy);
	return rc;
}

#define GOOD(cert, expected, until_day)                                                            \
	do {                                                                                       \
		zassert_ok(check(cert, sizeof(cert)));                                             \
		zassert_str_equal(info.name, expected);                                            \
		zassert_str_equal(info.until, until_day);                                          \
	} while (false)

ZTEST(poll_cert, test_good)
{
	GOOD(authority, "Example CA", AUTHORITY_UNTIL);
	GOOD(self_signed, "ci.example.com", SELF_SIGNED_UNTIL);
	GOOD(no_common_name, "C=NL, O=Example Company", NO_COMMON_NAME_UNTIL);
	GOOD(odd_name, "a?b?c<\?\?>", ODD_NAME_UNTIL);
	GOOD(long_name, "A company with a name that is much longer than the page shows it",
	     LONG_NAME_UNTIL);
	GOOD(huge_subject, "", HUGE_SUBJECT_UNTIL);
}

ZTEST(poll_cert, test_refused)
{
	static uint8_t more[sizeof(authority) + 1U];

	zassert_equal(check(leaf, sizeof(leaf)), -EBADMSG, "it is not an authority");
	zassert_str_equal(info.name, "");
	zassert_equal(check(no_name, sizeof(no_name)), -EBADMSG, "Mbed TLS wants an issuer");
	zassert_equal(check(authority, 0U), -EBADMSG);
	zassert_equal(check((const uint8_t *)"-----BEGIN CERTIFICATE-----", 27U), -EBADMSG);
	(void)memcpy(more, authority, sizeof(authority));
	zassert_equal(check(more, sizeof(more)), -EBADMSG, "a byte behind it");
	for (size_t n = 1U; n < sizeof(authority); n++) {
		zassert_equal(check(authority, n), -EBADMSG, "%zu bytes", n);
	}
}

/* No crash, and only characters that the page can show. */
ZTEST(poll_cert, test_changed)
{
	static uint8_t changed[sizeof(authority)];
	uint32_t seed = 38U;
	uint32_t accepted = 0U;

	for (uint32_t i = 0U; i < 10000U; i++) {
		(void)memcpy(changed, authority, sizeof(authority));
		for (uint32_t k = 0U; k <= (i % 3U); k++) {
			seed = (seed * 1664525U) + 1013904223U;
			changed[(seed >> 8) % sizeof(changed)] = (uint8_t)(seed >> 24);
		}
		if (check(changed, sizeof(changed)) != 0) {
			continue;
		}
		accepted++;
		zassert_equal(strlen(info.until), 10U);
		for (size_t c = 0U; info.name[c] != '\0'; c++) {
			zassert_between_inclusive(info.name[c], ' ', '~');
			zassert_not_equal(info.name[c], '"');
			zassert_not_equal(info.name[c], '\\');
		}
	}
	zassert_between_inclusive(accepted, 1U, 9999U);
}

static uint32_t rsa_bits(const uint8_t *der, size_t len)
{
	mbedtls_x509_crt crt;
	uint32_t bits;

	mbedtls_x509_crt_init(&crt);
	zassert_ok(mbedtls_x509_crt_parse_der(&crt, der, len));
	bits = poll_cert_rsa_bits(&crt);
	mbedtls_x509_crt_free(&crt);
	return bits;
}

/* TC-400 */
ZTEST(poll_cert, test_rsa_bits)
{
	zassert_equal(rsa_bits(rsa_2048, sizeof(rsa_2048)), 2048U);
	zassert_equal(rsa_bits(authority, sizeof(authority)), 0U, "an elliptic curve");
}

ZTEST(poll_cert, test_reasons)
{
	const uint32_t all = UINT32_MAX;
	const uint32_t trust = MBEDTLS_X509_BADCERT_NOT_TRUSTED;
	const uint32_t name = MBEDTLS_X509_BADCERT_CN_MISMATCH;

	zassert_equal(poll_cert_reason(all), POLL_AUTHORITY);
	zassert_equal(poll_cert_reason(all & ~trust), POLL_CERT_NAME);
	zassert_equal(poll_cert_reason(all & ~(trust | name)), POLL_CERT_DATE);
	zassert_equal(poll_cert_reason(MBEDTLS_X509_BADCERT_EXPIRED), POLL_CERT_DATE);
	zassert_equal(poll_cert_reason(MBEDTLS_X509_BADCERT_FUTURE), POLL_CERT_DATE);
	zassert_equal(poll_cert_reason(MBEDTLS_X509_BADCERT_BAD_KEY), POLL_TLS);
	zassert_equal(poll_cert_reason(0U), POLL_TLS);
}

ZTEST_SUITE(poll_cert, NULL, NULL, NULL, NULL, NULL);
