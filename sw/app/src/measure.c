/* SPDX-License-Identifier: Apache-2.0 */
#include "measure.h"

#include <mbedtls/memory_buffer_alloc.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/mem_stats.h>
#include <zephyr/sys/printk.h>
#include <zephyr/sys/sys_heap.h>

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
}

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
		k_msleep(EACH_MS);
	}
}

K_THREAD_DEFINE(measure, 1536, measure_run, NULL, NULL, NULL, K_LOWEST_APPLICATION_THREAD_PRIO, 0,
		0);
