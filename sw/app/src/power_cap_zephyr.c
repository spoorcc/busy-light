/* SPDX-License-Identifier: Apache-2.0 */
/* Zephyr glue, see power_cap_zephyr.h. Requirements SW-005 to SW-011 (plan 13 S2). */
#include "power_cap_zephyr.h"

#include <errno.h>

#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/atomic.h>

#include "power_cap_hw.h"
#include "restart_hw.h"

LOG_MODULE_REGISTER(power_cap_zephyr, LOG_LEVEL_INF);

/* The pins are properties of the lumnal_pins node (binding lumnal,pins; the overlays). */
#define PINS DT_NODELABEL(lumnal_pins)
static const struct gpio_dt_spec pin_cc = GPIO_DT_SPEC_GET(PINS, cc_ok_1a5_gpios);
static const struct gpio_dt_spec pin_supply = GPIO_DT_SPEC_GET(PINS, supply_ok_gpios);
#define UNUSED_PIN(node, prop, i) GPIO_DT_SPEC_GET_BY_IDX(node, prop, i),
static const struct gpio_dt_spec pin_unused[] = {
	DT_FOREACH_PROP_ELEM(PINS, unused_io_gpios, UNUSED_PIN)};
static const struct gpio_dt_spec pin_fault = GPIO_DT_SPEC_GET(PINS, fault_n_gpios);

static struct power_cap_ctx pc;
static struct led_out_ctx lo;
static struct led_rgb led_held[POWER_CAP_ZEPHYR_MAX_LED];
static struct led_rgb led_ref[POWER_CAP_ZEPHYR_MAX_LED];
static struct led_rgb led_out_buf[POWER_CAP_ZEPHYR_MAX_LED];
static struct gpio_callback cb_supply;
static struct gpio_callback cb_fault;
static struct gpio_callback cb_cc;
static bool lock_logged;
static bool watchdog_reset;
static void (*frame_hook)(void *user, uint32_t now_ms);
static void *frame_hook_user;
static atomic_t radio_stuck; /* written by the Wi-Fi thread */

/* ---- ops of power_cap ---- */

static void ops_store_save(void *user, const struct power_cap_store *s)
{
	ARG_UNUSED(user);
	power_cap_hw_store_write(s);
}

static void ops_cap_changed(void *user, enum power_level level, uint32_t budget_ua)
{
	ARG_UNUSED(user);
	LOG_INF("cap level %d, LED budget %u uA", (int)level, (unsigned int)budget_ua);
}

static void ops_wdt_feed(void *user)
{
	ARG_UNUSED(user);
	power_cap_hw_wdt_feed();
}

static uint32_t led_budget(void *user)
{
	ARG_UNUSED(user);
	return power_cap_budget_ua(&pc);
}

/* ---- interrupts: latch only (SW-009) ---- */

static void supply_isr(const struct device *port, struct gpio_callback *cb, gpio_port_pins_t pins)
{
	ARG_UNUSED(port);
	ARG_UNUSED(cb);
	ARG_UNUSED(pins);
	power_cap_on_edge(&pc, POWER_EDGE_SUPPLY_OK_FALL);
}

static void cc_isr(const struct device *port, struct gpio_callback *cb, gpio_port_pins_t pins)
{
	ARG_UNUSED(port);
	ARG_UNUSED(cb);
	ARG_UNUSED(pins);
	power_cap_on_edge(&pc, POWER_EDGE_CC_LEAVES_HIGH);
}

/* Each input is active while its state is the good one. The interrupt comes on the change to inactive:
 * a fall of HOLD_OK and FAULT_N, a rise of the active-low CC_OK_1A5 (HW-021). */
static int install_edge(const struct gpio_dt_spec *pin, struct gpio_callback *cb,
			gpio_callback_handler_t handler)
{
	int rc;

	gpio_init_callback(cb, handler, BIT(pin->pin));
	rc = gpio_add_callback(pin->port, cb);
	if (rc != 0) {
		return rc;
	}
	return gpio_pin_interrupt_configure_dt(pin, GPIO_INT_EDGE_TO_INACTIVE);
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

static int configure(const struct gpio_dt_spec *pin, gpio_flags_t flags)
{
	return gpio_is_ready_dt(pin) ? gpio_pin_configure_dt(pin, flags) : -ENODEV;
}

/* SW-009: the three inputs of the cap logic are inputs only, CC_OK_1A5 without any pull, never outputs;
 * the unused pins are inputs with the internal pull-down. */
static int configure_inputs(void)
{
	const struct gpio_dt_spec *const inputs[] = {&pin_cc, &pin_supply, &pin_fault};
	int rc = 0;

	for (size_t i = 0U; (rc == 0) && (i < ARRAY_SIZE(inputs)); i++) {
		rc = configure(inputs[i], GPIO_INPUT);
	}
	for (size_t i = 0U; (rc == 0) && (i < ARRAY_SIZE(pin_unused)); i++) {
		rc = configure(&pin_unused[i], GPIO_INPUT | GPIO_PULL_DOWN);
	}
	return rc;
}

/* GATE_OK_RB of the requirements: the hold-off is over AND the load switch reports no fault
 * (ADR-0036). A failed read is low. A fall of either line latches the edge. */
static bool supply_good(void)
{
	return (gpio_pin_get_dt(&pin_supply) > 0) && (gpio_pin_get_dt(&pin_fault) > 0);
}

int power_cap_zephyr_init(const struct power_cap_config *cfg, const struct led_out_config *lcfg)
{
	struct power_cap_ops ops = {.store_save = ops_store_save,
				    .cap_changed = ops_cap_changed,
				    .wdt_feed = ops_wdt_feed,
				    .user = NULL};
	struct power_cap_store retained;
	enum power_reset_cause cause;
	bool supply_first;
	int rc;

	if ((cfg == NULL) || (lcfg == NULL) || (lcfg->n_led > POWER_CAP_ZEPHYR_MAX_LED)) {
		return -EINVAL;
	}
	remove_edges();
	rc = power_cap_init(&pc, cfg, &ops); /* inputs are not valid: DEFAULT (SW-009) */
	if (rc != 0) {
		return rc;
	}
	rc = configure_inputs();
	if (rc != 0) {
		return rc;
	}
	/* First read of GATE_OK_RB, before power_cap_boot (SW-007, SW-009). */
	supply_first = supply_good();
	cause = power_cap_hw_reset_cause();
	watchdog_reset = cause == POWER_RESET_WATCHDOG;
	if (cause == POWER_RESET_POWER_ON) {
		restart_hw_set_weak_source(false); /* SW-045 (3): one restart for each power-up */
	}
	(void)atomic_set(&radio_stuck, 0);
	power_cap_hw_store_read(&retained);
	power_cap_boot(&pc, cause, supply_first, &retained);
	lock_logged = false;
	rc = power_cap_hw_wdt_start();
	if (rc != 0) {
		LOG_ERR("watchdog start failed: %d", rc);
		return rc;
	}
	rc = install_edge(&pin_supply, &cb_supply, supply_isr);
	if (rc == 0) {
		rc = install_edge(&pin_fault, &cb_fault, supply_isr);
	}
	if (rc == 0) {
		rc = install_edge(&pin_cc, &cb_cc, cc_isr);
	}
	if (rc != 0) {
		return rc;
	}
	rc = led_out_init(&lo, lcfg, led_budget, NULL, led_held, led_ref, led_out_buf);
	if (rc != 0) {
		return rc; /* the inputs stay invalid: DEFAULT (SW-009) */
	}
	power_cap_set_inputs_valid(&pc, true); /* last: pins, store, watchdog and edges are ready */
	LOG_INF("power cap started: reset cause %d, locked %d", (int)cause,
		(int)power_cap_locked(&pc));
	return 0;
}

void power_cap_zephyr_set_frame_hook(void (*hook)(void *user, uint32_t now_ms), void *user)
{
	frame_hook = hook;
	frame_hook_user = user;
}

void power_cap_zephyr_pass(void)
{
	struct power_cap_inputs in;
	int cc = gpio_pin_get_dt(&pin_cc);

	/* A failed read is low: GATE_OK_RB low and a default advertisement both give DEFAULT. */
	in.cc_high = (cc > 0);
	in.supply_ok = supply_good();
	in.radio_stuck = atomic_get(&radio_stuck) != 0;
	if (frame_hook != NULL) {
		frame_hook(frame_hook_user, k_uptime_get_32());
	}
	led_out_poll(&lo);
	power_cap_service(&pc, &in, k_uptime_get_32());
	led_out_poll(&lo);
	if (power_cap_locked(&pc) && !lock_logged) {
		lock_logged = true;
		LOG_WRN("power cap locked at DEFAULT until the next power-up (SW-007)");
	}
	if (power_cap_restart_wanted(&pc)) {
		LOG_WRN("the source is weaker: restart with the limited radio (SW-045)");
		restart_hw_set_weak_source(true);
		restart_hw_now();
	}
}

void power_cap_zephyr_hold(bool hold) { power_cap_hold(&pc, hold); }

bool power_cap_zephyr_choose_radio(void)
{
	uint32_t begin = k_uptime_get_32();
	bool full;

	if (!pc.cfg.radio_limit) {
		return true;
	}
	power_cap_zephyr_pass();
	while (!power_cap_reads_stable(&pc) &&
	       ((k_uptime_get_32() - begin) < CONFIG_LUMNAL_RADIO_CHOICE_MS)) {
		k_msleep(CONFIG_LUMNAL_LOOP_MS);
		power_cap_zephyr_pass();
	}
	full = power_cap_choose_radio(&pc, restart_hw_weak_source());
	LOG_INF("radio mode: %s", full ? "full" : "limited");
	return full;
}

void power_cap_zephyr_radio_stuck(bool stuck) { (void)atomic_set(&radio_stuck, stuck ? 1 : 0); }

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

bool power_cap_zephyr_watchdog_reset(void) { return watchdog_reset; }

struct led_out_ctx *power_cap_zephyr_led_out(void)
{
	return &lo;
}

const struct power_cap_ctx *power_cap_zephyr_ctx(void)
{
	return &pc;
}
