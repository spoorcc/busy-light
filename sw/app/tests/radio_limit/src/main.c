/* SPDX-License-Identifier: Apache-2.0 */
/* TC-407, row U5 of plan 41 (SW-045): the order of the calls, each fault, and the next try. */
#include <errno.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "wifi/radio_limit.h"

enum { STOP, NO_11B, START, SET, GET, CALLS };
#define FULL_POWER 80

static struct {
	char order[64]; /* one letter for each call */
	int rc[CALLS];
	uint32_t skip[CALLS]; /* so many good calls before rc */
	int8_t power;
	bool runs;
	bool deaf; /* set_power has no effect */
} chip;
static struct radio_limit l;

static int call(int which)
{
	size_t n = strlen(chip.order);

	zassert_true(n < (sizeof(chip.order) - 1U));
	chip.order[n] = "xbsPg"[which];
	if (chip.skip[which] > 0U) {
		chip.skip[which]--;
		return 0;
	}
	return chip.rc[which];
}

static int stop(void)
{
	int rc = call(STOP);

	chip.runs = chip.runs && (rc != 0);
	return rc;
}

static int no_11b(void)
{
	zassert_false(chip.runs, "only while it is stopped");
	return call(NO_11B);
}

static int start(void)
{
	int rc = call(START);

	chip.runs = rc == 0;
	chip.power = FULL_POWER;
	return rc;
}

static int set_power(int8_t power)
{
	int rc = call(SET);

	if ((rc == 0) && !chip.deaf) {
		chip.power = power;
	}
	return rc;
}

static int get_power(int8_t *power)
{
	int rc = call(GET);

	*power = chip.power;
	return chip.runs ? rc : -ESHUTDOWN;
}

static const struct radio_limit_calls calls = {stop, no_11b, start, set_power, get_power};

static void expect(const char *order)
{
	zassert_str_equal(chip.order, order);
	(void)memset(chip.order, 0, sizeof(chip.order));
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	(void)memset(&chip, 0, sizeof(chip));
	l = (struct radio_limit){.calls = &calls};
}

ZTEST(radio_limit, test_the_order_of_the_calls)
{
	chip.runs = true; /* after the start of the driver */
	zassert_ok(radio_limit_begin(&l, 0U));
	expect("xbsPg");
	zassert_equal(chip.power, 72);
	zassert_ok(radio_limit_begin(&l, 10U));
	zassert_ok(radio_limit_look(&l, 20U));
	expect("gg");
	zassert_ok(radio_limit_stop(&l));
	zassert_ok(radio_limit_look(&l, 30U));
	expect("x");
	zassert_ok(radio_limit_begin(&l, 40U));
	expect("xbsPg");
	/* the driver stops it: this is no fault */
	chip.runs = false;
	zassert_ok(radio_limit_look(&l, 50U));
	expect("g");
	zassert_false(l.failed);
	zassert_ok(radio_limit_begin(&l, 60U));
	expect("xbsPg");
	chip.runs = false;
	zassert_ok(radio_limit_begin(&l, 70U));
	expect("gxbsPg");
}

ZTEST(radio_limit, test_the_full_mode_does_nothing)
{
	l.full = true;
	zassert_ok(radio_limit_begin(&l, 0U));
	zassert_ok(radio_limit_look(&l, 0U));
	expect("");
	zassert_ok(radio_limit_stop(&l));
	expect("x");
}

ZTEST(radio_limit, test_the_driver_raised_the_power)
{
	zassert_ok(radio_limit_begin(&l, 0U));
	expect("xbsPg");
	chip.power = FULL_POWER;
	zassert_ok(radio_limit_look(&l, 1U));
	expect("gPg");
	zassert_equal(chip.power, 72);
	chip.power = 73;
	chip.deaf = true;
	zassert_equal(radio_limit_look(&l, 2U), -EIO);
	expect("gPgx");
	zassert_false(chip.runs);
	zassert_false(l.stuck);
}

ZTEST(radio_limit, test_each_call_fails)
{
	static const char *const order[] = {"xx", "xbx", "xbsx", "xbsPx", "xbsPgx"};

	for (int i = STOP; i < CALLS; i++) {
		before(NULL);
		chip.rc[i] = -EIO;
		zassert_equal(radio_limit_begin(&l, 100U), -EIO, "%d", i);
		expect(order[i]);
		zassert_equal(l.stuck, i == STOP);
		zassert_equal(radio_limit_begin(&l, 100U + RADIO_LIMIT_AGAIN_MS - 1U), -EBUSY);
		zassert_ok(radio_limit_look(&l, 200U));
		expect("");
		chip.rc[i] = 0;
		zassert_ok(radio_limit_begin(&l, 100U + RADIO_LIMIT_AGAIN_MS));
		zassert_false(l.stuck);
		zassert_true(chip.runs);
		zassert_equal(chip.power, 72);
	}
}

ZTEST(radio_limit, test_a_fault_while_it_runs)
{
	zassert_ok(radio_limit_begin(&l, 0U));
	chip.rc[GET] = -EIO;
	zassert_equal(radio_limit_begin(&l, 1U), -EIO);
	expect("xbsPggx");
	before(NULL);
	zassert_ok(radio_limit_begin(&l, 0U));
	chip.power = FULL_POWER;
	chip.rc[SET] = -EIO;
	zassert_equal(radio_limit_look(&l, 1U), -EIO);
	expect("xbsPggPx");
	zassert_equal(radio_limit_begin(&l, 2U), -EBUSY);
	radio_limit_try_now(&l);
	chip.rc[SET] = 0;
	zassert_ok(radio_limit_begin(&l, 3U));
}

/* The LEDs are dark while it is stuck, so the stop is tried again without a request. */
ZTEST(radio_limit, test_it_does_not_stop)
{
	chip.rc[GET] = -EIO;
	chip.rc[STOP] = -EIO;
	chip.skip[STOP] = 1U;
	zassert_equal(radio_limit_begin(&l, 0U), -EIO);
	zassert_true(l.stuck);
	expect("xbsPgx");
	zassert_ok(radio_limit_look(&l, RADIO_LIMIT_AGAIN_MS - 1U));
	expect("");
	zassert_ok(radio_limit_look(&l, RADIO_LIMIT_AGAIN_MS));
	expect("x");
	zassert_true(l.stuck);
	zassert_equal(radio_limit_stop(&l), -EIO);
	expect("x");
	zassert_true(l.stuck);
	chip.rc[STOP] = 0;
	zassert_ok(radio_limit_look(&l, 2U * RADIO_LIMIT_AGAIN_MS));
	expect("x");
	zassert_false(l.stuck);
	l.stuck = true;
	zassert_ok(radio_limit_stop(&l));
	zassert_false(l.stuck);
}

ZTEST_SUITE(radio_limit, NULL, NULL, before, NULL, NULL);
