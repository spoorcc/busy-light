/* SPDX-License-Identifier: Apache-2.0 */
/* TC-102 (SW-002): the lowest free memory stays after the memory is free again. */
#include <mbedtls/platform.h>
#include <zephyr/kernel.h>
#include <zephyr/ztest.h>

#include "measure.h"

#if defined(CONFIG_NET_ARP)
#include <zephyr/net/net_context.h>
#include <zephyr/net/net_pkt.h>
#endif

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
	zassert_within(before.system_free - during.system_free, before.system_lowest - 2000U, 64);
	zassert_within(before.tls_free - during.tls_free, before.tls_lowest - 3000U, 200);
	k_free(a);
	mbedtls_free(b);
	measure_read(&after);
	zassert_within(after.system_lowest, during.system_lowest, 64); /* its own bytes change */
	zassert_equal(after.tls_lowest, during.tls_lowest);
	zassert_within(after.system_size, before.system_size, 64);
	zassert_equal(after.system_free, before.system_free); /* free again: no leak */
	zassert_equal(after.tls_free, before.tls_free);
}

#if defined(CONFIG_NET_ARP)
ZTEST(measure, test_a_packet_that_stays_is_counted)
{
	struct measure_net before;
	struct measure_net during;
	struct measure_net after;
	struct net_context *context;
	struct net_pkt *tx;
	struct net_pkt *rx;

	measure_net_read(&before);
	zassert_equal(before.tx_free, CONFIG_NET_PKT_TX_COUNT);
	zassert_equal(before.rx_free, CONFIG_NET_PKT_RX_COUNT);
	tx = net_pkt_alloc(K_NO_WAIT);
	rx = net_pkt_rx_alloc(K_NO_WAIT);
	zassert_ok(net_context_get(NET_AF_INET, NET_SOCK_DGRAM, NET_IPPROTO_UDP, &context));
	zassert_not_null(tx);
	zassert_not_null(rx);
	measure_net_read(&during);
	zassert_equal(during.tx_free, before.tx_free - 1U);
	zassert_equal(during.rx_free, before.rx_free - 1U);
	zassert_equal(during.connections, before.connections + 1U);
	zassert_ok(net_context_put(context));
	net_pkt_unref(tx);
	net_pkt_unref(rx);
	measure_net_read(&after);
	zassert_equal(after.tx_free, before.tx_free);
	zassert_equal(after.rx_free, before.rx_free);
	zassert_equal(after.connections, before.connections);
}
#endif

ZTEST_SUITE(measure, NULL, NULL, NULL, NULL, NULL);
