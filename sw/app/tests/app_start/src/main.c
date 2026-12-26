/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The start of the firmware with its settings (TC-371, TC-372; SYS-019, SW-023, SW-024; plan 33
 * section 4.4): the real service, flows, mux and power cap, with a fake flash that is slow.
 */
#include <errno.h>
#include <string.h>

#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/kernel.h>
#include <zephyr/ztest.h>

#include "app_config.h"
#include "app_start.h"
#include "cfg/cfg_service.h"
#include "fake_flash.h"
#include "fakes.h"
#include "flow/flow_presets.h"
#include "flow_thread.h"
#include "led_driver_stub.h"
#include "power_cap_zephyr.h"
#if defined(CONFIG_LUMNAL_PUSH)
#include "net/identity.h"
#include "net/net_server.h"
#endif

#define FLOW_TEXT(colour)                                                                          \
	"{\"schema\":\"lumnal.flow/1\",\"name\":\"t\",\"nodes\":["                                 \
	"{\"id\":\"s\",\"type\":\"src.push\"},{\"id\":\"m\",\"type\":\"map_colour\",\"params\":"   \
	"{\"rows\":[[\"unknown\",\"" colour "\"]]}},{\"id\":\"f\",\"type\":\"fx.solid\","          \
	"\"params\":{\"zone\":\"ring\",\"priority\":1}}],\"wires\":[[\"s.state\",\"m.in\"],"       \
	"[\"m.out\",\"f.colour\"]]}"
#define GREEN FLOW_TEXT("#00ff00")
#define BLUE FLOW_TEXT("#0000ff")
const struct flow_preset flow_presets[] = {{"default-status", GREEN, sizeof(GREEN) - 1U},
					   {"other", BLUE, sizeof(BLUE) - 1U}};
const size_t flow_presets_count = ARRAY_SIZE(flow_presets);

static struct fake_flash f;
static struct cfg_flash slow;
static struct fake_flash id_flash;
static struct cfg_flash slow_id;
static uint32_t feeds_at_id_erase; /* the feeds before the first erase of the identity */
static int identity;
#if defined(CONFIG_LUMNAL_POLL)
static struct fake_flash conn_flash;
static struct cfg_flash slow_conn;
static uint32_t feeds_at_conn_erase;
static const struct app_flash slow_flash = {&slow, &slow_id, &slow_conn};
#else
static const struct app_flash slow_flash = {&slow, &slow_id, NULL};
#endif
static const struct app_flash fast = {.settings = &f.api};
static const struct app_flash no_flash;

#if defined(CONFIG_LUMNAL_PUSH)
#define NO_IDENTITY (-EIO)
/* net_server.c needs sockets; app_start uses only its stack. */
static K_THREAD_STACK_DEFINE(worker_stack, CONFIG_LUMNAL_PUSH_STACK);
k_thread_stack_t *net_server_stack(size_t *size)
{
	*size = K_THREAD_STACK_SIZEOF(worker_stack);
	return worker_stack;
}
#else
#define NO_IDENTITY (-ENOTSUP)
#endif

static uint32_t all_erases(void)
{
	uint32_t n = f.erases + id_flash.erases;

#if defined(CONFIG_LUMNAL_POLL)
	n += conn_flash.erases;
#endif
	return n;
}

/* ---- the radio ---- */
static struct {
	uint32_t calls;
	uint32_t erases; /* at the start of the radio */
	uint32_t feeds;	 /* during the scan */
	int answer;
	bool high; /* the current rose */
} radio;

/* A scan of 5 s, longer than the time after which the current rises. */
static int radio_on(void (*pass)(void))
{
	uint32_t feeds = hw_fake.wdt_feeds;

	radio.calls++;
	radio.erases = all_erases();
	for (uint32_t t = 0U; t < 5000U; t += 20U) {
		pass();
		radio.high |= power_cap_level(power_cap_zephyr_ctx()) != POWER_LEVEL_DEFAULT;
		k_msleep(20);
	}
	radio.feeds = hw_fake.wdt_feeds - feeds;
	return radio.answer;
}

static void radio_mac(uint8_t to[6])
{
	(void)memcpy(to, ((uint8_t[]){1, 2, 3, 0xA1, 0xB2, 0xC3}), 6U);
}

static const struct wifi_port port = {.on = radio_on, .mac = radio_mac};

/* A flash that takes 500 ms for an erase, longer than the mux waits for the flow thread. */
static int slow_erase(void *user, uint32_t offset, size_t len)
{
	k_msleep(500);
	return f.api.erase(user, offset, len);
}

static int slow_id_erase(void *user, uint32_t offset, size_t len)
{
	if (id_flash.erases == 0U) {
		feeds_at_id_erase = hw_fake.wdt_feeds;
	}
	k_msleep(500);
	return id_flash.api.erase(user, offset, len);
}

#if defined(CONFIG_LUMNAL_POLL)
static int slow_conn_erase(void *user, uint32_t offset, size_t len)
{
	if (conn_flash.erases == 0U) {
		feeds_at_conn_erase = hw_fake.wdt_feeds;
	}
	k_msleep(500);
	return conn_flash.api.erase(user, offset, len);
}
#endif

static void inputs_good(void)
{
	static const int pins[] = {0, 6, 10};
	static const int good[] = {0, 1, 1}; /* CC_OK_1A5 is active low (HW-021) */
	const struct device *gpio = DEVICE_DT_GET(DT_NODELABEL(gpio0));

	for (size_t i = 0U; i < ARRAY_SIZE(pins); i++) {
		zassert_ok(gpio_pin_configure(gpio, (gpio_pin_t)pins[i], GPIO_INPUT));
		zassert_ok(gpio_emul_input_set(gpio, (gpio_pin_t)pins[i], good[i]));
	}
}

static void loop(uint32_t ms)
{
	for (uint32_t t = 0U; t < ms; t += 20U) {
		power_cap_zephyr_pass();
		k_msleep(20);
	}
}

/* The first colour of the start. A fault light before it is an error. */
static uint32_t first_light(void)
{
	for (uint32_t i = 0U; i < 100U; i++) {
		const struct led_rgb *c = &led_stub.last[0];

		zassert_not_equal(flow_thread_mux()->rank, FRAME_MUX_FAULT, "pass %u", i);
		if ((c->r | c->g | c->b) != 0U) {
			return ((uint32_t)c->r << 16) | ((uint32_t)c->g << 8) | c->b;
		}
		loop(20U);
	}
	return 0U;
}

static void power_cap_start(enum power_reset_cause cause)
{
	struct power_cap_config cfg;
	struct led_out_config lcfg;

	inputs_good();
	hw_fake_reset();
	hw_fake.cause = cause;
	led_stub_reset();
	app_power_cap_config(&cfg);
	app_led_out_config(&lcfg);
	zassert_ok(power_cap_zephyr_init(&cfg, &lcfg));
}

static void store_name(const char *name)
{
	fake_power_on(&f);
	zassert_true(cfg_service_init(CFG_SETTINGS, &f.api) <= 0);
	zassert_ok(cfg_service_set(CFG_SETTINGS, CFG_ID_FLOW, name, strlen(name)));
	for (uint32_t t = 0U; (t < 10000U) && (cfg_service_state(CFG_SETTINGS) == CFG_PENDING);
	     t += 20U) {
		cfg_service_step(t);
	}
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	fake_power_on(&f);
}

static void expect_name(const char *name)
{
	char back[33] = {0};

	fake_power_on(&f);
	zassert_ok(cfg_service_init(CFG_SETTINGS, &f.api));
	zassert_equal(cfg_service_get(CFG_SETTINGS, CFG_ID_FLOW, back, 32U), (int)strlen(name));
	zassert_str_equal(back, name);
}

static void find_flow(const struct k_thread *thread, void *to)
{
	if (strcmp(k_thread_name_get((k_tid_t)thread), "flow") == 0) {
		*(k_tid_t *)to = (k_tid_t)thread;
	}
}

/* The firmware never stops the flow thread. It sleeps here, so it has no lock. */
static void before(void *unused)
{
	k_tid_t flow = NULL;

	ARG_UNUSED(unused);
	k_thread_foreach(find_flow, &flow);
	if (flow != NULL) {
		k_thread_abort(flow);
	}
	fake_init(&f, 1U);
	fake_init(&id_flash, 2U);
	feeds_at_id_erase = 0U;
	slow = f.api;
	slow_id = id_flash.api;
#if defined(CONFIG_LUMNAL_POLL)
	fake_init(&conn_flash, 3U);
	feeds_at_conn_erase = 0U;
	slow_conn = conn_flash.api;
#endif
	identity = 1;
	(void)memset(&radio, 0, sizeof(radio));
	power_cap_start(POWER_RESET_POWER_ON);
}

ZTEST(app_start, test_a_new_device_with_a_slow_erase)
{
	slow = f.api;
	slow.erase = slow_erase;
	slow_id = id_flash.api;
	slow_id.erase = slow_id_erase;
	(void)memset(id_flash.mem, 0, sizeof(id_flash.mem)); /* each sector needs an erase */
#if defined(CONFIG_LUMNAL_POLL)
	slow_conn = conn_flash.api;
	slow_conn.erase = slow_conn_erase;
#endif
	/* LEDs that were on before a warm reset */
	led_stub.last[0] = (struct led_rgb){255U, 255U, 255U};
	zassert_ok(app_start(&slow_flash, &port, false, &identity));
	zassert_equal(f.erases, CFG_SECTORS);
	zassert_equal(led_stub.first[0].r | led_stub.first[0].g | led_stub.first[0].b, 0U);
	zassert_true(hw_fake.wdt_feeds > 0U, "fed before the erases");
	zassert_equal(led_stub.last[0].r, 0U, "dark during the erases");
#if defined(CONFIG_LUMNAL_PUSH)
	zassert_ok(identity);
	zassert_equal(strlen(identity_get()->token), PUSH_TOKEN_LEN);
	zassert_equal(id_flash.erases, CFG_SECTORS);
	zassert_true(feeds_at_id_erase >= 2U, "fed between the erases of the two areas");
	zassert_true(hw_fake.wdt_feeds > feeds_at_id_erase, "fed after them");
	/* plan 39 section 4.4 */
	zassert_str_equal(identity_get()->host, "lumnal-a1b2c3");
	zassert_equal(radio.calls, 1U);
	zassert_equal(radio.erases, all_erases(), "no erase after the start of the radio");
	zassert_true(radio.feeds >= 200U, "fed during the scan");
	zassert_false(radio.high, "the current stays low");
#else
	zassert_equal(radio.calls, 0U);
	zassert_equal(identity, -ENOTSUP);
	zassert_equal(id_flash.erases + id_flash.writes, 0U);
#endif
#if defined(CONFIG_LUMNAL_POLL)
	/* plan 38 M7b */
	zassert_equal(conn_flash.erases, CFG_SECTORS);
	zassert_true(feeds_at_conn_erase >= 2U, "fed after the settings");
	zassert_true(feeds_at_id_erase > feeds_at_conn_erase, "fed between the last two areas");
	zassert_equal(cfg_service_state(CFG_CONNECTION), CFG_SAVED);
#endif
	zassert_equal(power_cap_level(power_cap_zephyr_ctx()), POWER_LEVEL_DEFAULT);
	loop(1000U); /* the higher budget */
	zassert_not_equal(power_cap_level(power_cap_zephyr_ctx()), POWER_LEVEL_DEFAULT);
	zassert_equal(first_light() & 0xFF00FFU, 0U, "green");
	zassert_str_equal(flow_thread_preset(), "default-status");
	zassert_equal(f.erases, CFG_SECTORS);
}

ZTEST(app_start, test_the_stored_flow)
{
	store_name("other");
	zassert_ok(app_start(&fast, &port, false, &identity));
	zassert_str_equal(flow_thread_preset(), "other");
	zassert_equal(first_light() & 0xFFFF00U, 0U, "blue");
	/* the frame hook saves a new choice */
	zassert_ok(cfg_service_set(CFG_SETTINGS, CFG_ID_FLOW, "default-status", 14U));
	loop(1000U);
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	expect_name("default-status");
}

ZTEST(app_start, test_a_reset_by_the_watchdog)
{
	store_name("other");
	power_cap_start(POWER_RESET_WATCHDOG);
	zassert_ok(app_start(&fast, &port, power_cap_zephyr_watchdog_reset(), &identity));
	zassert_str_equal(flow_thread_preset(), "default-status");
	loop(3000U);
	zassert_equal(f.writes + f.erases, 0U);
	expect_name("other");
}

ZTEST(app_start, test_a_name_that_no_flow_has)
{
	store_name("from-a-newer-firmware");
	zassert_ok(app_start(&fast, &port, false, &identity));
	zassert_str_equal(flow_thread_preset(), "default-status");
	loop(3000U);
	expect_name("from-a-newer-firmware");
}

ZTEST(app_start, test_no_flash)
{
	zassert_ok(app_start(&no_flash, &port, false, &identity));
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_LOCKED);
	zassert_equal(identity, NO_IDENTITY, "%d", identity);
#if defined(CONFIG_LUMNAL_POLL)
	zassert_equal(cfg_service_state(CFG_CONNECTION), CFG_LOCKED);
#endif
	zassert_equal(cfg_service_set(CFG_SETTINGS, CFG_ID_FLOW, "other", 5U), -EROFS);
	loop(100U);
	zassert_str_equal(flow_thread_preset(), "default-status");
	zassert_not_equal(flow_thread_mux()->rank, FRAME_MUX_FAULT);
}

#if defined(CONFIG_LUMNAL_PUSH)
/* ADR-0008 item 2. The light works, and the next start tries again. */
ZTEST(app_start, test_no_radio)
{
	radio.answer = -EIO;
	zassert_ok(app_start(&slow_flash, &port, false, &identity));
	zassert_equal(identity, -ENOTSUP);
	zassert_not_equal(first_light(), 0U);
	power_cap_start(POWER_RESET_POWER_ON);
	before(NULL);
	zassert_ok(app_start(&slow_flash, NULL, false, &identity));
	zassert_equal(identity, -ENOTSUP);
	before(NULL);
	zassert_ok(app_start(&slow_flash, &port, false, &identity));
	zassert_ok(identity);
}
#endif

/* TC-372: the frames during a save are the frames without one. */
ZTEST(app_start, test_no_frame_changes_during_a_save)
{
	uint32_t sends;

	zassert_ok(app_start(&fast, &port, false, &identity));
	loop(2000U);
	sends = led_stub.sends;
	loop(1000U);
	sends = led_stub.sends - sends;
	zassert_ok(cfg_service_set(CFG_SETTINGS, CFG_ID_FLOW, "other", 5U));
	for (uint32_t i = 0U; i < 50U; i++) {
		uint32_t writes = f.writes;

		loop(20U);
		zassert_true(f.writes - writes <= 1U);
		zassert_true((led_stub.last[0].g != 0U) && (led_stub.last[0].b == 0U));
	}
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	sends += led_stub.sends;
	loop(1000U);
	zassert_equal(led_stub.sends, sends, "as many frames as with a save");
}

ZTEST_SUITE(app_start, NULL, NULL, before, NULL, NULL);
