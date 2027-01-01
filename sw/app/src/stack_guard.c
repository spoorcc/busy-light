/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Stack guard of the ESP32-C3 and the ESP32-C6 (SW-037, ADR-0050). The debug assist unit of the chip compares the
 * stack pointer with a limit at each clock, and gives an interrupt below it. Zephyr calls the
 * functions with "custom_stack_guard" in their name at each change of the stack
 * (CONFIG_CUSTOM_STACK_GUARD). After a hit the device stops, and the watchdog restarts it (SW-010).
 *
 * The interrupt line reacts to the edge: the CPU keeps a hit that comes while interrupts are off.
 * Code before the start of this file (the drivers of Zephyr) runs without this guard.
 */
#include <zephyr/drivers/interrupt_controller/intc_esp32.h>
#include <zephyr/init.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include <esp_attr.h>
#include <esp_cpu.h>
#include <kernel_arch_func.h>
#include <kernel_internal.h>
#include <soc/assist_debug_reg.h>
#include <soc/interrupts.h>
#if defined(CONFIG_SOC_SERIES_ESP32C6)
#include <soc/pcr_reg.h>
#else
#include <soc/system_reg.h>
#endif

LOG_MODULE_REGISTER(stack_guard);

#define BELOW ASSIST_DEBUG_CORE_0_SP_SPILL_MIN_ENA
#define SAVED_SP 16 /* isr.S puts the stack pointer of the thread here, below the top */
#define NO_LIMIT UINT32_MAX
#define ALL_CAUSES UINT32_MAX

static bool on;
static intr_handle_t line;

void z_riscv_custom_stack_guard_init(void) { /* too early for the interrupt: see start() */ }

/* In RAM, as the interrupt entry that calls it: the flash can be busy. */
void IRAM_ATTR z_riscv_custom_stack_guard_disable(void)
{
	if (on) {
		REG_WRITE(ASSIST_DEBUG_CORE_0_INTR_ENA_REG, 0U);
	}
}

void IRAM_ATTR z_riscv_custom_stack_guard_enable(struct k_thread *thread)
{
	uintptr_t low;

	if (!on) {
		return;
	}
	if (arch_is_in_isr()) {
		low = (uintptr_t)K_KERNEL_STACK_BUFFER(z_interrupt_stacks[0]);
	} else if ((thread->base.thread_state & _THREAD_DUMMY) != 0U) {
		return; /* it has no stack of its own */
	} else {
		low = thread->stack_info.start;
	}
	REG_WRITE(ASSIST_DEBUG_CORE_0_SP_MIN_REG, (uint32_t)low);
	REG_WRITE(ASSIST_DEBUG_CORE_0_INTR_ENA_REG, BELOW);
}

/* The guard gives an interrupt and no exception. */
bool z_riscv_custom_stack_guard_is_fault(struct arch_esf *esf)
{
	ARG_UNUSED(esf);
	return false;
}

static void IRAM_ATTR hit(void *arg)
{
	struct arch_esf *esf = *(struct arch_esf **)(_kernel.cpus[0].irq_stack - SAVED_SP);

	ARG_UNUSED(arg);
	/* the report of the error needs a stack also */
	on = false;
	REG_WRITE(ASSIST_DEBUG_CORE_0_INTR_ENA_REG, 0U);
	REG_WRITE(ASSIST_DEBUG_CORE_0_INTR_CLR_REG, BELOW);
	esp_cpu_intr_edge_ack(esp_intr_get_intno(line));
	printk("stack guard: limit passed at %08x\n",
	       (unsigned int)REG_READ(ASSIST_DEBUG_CORE_0_SP_PC_REG));
	z_riscv_fatal_error(K_ERR_STACK_CHK_FAIL, esf);
}

/* The unit has no clock after a reset of the chip. */
static void clock_on(void)
{
#if defined(CONFIG_SOC_SERIES_ESP32C6)
	REG_SET_BIT(PCR_ASSIST_CONF_REG, PCR_ASSIST_CLK_EN);
	REG_CLR_BIT(PCR_ASSIST_CONF_REG, PCR_ASSIST_RST_EN);
#else
	REG_SET_BIT(SYSTEM_CPU_PERI_CLK_EN_REG, SYSTEM_CLK_EN_ASSIST_DEBUG);
	REG_CLR_BIT(SYSTEM_CPU_PERI_RST_EN_REG, SYSTEM_RST_EN_ASSIST_DEBUG);
#endif
}

static int start(void)
{
	unsigned int key;
	int rc;

	clock_on();
	REG_WRITE(ASSIST_DEBUG_CORE_0_INTR_ENA_REG, 0U);
	REG_WRITE(ASSIST_DEBUG_CORE_0_SP_MAX_REG, NO_LIMIT);
	REG_WRITE(ASSIST_DEBUG_CORE_0_INTR_CLR_REG, ALL_CAUSES);
	REG_WRITE(ASSIST_DEBUG_CORE_0_INTR_CLR_REG, 0U);
	REG_WRITE(ASSIST_DEBUG_CORE_0_INTR_RLS_REG, BELOW);
	rc = esp_intr_alloc(ETS_ASSIST_DEBUG_INTR_SOURCE,
			    ESP_INTR_FLAG_LEVEL3 | ESP_INTR_FLAG_IRAM | ESP_INTR_FLAG_EDGE, hit,
			    NULL, &line);
	if (rc != 0) {
		/* the light must still work; the software checks stay */
		LOG_ERR("no stack guard: %d", rc);
		return rc;
	}
	key = irq_lock();
	on = true;
	z_riscv_custom_stack_guard_enable(k_current_get());
	irq_unlock(key);
	LOG_INF("stack guard on");
	return 0;
}

SYS_INIT(start, APPLICATION, 0);
