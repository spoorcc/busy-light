/* SPDX-License-Identifier: Apache-2.0 */
/* TC-102 (SW-002): the lowest free memory stays after the memory is free again. */
#include <mbedtls/platform.h>
#include <zephyr/kernel.h>
#include <zephyr/ztest.h>

#include "measure.h"

ZTEST(measure, test_the_lowest_value_stays)
{
	struct measure before;
	struct measure during;
	struct measure after;
	void *a;
	void *b;

	measure_read(&before);
	zassert_within(before.system_size, CONFIG_HEAP_MEM_POOL_SIZE, 512);
	zassert_equal(before.tls_size, 20000U);
	zassert_true(before.tls_lowest <= before.tls_size);
	a = k_malloc(before.system_lowest - 2000U);
	b = mbedtls_calloc(1, before.tls_lowest - 3000U);
	zassert_not_null(a);
	zassert_not_null(b);
	measure_read(&during);
	zassert_within(during.system_lowest, 2000U, 64);
	zassert_within(during.tls_lowest, 3000U, 200);
	k_free(a);
	mbedtls_free(b);
	measure_read(&after);
	zassert_within(after.system_lowest, during.system_lowest, 64); /* its own bytes change */
	zassert_equal(after.tls_lowest, during.tls_lowest);
	zassert_within(after.system_size, before.system_size, 64);
}

ZTEST_SUITE(measure, NULL, NULL, NULL, NULL, NULL);
