/* SPDX-License-Identifier: Apache-2.0 */
/* See web_hash.h. */
#include "web_hash.h"

#include <errno.h>
#include <string.h>

#include <mbedtls/platform_util.h>
#include <psa/crypto.h>
#include <zephyr/sys/byteorder.h>

#define VERSION 1U
#define ROUNDS_MAX 1000000U /* a damaged record must not hold the server for hours */

bool web_password_ok(const char *password)
{
	size_t bytes = strlen(password);
	size_t chars = 0U;

	for (size_t i = 0U; i < bytes; i++) {
		chars += (((uint8_t)password[i] & 0xC0U) != 0x80U) ? 1U : 0U;
	}
	return (chars >= WEB_PASSWORD_CHARS_MIN) && (bytes <= WEB_PASSWORD_BYTES_MAX);
}

int web_hash_derive(const char *password, const struct web_salt *salt, uint8_t to[WEB_HASH_LEN])
{
	psa_key_derivation_operation_t op = PSA_KEY_DERIVATION_OPERATION_INIT;
	psa_status_t s = psa_key_derivation_setup(&op, PSA_ALG_PBKDF2_HMAC(PSA_ALG_SHA_256));

	s = (s == PSA_SUCCESS)
		? psa_key_derivation_input_integer(&op, PSA_KEY_DERIVATION_INPUT_COST, salt->rounds)
		: s;
	s = (s == PSA_SUCCESS) ? psa_key_derivation_input_bytes(&op, PSA_KEY_DERIVATION_INPUT_SALT,
								salt->bytes, salt->len)
			       : s;
	s = (s == PSA_SUCCESS)
		? psa_key_derivation_input_bytes(&op, PSA_KEY_DERIVATION_INPUT_PASSWORD,
						 (const uint8_t *)password, strlen(password))
		: s;
	s = (s == PSA_SUCCESS) ? psa_key_derivation_output_bytes(&op, to, WEB_HASH_LEN) : s;
	(void)psa_key_derivation_abort(&op);
	return (s == PSA_SUCCESS) ? 0 : -EIO;
}

int web_hash_make(const char *password, struct web_password *to)
{
	const struct web_salt salt = {to->salt, sizeof(to->salt), WEB_HASH_ROUNDS};

	to->rounds = WEB_HASH_ROUNDS;
	if (psa_generate_random(to->salt, sizeof(to->salt)) != PSA_SUCCESS) {
		return -EIO;
	}
	return web_hash_derive(password, &salt, to->hash);
}

bool web_hash_same(const char *password, const struct web_password *with)
{
	const struct web_salt salt = {with->salt, sizeof(with->salt), with->rounds};
	uint8_t hash[WEB_HASH_LEN];
	uint32_t wrong = (web_hash_derive(password, &salt, hash) == 0) ? 0U : 1U;

	for (size_t i = 0U; i < sizeof(hash); i++) {
		wrong |= (uint32_t)hash[i] ^ with->hash[i];
	}
	mbedtls_platform_zeroize(hash, sizeof(hash));
	return wrong == 0U;
}

int web_hash_mark(const uint8_t key[WEB_MARK_KEY], const uint8_t id[WEB_MARK_ID],
		  uint8_t to[WEB_MARK_MAC])
{
	psa_key_attributes_t a = PSA_KEY_ATTRIBUTES_INIT;
	psa_key_id_t with = PSA_KEY_ID_NULL;
	uint8_t mac[WEB_HASH_LEN] = {0};
	size_t len;
	psa_status_t s;

	psa_set_key_usage_flags(&a, PSA_KEY_USAGE_SIGN_MESSAGE);
	psa_set_key_algorithm(&a, PSA_ALG_HMAC(PSA_ALG_SHA_256));
	psa_set_key_type(&a, PSA_KEY_TYPE_HMAC);
	s = psa_import_key(&a, key, WEB_MARK_KEY, &with);
	s = (s == PSA_SUCCESS) ? psa_mac_compute(with, PSA_ALG_HMAC(PSA_ALG_SHA_256), id,
						 WEB_MARK_ID, mac, sizeof(mac), &len)
			       : s;
	(void)psa_destroy_key(with);
	(void)memcpy(to, mac, WEB_MARK_MAC);
	return (s == PSA_SUCCESS) ? 0 : -EIO;
}

int web_hash_random(uint8_t *to, size_t len)
{
	return (psa_generate_random(to, len) == PSA_SUCCESS) ? 0 : -EIO;
}

void web_hash_encode(const struct web_password *p, uint8_t to[WEB_HASH_RECORD])
{
	to[0] = VERSION;
	sys_put_le32(p->rounds, &to[1]);
	(void)memcpy(&to[5], p->salt, sizeof(p->salt));
	(void)memcpy(&to[5U + WEB_HASH_SALT], p->hash, sizeof(p->hash));
}

int web_hash_decode(const uint8_t *from, size_t len, struct web_password *to)
{
	(void)memset(to, 0, sizeof(*to));
	if ((len != WEB_HASH_RECORD) || (from[0] != VERSION) || (sys_get_le32(&from[1]) == 0U) ||
	    (sys_get_le32(&from[1]) > ROUNDS_MAX)) {
		return -EINVAL;
	}
	to->rounds = sys_get_le32(&from[1]);
	(void)memcpy(to->salt, &from[5], sizeof(to->salt));
	(void)memcpy(to->hash, &from[5U + WEB_HASH_SALT], sizeof(to->hash));
	return 0;
}
