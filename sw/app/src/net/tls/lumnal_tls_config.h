/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Added to the options of TF-PSA-Crypto (CONFIG_TF_PSA_CRYPTO_USER_CONFIG_FILE; SW-026, SW-028).
 * Zephyr has no option for the locks of the TLS library. Without them the workers of the push
 * receiver and the poll thread can break the heap and the key store of the library (RV-052).
 */
#ifndef LUMNAL_TLS_CONFIG_H
#define LUMNAL_TLS_CONFIG_H

#define MBEDTLS_THREADING_C
#define MBEDTLS_THREADING_ALT /* threading_alt.h and tls_lock.c */

#endif /* LUMNAL_TLS_CONFIG_H */
