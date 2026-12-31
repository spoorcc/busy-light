/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-399 (SW-037) on an ESP32-C3 board: each start does one case, and the device restarts for the
 * next one. A thread has 1 KB of stack, and the memory below it is free, so a missed overflow does
 * not stop the test. Each case must be found, except the first: it stays in its limits.
 */
#include <string.h>

#include <zephyr/fatal.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/reboot.h>

#include <esp_attr.h>

#define STACK 1024
#define MAGIC 0x5afe57acU

enum { IN_LIMITS, DEEP, DEEP_IRQ_OFF, DEEP_IN_ISR, JUMP, BUFFER, CASES };
static const char *const names[CASES] = {
    "in its limits",
    "deep calls",
    "deep calls, interrupts off",
    "deep calls in an interrupt",
    "jump over the marks",
    "end of a buffer",
};

/* a warm restart keeps them */
static RTC_NOINIT_ATTR uint32_t magic, now, good;

/* the last one is in use, and the others are the free memory below it */
static K_THREAD_STACK_ARRAY_DEFINE(stacks, 3, STACK);
static struct k_thread thread;
static volatile int isr_calls;

static __noinline int deep(int n)
{
	volatile char b[64];

	(void)memset((void *)b, n, sizeof(b));
	return (n > 0) ? deep(n - 1) + b[3] : 0;
}

/* Only the far end of the buffer is used: no mark of the software changes. */
static __noinline int jump(void)
{
	volatile char b[STACK + 600];

	b[1] = 7;
	return b[1];
}

static __noinline int copy(const char *from, size_t n)
{
	char b[16];

	(void)memcpy(b, from, n);
	__asm__ volatile("" : : "r"(b) : "memory"); /* or the compiler leaves the copy out */
	return b[0];
}

static void in_isr(struct k_timer *t)
{
	ARG_UNUSED(t);
	isr_calls = 1 + deep((now == DEEP_IN_ISR) ? 40 : 2);
}
static K_TIMER_DEFINE(timer, in_isr, NULL);

static FUNC_NORETURN void next(bool ok)
{
	printk("case %u, %s: %s\n", now, names[now], ok ? "good" : "BAD");
	good += ok ? 1U : 0U;
	now++;
	k_busy_wait(20000);
	sys_reboot(SYS_REBOOT_WARM);
	CODE_UNREACHABLE;
}

void k_sys_fatal_error_handler(unsigned int reason, const struct arch_esf *esf)
{
	ARG_UNUSED(esf);
	next(now != IN_LIMITS && reason == K_ERR_STACK_CHK_FAIL);
}

static void run(void *a, void *b, void *c)
{
	static char text[64];
	static volatile size_t length = 40;
	unsigned int key;

	ARG_UNUSED(a);
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	k_msleep(5);
	switch (now) {
	case DEEP:
		(void)deep(12);
		break;
	case DEEP_IRQ_OFF:
		key = irq_lock();
		(void)deep(12);
		irq_unlock(key);
		break;
	case JUMP:
		(void)jump();
		break;
	case BUFFER: /* with zeros: the mark must have another value */
		(void)copy(text, length);
		break;
	default:
		(void)deep(2);
		k_timer_start(&timer, K_MSEC(2), K_NO_WAIT);
		break;
	}
	k_msleep(20);
	next(now == IN_LIMITS && isr_calls > 0);
}

int main(void)
{
	if (magic != MAGIC || now > CASES) {
		magic = MAGIC;
		now = 0U;
		good = 0U;
	}
	if (now == CASES) {
		printk("stack guard test: %u of %u cases good\n", good, (unsigned int)CASES);
		magic = 0U;
		return 0;
	}
	(void)k_thread_create(&thread, stacks[2], STACK, run, NULL, NULL, NULL, 5, 0, K_NO_WAIT);
	return 0;
}
