/* SPDX-License-Identifier: Apache-2.0 */
/* See poll_cert.h. */
#include "poll_cert.h"

#include <errno.h>
#include <stdbool.h>
#include <string.h>

#include <mbedtls/x509_crt.h>
#include <zephyr/sys/util.h>

/* Text of a certificate is not trusted: it goes to a page. */
static char safe(uint8_t b)
{
	bool good = (b >= (uint8_t)' ') && (b <= (uint8_t)'~') && (b != (uint8_t)'"') &&
		    (b != (uint8_t)'\\');

	return good ? (char)b : '?';
}

static void put_name(const mbedtls_x509_name *subject, char to[POLL_CERT_NAME_MAX + 1U])
{
	static const uint8_t common[] = {0x55U, 0x04U, 0x03U}; /* 2.5.4.3 */
	char all[256];
	size_t len = 0U;

	(void)memset(to, 0, POLL_CERT_NAME_MAX + 1U);
	for (const mbedtls_x509_name *n = subject; n != NULL; n = n->next) {
		if ((n->oid.len == sizeof(common)) &&
		    (memcmp(n->oid.p, common, sizeof(common)) == 0)) {
			len = MIN(n->val.len, POLL_CERT_NAME_MAX);
			for (size_t i = 0U; i < len; i++) {
				to[i] = safe(n->val.p[i]);
			}
			return;
		}
	}
	/* a longer subject gives an error and no text */
	if (mbedtls_x509_dn_gets(all, sizeof(all), subject) > 0) {
		len = MIN(strlen(all), POLL_CERT_NAME_MAX);
	}
	for (size_t i = 0U; i < len; i++) {
		to[i] = safe((uint8_t)all[i]);
	}
}

static void put_number(char *to, size_t digits, int value)
{
	for (size_t i = digits; i > 0U; i--) {
		to[i - 1U] = "0123456789"[value % 10];
		value /= 10;
	}
}

static bool same(const mbedtls_x509_buf *a, const mbedtls_x509_buf *b)
{
	return (a->len == b->len) && (memcmp(a->p, b->p, a->len) == 0);
}

int poll_cert_check(const uint8_t *der, size_t len, struct poll_cert_info *to)
{
	mbedtls_x509_crt crt;
	int rc = -EBADMSG;

	*to = (struct poll_cert_info){.until = "0000-00-00"};
	mbedtls_x509_crt_init(&crt);
	/* the length: nothing is behind the certificate */
	if ((mbedtls_x509_crt_parse_der(&crt, der, len) == 0) && (crt.raw.len == len) &&
	    ((mbedtls_x509_crt_get_ca_istrue(&crt) == 1) ||
	     same(&crt.issuer_raw, &crt.subject_raw))) {
		put_name(&crt.subject, to->name);
		put_number(&to->until[0], 4U, crt.valid_to.year);
		put_number(&to->until[5], 2U, crt.valid_to.mon);
		put_number(&to->until[8], 2U, crt.valid_to.day);
		rc = 0;
	}
	mbedtls_x509_crt_free(&crt);
	return rc;
}

uint32_t poll_cert_rsa_bits(const mbedtls_x509_crt *crt)
{
	return PSA_KEY_TYPE_IS_RSA(mbedtls_pk_get_key_type(&crt->pk))
		   ? (uint32_t)mbedtls_pk_get_bitlen(&crt->pk)
		   : 0U;
}

enum poll_reason poll_cert_reason(uint32_t flags)
{
	if ((flags & (uint32_t)MBEDTLS_X509_BADCERT_NOT_TRUSTED) != 0U) {
		return POLL_AUTHORITY;
	}
	if ((flags & (uint32_t)MBEDTLS_X509_BADCERT_CN_MISMATCH) != 0U) {
		return POLL_CERT_NAME;
	}
	if ((flags & (uint32_t)(MBEDTLS_X509_BADCERT_EXPIRED | MBEDTLS_X509_BADCERT_FUTURE)) !=
	    0U) {
		return POLL_CERT_DATE;
	}
	return POLL_TLS;
}
