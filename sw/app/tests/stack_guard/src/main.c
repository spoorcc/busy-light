/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-399 (SW-037): the limit for each kind of stack, and what a hit does, with false registers.
 * That the chip finds an overflow is a test on a board: sw/app/board_tests/stack_guard.
 */
#include <zephyr/init.h>
#include <zephyr/irq_offload.h>
#include <zephyr/ztest.h>

#include <kernel_arch_func.h>
#include <kernel_internal.h>
#include <soc/assist_debug_reg.h>
#include <soc/pcr_reg.h>
#include <soc/system_reg.h>
#include <zephyr/drivers/interrupt_controller/intc_esp32.h>

#define BELOW ASSIST_DEBUG_CORE_0_SP_SPILL_MIN_ENA
#define LINE 17

#if defined(CONFIG_SOC_SERIES_ESP32C6)
#define CLOCK_BIT PCR_ASSIST_CLK_EN
uint32_t fake_regs[REGS] = {[CLK] = PCR_ASSIST_RST_EN};
#else
#define CLOCK_BIT SYSTEM_CLK_EN_ASSIST_DEBUG
uint32_t fake_regs[REGS] = {[RST] = SYSTEM_RST_EN_ASSIST_DEBUG};
#endif
static void (*handler)(void *);
static int alloc_rc = -ENODEV; /* the first start, before the tests, fails */
static int flags, source, acked = -1;
static unsigned int reason;
static const struct arch_esf *frame;

extern const struct init_entry __init_APPLICATION_start[];
extern const struct init_entry __init_end[];

int esp_intr_alloc(int s, int f, void (*h)(void *), void *arg, intr_handle_t *handle)
{
	ARG_UNUSED(arg);
	source = s;
	flags = f;
	handler = h;
	*handle = &handler;
	return alloc_rc;
}

int esp_intr_get_intno(intr_handle_t handle) { return (handle == &handler) ? LINE : -1; }

void esp_cpu_intr_edge_ack(int intr) { acked = intr; }

void z_riscv_fatal_error(unsigned int r, const struct arch_esf *esf)
{
	reason = r;
	frame = esf;
}

/* The start function is static: run it again through the list of Zephyr. */
static int start_again(void) { return __init_APPLICATION_start[0].init_fn(); }

static void in_isr(const void *thread)
{
	z_riscv_custom_stack_guard_enable((struct k_thread *)thread);
}

ZTEST(stack_guard, test_1_no_interrupt_line)
{
	zassert_equal(source, 54, "the start ran before the tests");
	fake_regs[ENA] = 5U;
	z_riscv_custom_stack_guard_init();
	z_riscv_custom_stack_guard_enable(k_current_get());
	z_riscv_custom_stack_guard_disable();
	zassert_equal(fake_regs[ENA], 5U, "the guard touches nothing before it is on");
}

ZTEST(stack_guard, test_2_the_limits)
{
	static struct k_thread dummy;
	struct k_thread *me = k_current_get();
	uint32_t low = (uint32_t)me->stack_info.start;

	alloc_rc = 0;
	zassert_ok(start_again());
	zassert_equal(flags, ESP_INTR_FLAG_LEVEL3 | ESP_INTR_FLAG_IRAM | ESP_INTR_FLAG_EDGE);
	zassert_equal(fake_regs[CLK], CLOCK_BIT, "the clock runs, and no reset");
	zassert_equal(fake_regs[RST], 0U);
	zassert_equal(fake_regs[RLS], BELOW);
	zassert_equal(fake_regs[SP_MAX], UINT32_MAX);
	zassert_equal(fake_regs[SP_MIN], low, "the thread that starts the guard has it");
	zassert_equal(fake_regs[ENA], BELOW);

	z_riscv_custom_stack_guard_disable();
	zassert_equal(fake_regs[ENA], 0U);
	dummy.base.thread_state = _THREAD_DUMMY;
	z_riscv_custom_stack_guard_enable(&dummy);
	zassert_equal(fake_regs[ENA], 0U, "a dummy thread has no stack");

	irq_offload(in_isr, me);
	zassert_equal(fake_regs[SP_MIN],
		      (uint32_t)(uintptr_t)K_KERNEL_STACK_BUFFER(z_interrupt_stacks[0]));
	zassert_equal(fake_regs[ENA], BELOW);
	z_riscv_custom_stack_guard_enable(me);
	zassert_equal(fake_regs[SP_MIN], low);
	zassert_false(z_riscv_custom_stack_guard_is_fault(NULL));
}

ZTEST(stack_guard, test_3_a_hit)
{
	static void *stack[8];
	char *before = _kernel.cpus[0].irq_stack;

	stack[8 - 16 / sizeof(void *)] = &frame; /* the place where isr.S saves it */
	_kernel.cpus[0].irq_stack = (char *)&stack[8];
	handler(NULL);
	_kernel.cpus[0].irq_stack = before;
	zassert_equal(reason, K_ERR_STACK_CHK_FAIL);
	zassert_equal_ptr(frame, &frame);
	zassert_equal(acked, LINE);
	zassert_equal(fake_regs[CLR], BELOW);
	z_riscv_custom_stack_guard_enable(k_current_get());
	zassert_equal(fake_regs[ENA], 0U, "the report of the error runs without the guard");
}

ZTEST_SUITE(stack_guard, NULL, NULL, NULL, NULL, NULL);
