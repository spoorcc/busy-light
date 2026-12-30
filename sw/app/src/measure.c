/* SPDX-License-Identifier: Apache-2.0 */
#include "measure.h"

#include <mbedtls/memory_buffer_alloc.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/mem_stats.h>
#include <zephyr/sys/printk.h>
#include <zephyr/sys/sys_heap.h>

#if defined(CONFIG_NET_ARP)
#include <arp.h> /* of Zephyr, not public */
#include <zephyr/net/net_context.h>
#include <zephyr/net/net_pkt.h>
#endif

#define EACH_MS 10000

extern struct k_heap _system_heap;

void measure_read(struct measure *to)
{
	struct sys_memory_stats s = {0};
	size_t used = 0U;
	size_t blocks = 0U;

	(void)sys_heap_runtime_stats_get(&_system_heap.heap, &s);
	/* It does not count the bytes that the heap needs for itself. */
	to->system_size = s.free_bytes + s.allocated_bytes;
	to->system_lowest = to->system_size - MIN(s.max_allocated_bytes, to->system_size);
	mbedtls_memory_buffer_alloc_max_get(&used, &blocks);
	to->tls_size = CONFIG_MBEDTLS_HEAP_SIZE;
	to->tls_lowest = to->tls_size - MIN(used, to->tls_size);
	to->system_free = s.free_bytes;
	mbedtls_memory_buffer_alloc_cur_get(&used, &blocks);
	to->tls_free = to->tls_size - MIN(used, to->tls_size);
}

#if defined(CONFIG_NET_ARP)
static void print_neighbour(struct arp_entry *entry, void *user)
{
	ARG_UNUSED(user);
	printk(" .%u", (unsigned int)entry->ip.s4_addr[3]);
}

static void count_context(struct net_context *context, void *user)
{
	ARG_UNUSED(context);
	(*(unsigned int *)user)++;
}

void measure_net_read(struct measure_net *to)
{
	struct k_mem_slab *rx;
	struct k_mem_slab *tx;
	struct net_buf_pool *rx_data;
	struct net_buf_pool *tx_data;

	net_pkt_get_info(&rx, &tx, &rx_data, &tx_data);
	to->rx_free = k_mem_slab_num_free_get(rx);
	to->tx_free = k_mem_slab_num_free_get(tx);
	to->connections = 0U;
	net_context_foreach(count_context, &to->connections);
}

/* On 2026-12-30 a board did not answer after an hour, without a line in the log. */
static void print_net(void)
{
	struct measure_net m;

	measure_net_read(&m);
	printk("measure: packets free: rx %u of %u, tx %u of %u, connections %u, neighbours:",
	       m.rx_free, (unsigned int)CONFIG_NET_PKT_RX_COUNT, m.tx_free,
	       (unsigned int)CONFIG_NET_PKT_TX_COUNT, m.connections);
	(void)net_arp_foreach(print_neighbour, NULL);
	printk("\n");
}
#endif

static void measure_run(void *a, void *b, void *c)
{
	ARG_UNUSED(a);
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	for (;;) {
		struct measure m;

		measure_read(&m);
		printk("measure: %u s, lowest free: system %u of %u, tls %u of %u\n",
		       (unsigned int)(k_uptime_get() / MSEC_PER_SEC), (unsigned int)m.system_lowest,
		       (unsigned int)m.system_size, (unsigned int)m.tls_lowest,
		       (unsigned int)m.tls_size);
		printk("measure: free now: system %u, tls %u\n", (unsigned int)m.system_free,
		       (unsigned int)m.tls_free);
#if defined(CONFIG_NET_ARP)
		print_net();
#endif
		k_msleep(EACH_MS);
	}
}

K_THREAD_DEFINE(measure, 1536, measure_run, NULL, NULL, NULL, K_LOWEST_APPLICATION_THREAD_PRIO, 0,
		0);
