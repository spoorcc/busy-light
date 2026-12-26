/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The web password (SYS-034, SW-031; ADR-0048; plan 39 section 4.6): only a salt and a slow hash
 * are stored (PBKDF2-HMAC-SHA-256). psa_crypto_init must have run.
 */
#ifndef LUMNAL_WEB_HASH_H
#define LUMNAL_WEB_HASH_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define WEB_PASSWORD_CHARS_MIN 10U
#define WEB_PASSWORD_BYTES_MAX 64U
#define WEB_HASH_ROUNDS 10000U
#define WEB_HASH_SALT 16U
#define WEB_HASH_LEN 32U
#define WEB_MARK_KEY 32U
#define WEB_MARK_ID 8U
#define WEB_MARK_MAC 16U
#define WEB_HASH_RECORD (1U + 4U + WEB_HASH_SALT + WEB_HASH_LEN)

struct web_password {
	uint32_t rounds;
	uint8_t salt[WEB_HASH_SALT];
	uint8_t hash[WEB_HASH_LEN];
};

/* A new password: long enough in characters (UTF-8), and not too long in bytes. */
bool web_password_ok(const char *password);

/* A new salt, and the hash. 0 or -EIO. */
int web_hash_make(const char *password, struct web_password *to);
/* The comparison reads all bytes. An error counts as another password. */
bool web_hash_same(const char *password, const struct web_password *with);

/* The record CFG_ID_WEB_PASSWORD. Decode: 0 or -EINVAL. */
void web_hash_encode(const struct web_password *p, uint8_t to[WEB_HASH_RECORD]);
int web_hash_decode(const uint8_t *from, size_t len, struct web_password *to);

/*
 * The mark of a browser (SYS-039): the start of the HMAC-SHA-256 over its number, with a key that
 * only the device has. 0 or -EIO.
 */
int web_hash_mark(const uint8_t key[WEB_MARK_KEY], const uint8_t id[WEB_MARK_ID],
		  uint8_t to[WEB_MARK_MAC]);
/* 0 or -EIO. */
int web_hash_random(uint8_t *to, size_t len);

struct web_salt {
	const uint8_t *bytes;
	size_t len;
	uint32_t rounds;
};
/* For the known answers of the test. 0 or -EIO. */
int web_hash_derive(const char *password, const struct web_salt *salt, uint8_t to[WEB_HASH_LEN]);

#endif /* LUMNAL_WEB_HASH_H */
