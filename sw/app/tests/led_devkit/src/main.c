/* SPDX-License-Identifier: Apache-2.0 */
/* The driver for the RGB LED of a development board (SW-011). A false LED takes the place of the
 * real one. */
#include <errno.h>

#include <zephyr/ztest.h>

#include "led_driver.h"
#include "led_driver_devkit.h"

static struct led_rgb seen;
static int calls;
static int answer;

int devkit_led_set(uint8_t r, uint8_t g, uint8_t b)
{
	seen = (struct led_rgb){r, g, b};
	calls++;
	return answer;
}

static void before(void *fixture)
{
	ARG_UNUSED(fixture);
	seen = (struct led_rgb){9U, 9U, 9U};
	calls = 0;
	answer = 0;
}

ZTEST(led_devkit, test_the_first_led_of_the_ring_dimmed)
{
	const struct led_rgb frame[2] = {{255U, 8U, 0U}, {1U, 2U, 3U}};

	led_driver_send(frame, 2U);
	zassert_equal(calls, 1);
	zassert_equal(seen.r, 32U);
	zassert_equal(seen.g, 1U);
	zassert_equal(seen.b, 0U);
}

ZTEST(led_devkit, test_a_weak_colour_stays_on_and_dark_is_dark)
{
	const struct led_rgb weak = {1U, 0U, 0U};
	const struct led_rgb dark = {0U, 0U, 0U};

	led_driver_send(&weak, 1U);
	zassert_equal(seen.r, 1U);
	led_driver_send(&dark, 1U);
	zassert_equal(seen.r, 0U);
}

ZTEST(led_devkit, test_no_led_and_a_fault)
{
	const struct led_rgb frame = {255U, 255U, 255U};

	led_driver_send(&frame, 0U);
	zassert_equal(calls, 0);
	answer = -EIO;
	led_driver_send(&frame, 1U);
	led_driver_send(&frame, 1U);
	zassert_equal(calls, 2, "it tries again");
}

ZTEST_SUITE(led_devkit, NULL, NULL, before, NULL, NULL);
