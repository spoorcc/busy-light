/* SPDX-License-Identifier: Apache-2.0 */
/* Plan 40 test B3 (SYS-029, SW-042): one fault in a complete image, to see the way back. */
#include <errno.h>

#include <zephyr/init.h>
#include <zephyr/kernel.h>
#include <zephyr/net/socket.h>

#include "net/identity.h"
#include "power_cap_zephyr.h"
#include "supervision.h"

#define HTTPS_PORT 443

#if CONFIG_LUMNAL_FAULT_PADDING > 0
/* To the maximum size of a file: the longest swap. */
const uint8_t update_faults_padding[CONFIG_LUMNAL_FAULT_PADDING] = {
    [0 ... CONFIG_LUMNAL_FAULT_PADDING - 1] = 0x5a};

/* The linker drops what nobody reads. */
static int keep_padding(void)
{
	return (*(const volatile uint8_t *)update_faults_padding == 0x5a) ? 0 : -EIO;
}
SYS_INIT(keep_padding, APPLICATION, 0);
#endif

#if defined(CONFIG_LUMNAL_FAULT_EARLY) || defined(CONFIG_LUMNAL_FAULT_DRIVERS) ||                  \
    defined(CONFIG_LUMNAL_FAULT_MAIN)
static int hang(void)
{
	printk("fault: hang\n");
	for (;;) {
	}
	return 0;
}
#if defined(CONFIG_LUMNAL_FAULT_EARLY)
SYS_INIT(hang, PRE_KERNEL_1, 0);
#elif defined(CONFIG_LUMNAL_FAULT_DRIVERS)
SYS_INIT(hang, POST_KERNEL, 99);
#else
SYS_INIT(hang, APPLICATION, 99);
#endif
#endif

#if defined(CONFIG_LUMNAL_FAULT_HANG)
/* The system work queue has a higher priority than the main loop: no thread of ours runs again. */
static void hang_later(struct k_work *work)
{
	ARG_UNUSED(work);
	printk("fault: hang at %u ms\n", k_uptime_get_32());
	for (;;) {
	}
}
static K_WORK_DELAYABLE_DEFINE(later, hang_later);

static int plan_hang(void)
{
	(void)k_work_schedule(&later, K_TIMEOUT_ABS_MS(CONFIG_LUMNAL_FAULT_HANG_MS));
	return 0;
}
SYS_INIT(plan_hang, APPLICATION, 99);
#endif

#if defined(CONFIG_LUMNAL_FAULT_NOT_HEALTHY)
bool __wrap_supervision_healthy(uint32_t now_ms, uint32_t max_ms)
{
	ARG_UNUSED(now_ms);
	ARG_UNUSED(max_ms);
	return false;
}
#endif

#if defined(CONFIG_LUMNAL_FAULT_INIT)
int __wrap_power_cap_zephyr_init(const struct power_cap_config *cfg,
				 const struct led_out_config *lcfg)
{
	ARG_UNUSED(cfg);
	ARG_UNUSED(lcfg);
	return -EIO;
}
#endif

#if defined(CONFIG_LUMNAL_FAULT_PORT)
int __real_z_impl_zsock_bind(int sock, const struct net_sockaddr *addr, net_socklen_t len);
int __wrap_z_impl_zsock_bind(int sock, const struct net_sockaddr *addr, net_socklen_t len)
{
	if (net_sin(addr)->sin_port == net_htons(HTTPS_PORT)) {
		errno = EADDRINUSE;
		return -1;
	}
	return __real_z_impl_zsock_bind(sock, addr, len);
}
#endif

#if defined(CONFIG_LUMNAL_FAULT_IDENTITY)
int __real_identity_load(const struct identity_start *from, k_thread_stack_t *stack, size_t size);
int __wrap_identity_load(const struct identity_start *from, k_thread_stack_t *stack, size_t size)
{
	(void)__real_identity_load(from, stack, size);
	return -EIO;
}
#endif
