/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-381, TC-387 (SW-026, SW-028; RV-052): the TLS library locks what its threads share. Code takes
 * no time on the PC, so two threads never collide here. The test shows instead that each access
 * takes a lock, and that a lock stops another thread.
 */
#include <mbedtls/platform.h>
#include <mbedtls/threading.h>
#include <psa/crypto.h>
#include <zephyr/kernel.h>
#include <zephyr/ztest.h>

static uint32_t locks;

int __real_z_impl_k_mutex_lock(struct k_mutex *mutex, k_timeout_t timeout);
int __wrap_z_impl_k_mutex_lock(struct k_mutex *mutex, k_timeout_t timeout);
int __wrap_z_impl_k_mutex_lock(struct k_mutex *mutex, k_timeout_t timeout)
{
	locks++;
	return __real_z_impl_k_mutex_lock(mutex, timeout);
}

ZTEST(tls_lock, test_the_heap)
{
	void *block;

	locks = 0U;
	block = mbedtls_calloc(1U, 100U);
	zassert_not_null(block);
	zassert_true(locks > 0U, "no lock for the heap");
	locks = 0U;
	mbedtls_free(block);
	zassert_true(locks > 0U, "no lock for the heap");
}

ZTEST(tls_lock, test_the_keys)
{
	static const uint8_t bytes[32] = {1U};
	psa_key_attributes_t attributes = PSA_KEY_ATTRIBUTES_INIT;
	psa_key_id_t key = 0U;

	psa_set_key_type(&attributes, PSA_KEY_TYPE_HMAC);
	psa_set_key_algorithm(&attributes, PSA_ALG_HMAC(PSA_ALG_SHA_256));
	psa_set_key_usage_flags(&attributes, PSA_KEY_USAGE_SIGN_HASH);
	locks = 0U;
	zassert_equal(psa_import_key(&attributes, bytes, sizeof(bytes), &key), PSA_SUCCESS);
	zassert_true(locks > 0U, "no lock for the keys");
	zassert_equal(psa_destroy_key(key), PSA_SUCCESS);
}

static mbedtls_threading_mutex_t mutex;
static mbedtls_threading_condition_variable_t condition;
static uint32_t entered;
static K_THREAD_STACK_DEFINE(stack, 4096);
static struct k_thread thread;

static void enter(void *a, void *b, void *c)
{
	ARG_UNUSED(a);
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	(void)mbedtls_mutex_lock(&mutex);
	entered++;
	(void)mbedtls_condition_variable_signal(&condition);
	(void)mbedtls_condition_variable_broadcast(&condition);
	(void)mbedtls_mutex_unlock(&mutex);
}

ZTEST(tls_lock, test_another_thread_waits)
{
	mbedtls_mutex_init(&mutex);
	zassert_ok(mbedtls_condition_variable_init(&condition));
	zassert_ok(mbedtls_mutex_lock(&mutex));
	(void)k_thread_create(&thread, stack, K_THREAD_STACK_SIZEOF(stack), enter, NULL, NULL, NULL,
			      1, 0U, K_NO_WAIT);
	k_msleep(100);
	zassert_equal(entered, 0U);
	zassert_ok(mbedtls_condition_variable_wait(&condition, &mutex)); /* gives the mutex */
	zassert_equal(entered, 1U);
	zassert_ok(mbedtls_mutex_unlock(&mutex));
	zassert_ok(k_thread_join(&thread, K_SECONDS(1)));
	mbedtls_condition_variable_free(&condition);
	mbedtls_mutex_free(&mutex);
	zassert_not_equal(mbedtls_mutex_lock(&mutex), 0, "it is gone");
}

ZTEST_SUITE(tls_lock, NULL, NULL, NULL, NULL, NULL);
