/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-399 step 3 (SW-037, SW-010): a stack overflow 25 s after the start of a complete image, or a
 * thread that never stops.
 */
#include <zephyr/kernel.h>

static __noinline int jump(void)
{
	volatile char b[1600];

	b[1] = 7;
	return b[1];
}

static void run(void *a, void *b, void *c)
{
	ARG_UNUSED(a);
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	k_msleep(25000);
	if (IS_ENABLED(CONFIG_LUMNAL_TEST_HANG)) {
		printk("hang now\n");
		for (;;) { /* no other thread runs, and interrupts are on */
		}
	}
	printk("overflow now\n");
	printk("overflow missed: %d\n", jump());
}
K_THREAD_DEFINE(overflow, 1024, run, NULL, NULL, NULL, K_PRIO_COOP(0), 0, 0);
