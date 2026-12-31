/* SPDX-License-Identifier: Apache-2.0 */
/* See button_zephyr.h. */
#include "button_zephyr.h"

#include <errno.h>

#include <zephyr/drivers/gpio.h>
#include <zephyr/logging/log.h>

#include "button.h"
#include "flow_thread.h"
#include "restart_hw.h"
#include "update/update_job.h"
#if defined(CONFIG_LUMNAL_PUSH)
#include "net/identity.h"
#endif
#if defined(CONFIG_LUMNAL_WIFI)
#include "wifi/wifi_thread.h"
#endif

LOG_MODULE_REGISTER(button, LOG_LEVEL_INF);

static const struct gpio_dt_spec pin = GPIO_DT_SPEC_GET(DT_NODELABEL(lumnal_pins), button_gpios);
static struct button button;
static bool ready;

int button_zephyr_init(void)
{
	int rc = gpio_is_ready_dt(&pin) ? gpio_pin_configure_dt(&pin, GPIO_INPUT) : -ENODEV;

	button = (struct button){0};
	ready = rc == 0;
	return rc;
}

static void begin_reset(enum reset_kind kind)
{
	LOG_WRN("reset %d by the button", (int)kind);
	restart_hw_set_reset(kind);
	restart_hw_now();
}

static void act(enum button_action action)
{
	switch (action) {
	case BA_LIGHT:
		flow_thread_light(!flow_thread_light_on());
		break;
	case BA_SETUP:
#if defined(CONFIG_LUMNAL_WIFI)
		if (wifi_thread_button()) {
			begin_reset(RESET_SETUP); /* it is set up: setup again (ADR-0039) */
		}
#endif
		break;
	case BA_FACTORY:
		begin_reset(RESET_FACTORY);
		break;
	case BA_LABEL:
#if defined(CONFIG_LUMNAL_PUSH)
		identity_print_label();
#endif
		break;
	default:
		break;
	}
}

void button_zephyr_step(uint32_t now_ms)
{
	enum button_action action;
	enum device_pattern shown;

	if (!ready) {
		return;
	}
	if (update_job_busy()) { /* a press during it, or one that goes on after it, does nothing */
		button = (struct button){.started = button.started, .ignored = true};
		flow_thread_pattern_button(DP_NONE);
		return;
	}
	action = button_step(&button, gpio_pin_get_dt(&pin) > 0, now_ms);
	shown = button_pattern(&button, now_ms);
	if (shown != DP_NONE) {
		flow_thread_light(true); /* the user must see the ring */
	}
	flow_thread_pattern_button(shown);
	act(action);
}
