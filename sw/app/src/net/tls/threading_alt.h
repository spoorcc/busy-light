/* SPDX-License-Identifier: Apache-2.0 */
/* The locks of the TLS library are those of Zephyr. The library chose the names of this file and of
 * its types. See tls_lock.c. */
#ifndef THREADING_ALT_H
#define THREADING_ALT_H

#include <zephyr/kernel.h>

typedef struct k_mutex mbedtls_platform_mutex_t;
typedef struct k_condvar mbedtls_platform_condition_variable_t;

#endif /* THREADING_ALT_H */
