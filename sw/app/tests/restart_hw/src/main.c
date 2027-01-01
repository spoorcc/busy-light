/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-391, TC-395 (SYS-041, SW-035; plan 39 sections 4.7 and 4.11): the two values that survive a
 * restart. That the RAM of the chip keeps them is a test on the board.
 */
#include <setjmp.h>

#include <zephyr/sys/reboot.h>
#include <zephyr/ztest.h>

#include "restart_hw.h"

static jmp_buf back;
static int type;

FUNC_NORETURN void sys_reboot(int t)
{
	type = t;
	longjmp(back, 1);
}

ZTEST(restart_hw, test_a_restart)
{
	type = -1;
	if (setjmp(back) == 0) {
		restart_hw_now();
	}
	zassert_equal(type, SYS_REBOOT_WARM);
}

ZTEST(restart_hw, test_the_values)
{
	zassert_equal(restart_hw_reset(), RESET_NONE, "a power-on");
	zassert_equal(restart_hw_pause_s(), 0U);
	restart_hw_set_reset(RESET_SETUP);
	zassert_equal(restart_hw_reset(), RESET_SETUP);
	restart_hw_set_reset(RESET_FACTORY);
	zassert_equal(restart_hw_reset(), RESET_FACTORY);
	zassert_equal(restart_hw_pause_s(), 0U, "the two do not mix");
	restart_hw_set_pause_s(3600U);
	zassert_equal(restart_hw_pause_s(), 3600U);
	zassert_equal(restart_hw_reset(), RESET_FACTORY);
	restart_hw_set_reset((enum reset_kind)6);
	zassert_equal(restart_hw_reset(), RESET_NONE);
	restart_hw_set_reset(RESET_NONE);
	zassert_equal(restart_hw_reset(), RESET_NONE);
	restart_hw_set_pause_s(0U);
	zassert_equal(restart_hw_pause_s(), 0U);
}

/* SW-045 (3) */
ZTEST(restart_hw, test_the_weak_source)
{
	zassert_false(restart_hw_weak_source(), "a power-on");
	restart_hw_set_weak_source(true);
	zassert_true(restart_hw_weak_source());
	restart_hw_set_pause_s(0U);
	restart_hw_set_reset(RESET_NONE);
	zassert_true(restart_hw_weak_source(), "the three do not mix");
	restart_hw_set_weak_source(false);
	zassert_false(restart_hw_weak_source());
}

ZTEST_SUITE(restart_hw, NULL, NULL, NULL, NULL, NULL);
