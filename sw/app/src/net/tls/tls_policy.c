/* SPDX-License-Identifier: Apache-2.0 */
/* See tls_policy.h. */
#include "tls_policy.h"

#include <zephyr/sys/atomic.h>

/* The state of a handshake is only in a header of the library itself. */
#define MBEDTLS_ALLOW_PRIVATE_ACCESS
#include <ssl_misc.h>

#if !defined(MBEDTLS_SSL_EXTENDED_MASTER_SECRET)
#error "SW-038: CONFIG_MBEDTLS_SSL_EXTENDED_MASTER_SECRET is off"
#endif

static atomic_t permitted;
static atomic_t refused;

void tls_policy_client(bool permit_old)
{
	(void)atomic_set(&permitted, permit_old ? 1 : 0);
	(void)atomic_set(&refused, 0);
}

bool tls_policy_client_refused(void) { return atomic_get(&refused) != 0; }

/* The linker sends each call to these (--wrap). TLS 1.3 does not use this function. */
int __real_mbedtls_ssl_derive_keys(mbedtls_ssl_context *ssl);
int __wrap_mbedtls_ssl_derive_keys(mbedtls_ssl_context *ssl);
int __wrap_mbedtls_ssl_derive_keys(mbedtls_ssl_context *ssl)
{
	if (ssl->handshake->extended_ms != MBEDTLS_SSL_EXTENDED_MS_ENABLED) {
		if (ssl->conf->endpoint != MBEDTLS_SSL_IS_CLIENT) {
			return MBEDTLS_ERR_SSL_HANDSHAKE_FAILURE;
		}
		if (atomic_get(&permitted) == 0) {
			(void)atomic_set(&refused, 1);
			return MBEDTLS_ERR_SSL_HANDSHAKE_FAILURE;
		}
	}
	return __real_mbedtls_ssl_derive_keys(ssl);
}
