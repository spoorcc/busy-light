/* SPDX-License-Identifier: Apache-2.0 */
/* See identity.h. */
#include "identity.h"

#include <errno.h>
#include <stdio.h>
#include <string.h>

#include <mbedtls/pk.h>
#include <mbedtls/platform_util.h>
#include <mbedtls/x509_crt.h>
#include <psa/crypto.h>
#include <zephyr/logging/log.h>
#include <zephyr/net/tls_credentials.h>
#include <zephyr/sys/base64.h>
#include <zephyr/sys/printk.h>
#include <zephyr/sys/util.h>

#include "cfg/cfg_records.h"
#include "cfg/cfg_service.h"

LOG_MODULE_REGISTER(identity, LOG_LEVEL_INF);

#define ATTEMPTS 3U /* cfg_records refuses some random data (plan 33, rule 14) */
#define TOKEN_RAW (PUSH_TOKEN_LEN / 2U)
#define SERIAL_LEN 16U
#define HASH_LEN 32U
#define POINT_LEN 65U					/* 0x04, X, Y */
#define HOST_LEN (IDENTITY_NAME_LEN + sizeof(".local")) /* with the zero */
#define MAC_TAIL 3U					/* bytes of the MAC address in the name */

/* The DER text of SubjectPublicKeyInfo of a P-256 key before the point (RFC 5480). */
static const uint8_t spki_head[] = {0x30, 0x59, 0x30, 0x13, 0x06, 0x07, 0x2A, 0x86, 0x48,
				    0xCE, 0x3D, 0x02, 0x01, 0x06, 0x08, 0x2A, 0x86, 0x48,
				    0xCE, 0x3D, 0x03, 0x01, 0x07, 0x03, 0x42, 0x00};

static struct cfg_store store;
static uint8_t slot[CFG_SLOT_MAX]; /* has the key during identity_load only */
static struct identity_public public;
static struct identity_public made; /* names and passphrase during identity_load */

/* The TLS credentials point to these. */
static psa_key_id_t key;
static uint8_t cert[IDENTITY_CERT_MAX];

static struct k_thread worker;

static int from_psa(psa_status_t status) { return (status == PSA_SUCCESS) ? 0 : -EIO; }

static void drop_key(void)
{
	(void)psa_destroy_key(key);
	key = PSA_KEY_ID_NULL;
}

static void key_attributes(psa_key_attributes_t *a, psa_key_usage_t usage)
{
	psa_set_key_usage_flags(a, usage);
	psa_set_key_algorithm(a, PSA_ALG_ECDSA(PSA_ALG_ANY_HASH));
	psa_set_key_type(a, PSA_KEY_TYPE_ECC_KEY_PAIR(PSA_ECC_FAMILY_SECP_R1));
	psa_set_key_bits(a, IDENTITY_KEY_LEN * 8U);
}

/* From here on, nobody can read the key from PSA. */
static int import_key(const uint8_t raw[IDENTITY_KEY_LEN])
{
	psa_key_attributes_t a = PSA_KEY_ATTRIBUTES_INIT;

	key_attributes(&a, PSA_KEY_USAGE_SIGN_HASH);
	return from_psa(psa_import_key(&a, raw, IDENTITY_KEY_LEN, &key));
}

static int generate_key(uint8_t raw[IDENTITY_KEY_LEN])
{
	psa_key_attributes_t a = PSA_KEY_ATTRIBUTES_INIT;
	psa_key_id_t first = PSA_KEY_ID_NULL;
	size_t len = 0U;
	int rc;

	key_attributes(&a, PSA_KEY_USAGE_EXPORT);
	rc = from_psa(psa_generate_key(&a, &first));
	if (rc != 0) {
		return rc;
	}
	rc = from_psa(psa_export_key(first, raw, IDENTITY_KEY_LEN, &len));
	(void)psa_destroy_key(first);
	if ((rc == 0) && (len != IDENTITY_KEY_LEN)) {
		rc = -EIO;
	}
	return (rc == 0) ? import_key(raw) : rc;
}

static int hash_of_public_key(uint8_t hash[HASH_LEN])
{
	uint8_t spki[sizeof(spki_head) + POINT_LEN];
	size_t len = 0U;
	int rc;

	(void)memcpy(spki, spki_head, sizeof(spki_head));
	rc = from_psa(psa_export_public_key(key, &spki[sizeof(spki_head)], POINT_LEN, &len));
	if (rc != 0) {
		return rc;
	}
	return from_psa(
	    psa_hash_compute(PSA_ALG_SHA_256, spki, sizeof(spki), hash, HASH_LEN, &len));
}

/* The length of the DER text at the start of `cert`, or a negative errno. */
static int write_cert(void)
{
	char host[HOST_LEN];
	char name[sizeof("CN=") + HOST_LEN];
	mbedtls_x509_san_list san = {0};
	uint8_t serial[SERIAL_LEN];
	mbedtls_x509write_cert w;
	mbedtls_pk_context pk;
	int n = from_psa(psa_generate_random(serial, sizeof(serial)));

	if (n != 0) {
		return n;
	}
	serial[0] = (serial[0] & 0x7FU) | 0x40U; /* positive, and no zero byte at the start */
	/* A browser compares the name with the address that the user typed. */
	(void)snprintf(host, sizeof(host), "%s.local", made.host);
	(void)snprintf(name, sizeof(name), "CN=%s", host);
	san.node.type = MBEDTLS_X509_SAN_DNS_NAME;
	san.node.san.unstructured_name.p = (unsigned char *)host;
	san.node.san.unstructured_name.len = strlen(host);
	mbedtls_pk_init(&pk);
	mbedtls_x509write_crt_init(&w);
	mbedtls_x509write_crt_set_version(&w, MBEDTLS_X509_CRT_VERSION_3);
	mbedtls_x509write_crt_set_md_alg(&w, MBEDTLS_MD_SHA256);
	n = mbedtls_pk_wrap_psa(&pk, key);
	n = (n == 0) ? mbedtls_x509write_crt_set_serial_raw(&w, serial, sizeof(serial)) : n;
	n = (n == 0) ? mbedtls_x509write_crt_set_validity(&w, "20000101000000", "20491231235959")
		     : n;
	n = (n == 0) ? mbedtls_x509write_crt_set_subject_name(&w, name) : n;
	n = (n == 0) ? mbedtls_x509write_crt_set_issuer_name(&w, name) : n;
	n = (n == 0) ? mbedtls_x509write_crt_set_subject_alternative_name(&w, &san) : n;
	if (n == 0) {
		mbedtls_x509write_crt_set_subject_key(&w, &pk);
		mbedtls_x509write_crt_set_issuer_key(&w, &pk);
		n = mbedtls_x509write_crt_der(&w, cert, sizeof(cert));
	}
	mbedtls_x509write_crt_free(&w);
	mbedtls_pk_free(&pk);
	if (n <= 0) {
		LOG_ERR("certificate: -0x%04x", (unsigned int)-n);
		return -EIO;
	}
	(void)memmove(cert, &cert[sizeof(cert) - (size_t)n], (size_t)n); /* it is at the end */
	return n;
}

struct secret {
	uint8_t key[IDENTITY_KEY_LEN];
	uint8_t token[TOKEN_RAW];
};

/* The key in PSA, the certificate and the public values. */
static int finish(const struct secret *s, size_t cert_len)
{
	uint8_t hash[HASH_LEN];
	size_t len = 0U;
	int rc = hash_of_public_key(hash);

	if (rc != 0) {
		return rc;
	}
	public = made;
	(void)base64_encode((uint8_t *)public.pin, sizeof(public.pin), &len, hash, sizeof(hash));
	rc = from_psa(psa_hash_compute(PSA_ALG_SHA_256, cert, cert_len, public.cert_hash,
				       sizeof(public.cert_hash), &len));
	if (rc != 0) {
		return rc;
	}
	(void)bin2hex(s->token, sizeof(s->token), public.token, sizeof(public.token));
	/* a second call, in a test */
	(void)tls_credential_delete(CONFIG_LUMNAL_PUSH_SEC_TAG, TLS_CREDENTIAL_PUBLIC_CERTIFICATE);
	(void)tls_credential_delete(CONFIG_LUMNAL_PUSH_SEC_TAG, TLS_CREDENTIAL_PRIVATE_KEY_PSA);
	rc = tls_credential_add(CONFIG_LUMNAL_PUSH_SEC_TAG, TLS_CREDENTIAL_PUBLIC_CERTIFICATE, cert,
				cert_len);
	return (rc == 0) ? tls_credential_add(CONFIG_LUMNAL_PUSH_SEC_TAG,
					      TLS_CREDENTIAL_PRIVATE_KEY_PSA, &key, sizeof(key))
			 : rc;
}

/* A new key, certificate and token in the payload. -EINVAL: the store cannot hold this data. */
static int make_payload(struct secret *s, size_t *len, size_t *cert_len)
{
	uint8_t *payload = &slot[CFG_HEAD];
	int n = generate_key(s->key);

	n = (n == 0) ? write_cert() : n;
	if (n < 0) {
		return n;
	}
	*cert_len = (size_t)n;
	n = from_psa(psa_generate_random(s->token, sizeof(s->token)));
	n = (n == 0) ? cfg_records_set(payload, 0U, CFG_ID_PRIVATE_KEY, s->key, sizeof(s->key)) : n;
	n = (n > 0) ? cfg_records_set(payload, (size_t)n, CFG_ID_CERTIFICATE, cert, *cert_len) : n;
	n = (n > 0)
		? cfg_records_set(payload, (size_t)n, CFG_ID_PUSH_TOKEN, s->token, sizeof(s->token))
		: n;
	n = (n > 0) ? cfg_records_set(payload, (size_t)n, CFG_ID_PASSPHRASE, made.passphrase,
				      IDENTITY_PASSPHRASE_LEN)
		    : n;
	*len = (n > 0) ? (size_t)n : 0U;
	return (n > 0) ? 0 : n;
}

/* ---- the passphrase ---- */

/* Without the characters that look like another one: 32, so each byte gives one without a bias. */
static const char alphabet[] = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
BUILD_ASSERT(sizeof(alphabet) == (32U + 1U));

/* Reads the record of an area into made.passphrase. False: there is no correct one. */
static bool is_passphrase(int len)
{
	if ((len != (int)IDENTITY_PASSPHRASE_LEN) ||
	    (strspn(made.passphrase, alphabet) != IDENTITY_PASSPHRASE_LEN)) {
		mbedtls_platform_zeroize(made.passphrase, sizeof(made.passphrase));
		return false;
	}
	return true;
}

static int new_passphrase(void)
{
	uint8_t raw[IDENTITY_PASSPHRASE_LEN];
	int rc = from_psa(psa_generate_random(raw, sizeof(raw)));

	for (size_t i = 0U; (rc == 0) && (i < sizeof(raw)); i++) {
		made.passphrase[i] = alphabet[raw[i] % 32U];
	}
	mbedtls_platform_zeroize(raw, sizeof(raw));
	return rc;
}

/* The second copy (ADR-0049). A settings area that takes no change is no reason to stop. */
static void copy_to_settings(void)
{
	int rc = cfg_service_set(CFG_SETTINGS, CFG_ID_FALLBACK_PASSPHRASE, public.passphrase,
				 IDENTITY_PASSPHRASE_LEN);

	if (rc != 0) {
		LOG_ERR("the passphrase has no second copy: %d", rc);
	}
}

/* The token of the user, when there is one. */
static void take_new_token(void)
{
	uint8_t raw[TOKEN_RAW];

	if (cfg_service_get(CFG_SETTINGS, CFG_ID_NEW_TOKEN, raw, sizeof(raw)) == (int)sizeof(raw)) {
		(void)bin2hex(raw, sizeof(raw), public.token, sizeof(public.token));
	}
	mbedtls_platform_zeroize(raw, sizeof(raw));
}

int identity_new_token(void)
{
	uint8_t raw[TOKEN_RAW];
	int rc = from_psa(psa_generate_random(raw, sizeof(raw)));

	rc = (rc == 0) ? cfg_service_set(CFG_SETTINGS, CFG_ID_NEW_TOKEN, raw, sizeof(raw)) : rc;
	if (rc == 0) {
		(void)bin2hex(raw, sizeof(raw), public.token, sizeof(public.token));
	}
	mbedtls_platform_zeroize(raw, sizeof(raw));
	return rc;
}

/* ---- the two parts of the load, on the thread with the large stack ---- */

static int make(struct secret *s)
{
	bool first = made.passphrase[0] == '\0';
	size_t len = 0U;
	size_t cert_len = 0U;
	int rc = first ? new_passphrase() : 0;

	rc = (rc == 0) ? -EINVAL : rc;
	for (uint32_t i = 0U; (i < ATTEMPTS) && (rc == -EINVAL); i++) {
		drop_key();
		rc = make_payload(s, &len, &cert_len);
	}
	rc = (rc == 0) ? cfg_store_put(&store, slot, len) : rc;
	rc = (rc == 0) ? finish(s, cert_len) : rc;
	if (rc == 0) {
		LOG_WRN("new identity: each sender needs the new token and fingerprint");
		if (first) {
			identity_print_label();
		}
	}
	return rc;
}

/* -ENOENT: the image has no complete identity. Then its passphrase stays, when it has one. */
static int use_stored(struct secret *s, size_t len)
{
	const uint8_t *payload = &slot[CFG_HEAD];
	size_t good = cfg_records_check(payload, len);
	int n = cfg_records_get(payload, good, CFG_ID_CERTIFICATE, cert, sizeof(cert));
	int rc;

	if (!is_passphrase(cfg_records_get(payload, good, CFG_ID_PASSPHRASE, made.passphrase,
					   IDENTITY_PASSPHRASE_LEN))) {
		return -ENOENT; /* also an identity of a firmware before plan 39 */
	}
	if ((n <= 0) ||
	    (cfg_records_get(payload, good, CFG_ID_PRIVATE_KEY, s->key, sizeof(s->key)) !=
	     (int)sizeof(s->key)) ||
	    (cfg_records_get(payload, good, CFG_ID_PUSH_TOKEN, s->token, sizeof(s->token)) !=
	     (int)sizeof(s->token))) {
		return -ENOENT;
	}
	rc = import_key(s->key);
	return (rc == 0) ? finish(s, (size_t)n) : rc;
}

/* -ENOENT: something is missing, and all erases are done. */
static int load(const struct cfg_flash *flash, struct secret *s)
{
	size_t len = 0U;
	int rc = from_psa(psa_crypto_init());

	drop_key();
	rc = (rc == 0) ? cfg_store_start(&store, flash, &slot[CFG_HEAD], &len) : rc;
	return (rc == 0) ? use_stored(s, len) : rc;
}

/* flash NULL: the second part. */
static void run(void *flash, void *result, void *unused)
{
	struct secret s = {0};
	int rc = (flash != NULL) ? load(flash, &s) : make(&s);

	ARG_UNUSED(unused);
	if (rc != 0) {
		drop_key();
		mbedtls_platform_zeroize(&public, sizeof(public));
	}
	mbedtls_platform_zeroize(&s, sizeof(s));
	mbedtls_platform_zeroize(slot, sizeof(slot));
	*(int *)result = rc;
}

/* The key and the signature need more stack than the main thread has. */
static int run_part(const struct cfg_flash *flash, k_thread_stack_t *stack, size_t stack_size)
{
	int rc = -EIO;

	(void)k_thread_create(&worker, stack, stack_size, run, (void *)flash, &rc, NULL,
			      k_thread_priority_get(k_current_get()), 0U, K_NO_WAIT);
	(void)k_thread_join(&worker, K_FOREVER);
	mbedtls_platform_zeroize(K_THREAD_STACK_BUFFER(stack), stack_size);
	return rc;
}

static void make_names(const uint8_t mac[6])
{
	const uint8_t *tail = &mac[6U - MAC_TAIL];

	mbedtls_platform_zeroize(&made, sizeof(made));
	(void)snprintf(made.host, sizeof(made.host), "lumnal-%02x%02x%02x", tail[0], tail[1],
		       tail[2]);
	(void)snprintf(made.ssid, sizeof(made.ssid), "Lumnal-%02X%02X%02X", tail[0], tail[1],
		       tail[2]);
}

/* What the first part did not find. */
static int load_rest(const struct identity_start *from, k_thread_stack_t *stack, size_t stack_size)
{
	if (made.passphrase[0] == '\0') {
		(void)is_passphrase(cfg_service_get(CFG_SETTINGS, CFG_ID_FALLBACK_PASSPHRASE,
						    made.passphrase, IDENTITY_PASSPHRASE_LEN));
	}
	if ((from->radio_on == NULL) || (from->radio_on() != 0)) {
		LOG_ERR("no radio, so no random numbers for a new identity");
		return -ENOTSUP;
	}
	return run_part(NULL, stack, stack_size);
}

int identity_load(const struct identity_start *from, k_thread_stack_t *stack, size_t stack_size)
{
	int rc;

	if (from->flash == NULL) {
		return -EIO;
	}
	make_names(from->mac);
	rc = run_part(from->flash, stack, stack_size);
	/* -EIO, -ENOTEMPTY: a fault, and no new identity */
	rc = (rc == -ENOENT) ? load_rest(from, stack, stack_size) : rc;
	if (rc == 0) {
		copy_to_settings();
		take_new_token();
	}
	mbedtls_platform_zeroize(&made, sizeof(made));
	return rc;
}

const struct identity_public *identity_get(void) { return &public; }

/* The only place that writes the passphrase (SYS-013, ADR-0006 item 7). Not the log: the log can go
 * to other places later. */
void identity_print_label(void)
{
	if (public.passphrase[0] != '\0') {
		printk("label: %s %s\n", public.ssid, public.passphrase);
	}
}

#if defined(CONFIG_ZTEST)
const uint8_t *identity_test_slot(void) { return slot; }
#endif
