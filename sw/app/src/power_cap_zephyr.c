/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Zephyr adapter of the power cap application (ADR-0040, plan 30). It fills struct platform_port
 * with the GPIO pins, their interrupts, the hardware seam (power_cap_hw.h), the kernel clock and
 * the log. The logic is in app/power_cap_app.c, power_cap.c and led_out.c. Requirements SW-005 to
 * SW-011 (plan 13 S2).
 */
#include "power_cap_zephyr.h"

#include <errno.h>

#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "app/power_cap_app.h"
#include "power_cap_hw.h"
#include "ports/platform_port.h"

LOG_MODULE_REGISTER(power_cap_zephyr, LOG_LEVEL_INF);

/* The pins are properties of the lumnal_pins node (binding lumnal,pins; the overlays). */
#define PINS DT_NODELABEL(lumnal_pins)
static const struct gpio_dt_spec pin_cc = GPIO_DT_SPEC_GET(PINS, cc_ok_1a5_gpios);
static const struct gpio_dt_spec pin_supply = GPIO_DT_SPEC_GET(PINS, supply_ok_gpios);
static const struct gpio_dt_spec pin_unused[] = {
	GPIO_DT_SPEC_GET_BY_IDX(PINS, unused_io_gpios, 0),
	GPIO_DT_SPEC_GET_BY_IDX(PINS, unused_io_gpios, 1),
	GPIO_DT_SPEC_GET_BY_IDX(PINS, unused_io_gpios, 2),
};
static const struct gpio_dt_spec pin_fault = GPIO_DT_SPEC_GET(PINS, fault_n_gpios);

static struct power_cap_app app;
static platform_edge_fn edge_fn;
static void *edge_ctx;
static struct gpio_callback cb_supply;
static struct gpio_callback cb_fault;
static struct gpio_callback cb_cc;

/* ---- interrupts: forward the edge to the application, which only latches (SW-009) ---- */

static void supply_isr(const struct device *port, struct gpio_callback *cb, gpio_port_pins_t pins)
{
	ARG_UNUSED(port);
	ARG_UNUSED(cb);
	ARG_UNUSED(pins);
	if (edge_fn != NULL) {
		edge_fn(edge_ctx, POWER_EDGE_SUPPLY_OK_FALL);
	}
}

static void cc_isr(const struct device *port, struct gpio_callback *cb, gpio_port_pins_t pins)
{
	ARG_UNUSED(port);
	ARG_UNUSED(cb);
	ARG_UNUSED(pins);
	if (edge_fn != NULL) {
		edge_fn(edge_ctx, POWER_EDGE_CC_LEAVES_HIGH);
	}
}

static int install_edge(const struct gpio_dt_spec *pin, struct gpio_callback *cb,
			gpio_callback_handler_t handler)
{
	int rc;

	gpio_init_callback(cb, handler, BIT(pin->pin));
	rc = gpio_add_callback(pin->port, cb);
	if (rc != 0) {
		return rc;
	}
	return gpio_pin_interrupt_configure_dt(pin, GPIO_INT_EDGE_FALLING);
}

/* A second start must not keep the callbacks of the first: a GPIO driver may call every callback of
 * a pin when the pin is configured (the native_sim emulator does), and a call from an old
 * registration would latch an edge that never happened. The first start finds nothing to remove. */
static void remove_edges(void)
{
	(void)gpio_pin_interrupt_configure_dt(&pin_supply, GPIO_INT_DISABLE);
	(void)gpio_pin_interrupt_configure_dt(&pin_fault, GPIO_INT_DISABLE);
	(void)gpio_pin_interrupt_configure_dt(&pin_cc, GPIO_INT_DISABLE);
	/* gpio_manage_callback asserts on a callback that gpio_init_callback has not set up */
	if (cb_supply.handler != NULL) {
		(void)gpio_remove_callback(pin_supply.port, &cb_supply);
	}
	if (cb_fault.handler != NULL) {
		(void)gpio_remove_callback(pin_fault.port, &cb_fault);
	}
	if (cb_cc.handler != NULL) {
		(void)gpio_remove_callback(pin_cc.port, &cb_cc);
	}
}

/* SW-009: GPIO0, GPIO6 and GPIO10 are inputs only, GPIO0 without any pull, never outputs; the three
 * unused pins are inputs with the internal pull-down. */
struct pin_setup {
	const struct gpio_dt_spec *pin;
	gpio_flags_t flags;
};

static int configure_inputs(void)
{
	const struct pin_setup setup[] = {
		{&pin_cc, GPIO_INPUT},
		{&pin_supply, GPIO_INPUT},
		{&pin_fault, GPIO_INPUT},
		{&pin_unused[0], GPIO_INPUT | GPIO_PULL_DOWN},
		{&pin_unused[1], GPIO_INPUT | GPIO_PULL_DOWN},
		{&pin_unused[2], GPIO_INPUT | GPIO_PULL_DOWN},
	};

	for (size_t i = 0U; i < ARRAY_SIZE(setup); i++) {
		int rc = -ENODEV;

		if (gpio_is_ready_dt(setup[i].pin)) {
			rc = gpio_pin_configure_dt(setup[i].pin, setup[i].flags);
		}
		if (rc != 0) {
			return rc;
		}
	}
	return 0;
}

/* GATE_OK_RB of the requirements: the hold-off is over AND the load switch reports no fault
 * (ADR-0036). A failed read is low. */
static bool supply_good(void)
{
	return (gpio_pin_get_dt(&pin_supply) > 0) && (gpio_pin_get_dt(&pin_fault) > 0);
}

/* ---- struct platform_port of the target ---- */

static int p_configure_inputs(void *user)
{
	ARG_UNUSED(user);
	return configure_inputs();
}

static bool p_read_input(void *user, enum platform_input input)
{
	ARG_UNUSED(user);
	if (input == PLATFORM_INPUT_CC_HIGH) {
		return gpio_pin_get_dt(&pin_cc) > 0;
	}
	return supply_good();
}

static void p_disarm_edges(void *user)
{
	ARG_UNUSED(user);
	remove_edges();
}

static int p_arm_edges(void *user, platform_edge_fn on_edge, void *ctx)
{
	int rc;

	ARG_UNUSED(user);
	edge_fn = on_edge;
	edge_ctx = ctx;
	rc = install_edge(&pin_supply, &cb_supply, supply_isr);
	if (rc == 0) {
		rc = install_edge(&pin_fault, &cb_fault, supply_isr);
	}
	if (rc == 0) {
		rc = install_edge(&pin_cc, &cb_cc, cc_isr);
	}
	return rc;
}

static enum power_reset_cause p_reset_cause(void *user)
{
	ARG_UNUSED(user);
	return power_cap_hw_reset_cause();
}

static void p_store_read(void *user, struct power_cap_store *out)
{
	ARG_UNUSED(user);
	power_cap_hw_store_read(out);
}

static void p_store_write(void *user, const struct power_cap_store *s)
{
	ARG_UNUSED(user);
	power_cap_hw_store_write(s);
}

static int p_wdt_start(void *user)
{
	ARG_UNUSED(user);
	return power_cap_hw_wdt_start();
}

static void p_wdt_feed(void *user)
{
	ARG_UNUSED(user);
	power_cap_hw_wdt_feed();
}

static uint32_t p_now_ms(void *user)
{
	ARG_UNUSED(user);
	return k_uptime_get_32();
}

static void p_event(void *user, enum platform_event ev, uint32_t a, uint32_t b)
{
	ARG_UNUSED(user);
	switch (ev) {
	case PLATFORM_EVENT_STARTED:
		LOG_INF("power cap started: reset cause %d, locked %d", (int)a, (int)b);
		break;
	case PLATFORM_EVENT_CAP_CHANGED:
		LOG_INF("cap level %d, LED budget %u uA", (int)a, (unsigned int)b);
		break;
	case PLATFORM_EVENT_LOCKED:
		LOG_WRN("power cap locked at DEFAULT until the next power-up (SW-007)");
		break;
	case PLATFORM_EVENT_WDT_START_FAILED:
		LOG_ERR("watchdog start failed: %d", (int)a);
		break;
	}
}

static const struct platform_port zephyr_port = {
	.user = NULL,
	.configure_inputs = p_configure_inputs,
	.read_input = p_read_input,
	.disarm_edges = p_disarm_edges,
	.arm_edges = p_arm_edges,
	.reset_cause = p_reset_cause,
	.store_read = p_store_read,
	.store_write = p_store_write,
	.wdt_start = p_wdt_start,
	.wdt_feed = p_wdt_feed,
	.now_ms = p_now_ms,
	.event = p_event,
};

/* ---- entry points (power_cap_zephyr.h) ---- */

int power_cap_zephyr_init(const struct power_cap_config *cfg, const struct led_out_config *lcfg)
{
	return power_cap_app_init(&app, &zephyr_port, cfg, lcfg);
}

void power_cap_zephyr_pass(void)
{
	power_cap_app_pass(&app);
}

/* GCOVR_EXCL_START: the loop never returns, so no host test can run it; the pass inside it is
 * tested (power_cap_zephyr suite) and the loop itself is run by the native_sim app build. */
void power_cap_zephyr_run(void)
{
	for (;;) {
		power_cap_zephyr_pass();
		k_msleep(CONFIG_LUMNAL_LOOP_MS);
	}
}
/* GCOVR_EXCL_STOP */

struct led_out_ctx *power_cap_zephyr_led_out(void)
{
	return &app.lo;
}

const struct power_cap_ctx *power_cap_zephyr_ctx(void)
{
	return &app.pc;
}
