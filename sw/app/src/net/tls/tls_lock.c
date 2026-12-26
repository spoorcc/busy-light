/* SPDX-License-Identifier: Apache-2.0 */
/* Gives the TLS library the locks of Zephyr (SW-026, SW-028; RV-052). See lumnal_tls_config.h. */
#include <mbedtls/threading.h>
#include <zephyr/init.h>
#include <zephyr/kernel.h>

#if !defined(MBEDTLS_THREADING_C)
#error "CONFIG_TF_PSA_CRYPTO_USER_CONFIG_FILE must be lumnal_tls_config.h"
#endif

static int mutex_init(struct k_mutex *mutex) { return k_mutex_init(mutex); }
static void mutex_destroy(struct k_mutex *mutex) { ARG_UNUSED(mutex); }
static int mutex_lock(struct k_mutex *mutex) { return k_mutex_lock(mutex, K_FOREVER); }
static int mutex_unlock(struct k_mutex *mutex) { return k_mutex_unlock(mutex); }

static int condition_init(struct k_condvar *c) { return k_condvar_init(c); }
static void condition_destroy(struct k_condvar *c) { ARG_UNUSED(c); }
static int condition_signal(struct k_condvar *c) { return k_condvar_signal(c); }
static int condition_wait(struct k_condvar *c, struct k_mutex *mutex)
{
	return k_condvar_wait(c, mutex, K_FOREVER);
}
static int condition_broadcast(struct k_condvar *c)
{
	(void)k_condvar_broadcast(c); /* the number of threads that it woke */
	return 0;
}

static int tls_lock_init(void)
{
	mbedtls_threading_set_alt(mutex_init, mutex_destroy, mutex_lock, mutex_unlock,
				  condition_init, condition_destroy, condition_signal,
				  condition_broadcast, condition_wait);
	return 0;
}

/* Before the library makes its heap, at POST_KERNEL. */
SYS_INIT(tls_lock_init, PRE_KERNEL_2, 0);
