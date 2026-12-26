/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The identity of the device (SW-027, SW-033, SYS-004, SYS-013, SYS-034; ADR-0008, ADR-0049; plan
 * 36 section 4.3, plan 39 section 4.4): a P-256 key, its certificate, the token, and the unit
 * passphrase that is on the label. They are made at the first start and kept in a flash partition
 * of their own. The key stays inside PSA. The passphrase has a second copy in the settings.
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
#define IDENTITY_PASSPHRASE_LEN 16U
#define IDENTITY_NAME_LEN 13U /* lumnal-xxxxxx */
#define IDENTITY_HASH_LEN 32U

struct identity_public {
	char token[PUSH_TOKEN_LEN + 1U];
	char pin[IDENTITY_PIN_LEN + 1U];      /* base64 of the SHA-256 of the public key */
	uint8_t cert_hash[IDENTITY_HASH_LEN]; /* SHA-256 of the certificate: a browser shows it */
	char passphrase[IDENTITY_PASSPHRASE_LEN + 1U]; /* a secret */
	char host[IDENTITY_NAME_LEN + 1U];	       /* lumnal-xxxxxx, without .local */
	char ssid[IDENTITY_NAME_LEN + 1U];	       /* Lumnal-XXXXXX, the setup network */
};

/*
 * Only before the main loop, after cfg_service_init(CFG_SETTINGS): it can erase, and it blocks.
 * Loads the identity, or makes what is missing, and registers it as the TLS credential
 * CONFIG_LUMNAL_PUSH_SEC_TAG. The name of the device comes from the MAC address.
 *
 * radio_on runs before a new key is made, after all erases, on the thread of the caller: the random
 * numbers of the chip are good only with the radio (ADR-0008 item 2). When it is NULL or does not
 * give 0, there is no new identity: -ENOTSUP. The work runs on `stack`, which is free and cleared
 * after the call. flash NULL: -EIO. 0 or a negative errno.
 */
struct identity_start {
	const struct cfg_flash *flash;
	uint8_t mac[6];
	int (*radio_on)(void);
};
int identity_load(const struct identity_start *from, k_thread_stack_t *stack, size_t stack_size);

/*
 * A new push token (SYS-004, SW-027). It is saved in the settings and goes before the one that was
 * made with the key. 0, -EIO, or as cfg_service_set; then the old one stays. The thread of the
 * server only.
 */
int identity_new_token(void);

/* One line with the setup network and its passphrase on the console, for the label. */
void identity_print_label(void);

/* After identity_load gave 0. The caller must not write the token or the passphrase to the log. */
const struct identity_public *identity_get(void);

#if defined(CONFIG_ZTEST)
/* The buffer that had the key: the test looks if it is clear. */
const uint8_t *identity_test_slot(void);
#endif

#endif /* LUMNAL_IDENTITY_H */
