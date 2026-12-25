/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The identity of the device for the push receiver (SW-027, SYS-004, SYS-034; ADR-0008; plan 36
 * section 4.3): a P-256 key, its certificate and the token, made at the first start and kept in a
 * flash partition of their own. The key stays inside PSA.
 */
#ifndef LUMNAL_IDENTITY_H
#define LUMNAL_IDENTITY_H

#include <stddef.h>

#include <zephyr/kernel.h>

#include "cfg/cfg_store.h"
#include "push_http.h"

#define IDENTITY_KEY_LEN 32U
#define IDENTITY_CERT_MAX 512U
#define IDENTITY_PIN_LEN 44U

struct identity_public {
	char token[PUSH_TOKEN_LEN + 1U];
	char pin[IDENTITY_PIN_LEN + 1U]; /* base64 of the SHA-256 of the public key */
};

/*
 * Only before the main loop: it can erase, and it blocks. Loads or makes the identity and registers
 * it as the TLS credential CONFIG_LUMNAL_PUSH_SEC_TAG. The work runs on `stack`, which is free and
 * cleared after the call. flash NULL: -EIO. 0 or a negative errno; -ENOTSUP: there is no identity,
 * and this image has no random numbers for a new one (CONFIG_LUMNAL_IDENTITY_ENTROPY).
 */
int identity_load(const struct cfg_flash *flash, k_thread_stack_t *stack, size_t stack_size);

/* After identity_load gave 0. The caller must not write the token to the log. */
const struct identity_public *identity_get(void);

#if defined(CONFIG_ZTEST)
/* The buffer that had the key: the test looks if it is clear. */
const uint8_t *identity_test_slot(void);
#endif

#endif /* LUMNAL_IDENTITY_H */
