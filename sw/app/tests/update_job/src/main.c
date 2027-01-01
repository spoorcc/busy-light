/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Plan 40 U3 and U6 (TC-029 for SYS-029, TC-372 for SW-024, TC-401 for SW-039, TC-402 for SW-040,
 * TC-404 for SW-042, TC-405 for SW-043, TC-018 for SYS-018): an update with the real main loop,
 * light, current limit, button and checks.
 */
#include <errno.h>
#include <string.h>

#include <psa/crypto.h>
#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/kernel.h>
#include <zephyr/ztest.h>

#include "app_config.h"
#include "app_start.h"
#include "button/button.h"
#include "button/button_zephyr.h"
#include "cfg/cfg_service.h"
#include "event_log.h"
#include "fake_flash.h"
#include "fake_restart.h"
#include "fakes.h"
#include "files.h"
#include "flow/flow_presets.h"
#include "flow_thread.h"
#include "led_driver_stub.h"
#include "net/net_port.h"
#include "power_cap_zephyr.h"
#include "supervision.h"
#include "update/update_job.h"

#define GREEN                                                                                      \
	"{\"schema\":\"lumnal.flow/1\",\"name\":\"t\",\"nodes\":["                                 \
	"{\"id\":\"s\",\"type\":\"src.push\"},{\"id\":\"m\",\"type\":\"map_colour\",\"params\":"   \
	"{\"rows\":[[\"unknown\",\"#00ff00\"]]}},{\"id\":\"f\",\"type\":\"fx.solid\","             \
	"\"params\":{\"zone\":\"ring\",\"priority\":1}}],\"wires\":[[\"s.state\",\"m.in\"],"       \
	"[\"m.out\",\"f.colour\"]]}"
const struct flow_preset flow_presets[] = {{"default-status", GREEN, sizeof(GREEN) - 1U}};
const size_t flow_presets_count = ARRAY_SIZE(flow_presets);

static struct fake_flash settings;
static const uint8_t mine[UPDATE_SESSION_LEN] = {1, 2, 3};
static const uint8_t other[UPDATE_SESSION_LEN] = {1, 2, 4};

/* ---- the slot: each erase and write looks at the ring and the current ---- */

static struct {
	uint8_t data[sizeof(file_good) + 100U];
	uint32_t len;
	uint32_t opens, writes, reads, marks, confirms;
	bool on_trial;
	int confirm_rc;
	int mark_rc;
	uint8_t running[32];
	int running_rc;
} slot;

static bool ring_shows_update(void)
{
	for (uint32_t i = 0U; i < FLOW_LEDS; i++) {
		const struct led_rgb *c = &led_stub.last[i];
		bool lit = (c->r != 0U) && (c->r == c->g) && (c->g == c->b);
		bool dark = (c->r | c->g | c->b) == 0U;

		if (((i < FLOW_RING_LEDS) && ((i % 4U) == 3U)) ? !lit : !dark) {
			return false;
		}
	}
	return true;
}
static bool is_default(void)
{
	return power_cap_level(power_cap_zephyr_ctx()) == POWER_LEVEL_DEFAULT;
}
static void expect_safe(void)
{
	zassert_true(ring_shows_update(), "SW-024");
	zassert_true(is_default(), "SW-024");
	/* the light that the driver has fits the current of DEFAULT */
	zassert_true(led_stub.last[3].r < 10U, "%u", led_stub.last[3].r);
}

static struct update_record last(void)
{
	struct update_record r;

	update_job_last(&r);
	return r;
}

static int s_open(void *user)
{
	ARG_UNUSED(user);
	expect_safe();
	slot.opens++;
	slot.len = 0U;
	return 0;
}
static int s_write(void *user, const uint8_t *data, size_t len, bool last)
{
	ARG_UNUSED(user);
	ARG_UNUSED(last);
	expect_safe();
	zassert_true((slot.len + len) <= sizeof(slot.data));
	(void)memcpy(&slot.data[slot.len], data, len);
	slot.len += len;
	slot.writes++;
	return 0;
}
static int s_read(void *user, uint32_t at, uint8_t *to, size_t len)
{
	ARG_UNUSED(user);
	zassert_true((at + len) <= slot.len);
	(void)memcpy(to, &slot.data[at], len);
	slot.reads++;
	return 0;
}
static int s_mark(void *user)
{
	ARG_UNUSED(user);
	expect_safe();
	/* SW-043: the flash has the record before the mark */
	zassert_true((cfg_service_state(CFG_SETTINGS) == CFG_SAVED) ||
		     (cfg_service_state(CFG_SETTINGS) == CFG_FULL));
	zassert_equal(last().result, RESULT_TRIED);
	slot.marks++;
	return slot.mark_rc;
}
static bool s_way_back(void *user)
{
	ARG_UNUSED(user);
	return slot.on_trial;
}
static int s_confirm(void *user)
{
	ARG_UNUSED(user);
	slot.confirms++;
	slot.on_trial = slot.confirm_rc != 0;
	return slot.confirm_rc;
}
static int s_running_hash(void *user, uint8_t to[IMAGE_HASH_LEN])
{
	ARG_UNUSED(user);
	(void)memcpy(to, slot.running, IMAGE_HASH_LEN);
	return slot.running_rc;
}
static const struct update_flash flash = {.open = s_open,
					  .write = s_write,
					  .read = s_read,
					  .mark = s_mark,
					  .confirm = s_confirm,
					  .way_back = s_way_back,
					  .running_hash = s_running_hash,
					  .max = sizeof(slot.data)};

/* ---- the device ---- */

static enum net_port port = NET_PORT_OPEN;
static bool server_runs = true;
static bool wifi_runs = true;
enum net_port net_server_port(void) { return port; }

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
	int64_t end = k_uptime_get() + ms;

	while (k_uptime_get() < end) {
		if (server_runs) {
			supervision_alive(SV_SERVER);
		}
		if (wifi_runs) {
			supervision_alive(SV_WIFI);
		}
		power_cap_zephyr_pass();
		k_msleep(20);
	}
}

/* The server and the main loop, one after the other. */
static void both(uint32_t ms)
{
	int64_t end = k_uptime_get() + ms;

	while (k_uptime_get() < end) {
		(void)update_job_server_pass();
		loop(20U);
	}
}

#define AT_HASH (32U + 40000U + 16U + 8U)

static int newest(void)
{
	struct event e;

	return (event_log_read(&e, 1U) == 1U) ? (int)e.kind : -1;
}

static struct update_info state(void)
{
	struct update_info now;

	update_job_info(&now);
	return now;
}

static void hold_button(bool down, uint32_t ms)
{
	zassert_ok(gpio_emul_input_set(DEVICE_DT_GET(DT_NODELABEL(gpio0)), 5, down ? 0 : 1));
	loop(ms);
}

static bool ring_is_green(void) { return (led_stub.last[0].g > 10U) && (led_stub.last[0].r == 0U); }

/* One start of the device for all tests: the limit of the current is HIGH after it. */
static void *setup(void)
{
	struct power_cap_config cfg;
	struct led_out_config lcfg;
	static const struct app_flash areas = {.settings = &settings.api};
	int identity;

	zassert_equal(psa_crypto_init(), PSA_SUCCESS);
	inputs_good();
	hw_fake_reset();
	hw_fake.cause = POWER_RESET_POWER_ON;
	led_stub_reset();
	fake_init(&settings, 1U);
	app_power_cap_config(&cfg);
	app_led_out_config(&lcfg);
	zassert_ok(power_cap_zephyr_init(&cfg, &lcfg));
	zassert_ok(button_zephyr_init());
	hold_button(false, 0U);
	zassert_false(update_job_busy());
	zassert_ok(update_job_init(&flash));
	zassert_ok(app_start(&areas, NULL, false, &identity));
	update_job_started();
	loop(BUTTON_START_MS + 2000U);
	return NULL;
}

/* As a start of the device: only that makes room in the store. */
static void restart_store(void)
{
	int rc = cfg_service_init(CFG_SETTINGS, &settings.api);

	zassert_true((rc == 0) || (rc == -ENOENT), "%d", rc); /* -ENOENT: it is empty */
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	restart_store();
	(void)memset(&slot, 0, sizeof(slot));
	(void)memset(&fake_restart, 0, sizeof(fake_restart));
	zassert_ok(update_job_init(&flash)); /* also after RESTART */
	flow_thread_light(true);
	port = NET_PORT_OPEN;
	server_runs = true;
	wifi_runs = true;
	both(3000U);
	zassert_true(ring_is_green());
	zassert_false(is_default());
}

/* A record as an update to file_good from the hash 7, 7, 7 leaves it. */
static void set_last(enum update_result result)
{
	struct update_record r = {.result = (uint8_t)result, .from = {7, 7, 7}};
	uint8_t data[UPDATE_RECORD_LEN];

	(void)memcpy(r.to, &file_good[AT_HASH], sizeof(r.to));
	update_record_write(&r, data);
	restart_store();
	zassert_ok(cfg_service_set(CFG_SETTINGS, CFG_ID_UPDATE, data, sizeof(data)));
	loop(500U);
}

static void expect_stored(enum update_result result)
{
	uint8_t data[UPDATE_RECORD_LEN];
	int n = cfg_service_get(CFG_SETTINGS, CFG_ID_UPDATE, data, sizeof(data));

	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	zassert_equal(n, (result == RESULT_NONE) ? -ENOENT : (int)UPDATE_RECORD_LEN);
	zassert_true((n < 0) || (data[0] == (uint8_t)result), "%u", data[0]);
}

static void find_flow(const struct k_thread *thread, void *to)
{
	if (strcmp(k_thread_name_get((k_tid_t)thread), "flow") == 0) {
		*(k_tid_t *)to = (k_tid_t)thread;
	}
}

static void begin(uint32_t size)
{
	zassert_ok(update_job_begin(mine, size));
	both(100U);
	zassert_equal(state().state, UPDATE_RECEIVE, "%d", state().error);
}

static void send(const uint8_t *file, uint32_t size)
{
	for (uint32_t at = 0U; at < size; at += UPDATE_PIECE_MAX) {
		zassert_ok(update_job_piece(mine, at, &file[at], MIN(UPDATE_PIECE_MAX, size - at)));
	}
	zassert_ok(update_job_end(mine));
}

static void expect_normal(int error)
{
	zassert_equal(state().state, UPDATE_NONE);
	zassert_equal(state().error, error, "%d", state().error);
	zassert_equal(slot.marks, 0U);
	zassert_equal(newest(),
		      ((error == -ETIMEDOUT) || (error == -ECONNRESET) || (error == -ECANCELED))
			  ? EV_UPDATE_CANCELLED
			  : EV_UPDATE_REFUSED);
	zassert_false(update_job_busy());
	both(3000U);
	zassert_true(ring_is_green(), "the normal light comes back");
	zassert_false(is_default(), "and its current");
	zassert_equal(fake_restart.restarts, 0U);
}

/* ---- */

ZTEST(update_job, test_a_good_file)
{
	uint32_t passes = 0U;

	flow_thread_light(false);
	loop(1200U);
	zassert_ok(update_job_begin(mine, sizeof(file_good)));
	zassert_true(update_job_busy());
	for (int i = 0; i < 5; i++) {
		zassert_false(update_job_server_pass());
	}
	zassert_equal(state().state, UPDATE_WAIT_LIGHT, "the main loop did not run");
	zassert_equal(slot.opens, 0U, "no erase before the light");
	both(100U);
	zassert_equal(state().state, UPDATE_RECEIVE);
	zassert_equal(slot.opens, 1U);
	send(file_good, sizeof(file_good));
	zassert_equal(slot.marks, 0U);
	while (update_job_server_pass()) {
		passes++;
		zassert_equal(slot.marks, 0U, "no mark before the end of the checks");
	}
	zassert_between_inclusive(passes, 3U, 5U, "16 KB in a pass: %u", passes);
	zassert_equal(state().state, UPDATE_CHECK, "the settings are not saved yet");
	zassert_equal(newest(), EV_UPDATE_STARTED);
	for (int i = 0; i < 5; i++) {
		zassert_false(update_job_server_pass(), "it waits for the main loop");
	}
	zassert_equal(slot.marks, 0U, "no mark before CFG_SAVED");
	for (int i = 0; (i < 100) && (state().state == UPDATE_CHECK); i++) {
		both(20U);
	}
	zassert_equal(state().state, UPDATE_RESTART);
	zassert_mem_equal(last().from, slot.running, UPDATE_HASH_PART);
	zassert_mem_equal(last().to, &file_good[AT_HASH], UPDATE_HASH_PART);
	zassert_equal(slot.marks, 1U);
	both(2900U);
	zassert_equal(fake_restart.restarts, 0U, "the page reads the state");
	zassert_equal(state().state, UPDATE_RESTART);
	expect_safe();
	both(200U);
	zassert_true(fake_restart.restarts > 0U);
	zassert_equal(fake_restart.reset, RESET_NONE, "no reset of the settings");
}

/* SW-040: each wrong property has its own reason, and the firmware goes on. */
ZTEST(update_job, test_refused_files)
{
	static const struct {
		const uint8_t *file;
		uint32_t size;
		int error;
	} all[] = {
	    {file_other_key, sizeof(file_other_key), -EACCES},
	    {file_no_signature, sizeof(file_no_signature), -EACCES},
	    {file_no_record, sizeof(file_no_record), -ENODEV},
	    {file_good, sizeof(file_good) - 1U, -ENOEXEC},
	};
	static uint8_t damaged[sizeof(file_good)];

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		begin(all[i].size);
		send(all[i].file, all[i].size);
		both(1000U);
		expect_normal(all[i].error);
	}
	(void)memcpy(damaged, file_good, sizeof(damaged));
	damaged[20000] ^= 1U;
	begin(sizeof(damaged));
	send(damaged, sizeof(damaged));
	both(1000U);
	expect_normal(-EBADMSG);
	(void)memcpy(slot.running, &file_good[AT_HASH], 32U);
	zassert_ok(update_job_init(&flash));
	begin(sizeof(file_good));
	send(file_good, sizeof(file_good));
	both(1000U);
	expect_normal(-EALREADY);
	slot.running_rc = -EIO;
	zassert_equal(update_job_init(&flash), -EIO);
}

ZTEST(update_job, test_the_end_of_an_upload)
{
	struct update_info now;

	begin(sizeof(file_good));
	zassert_ok(update_job_piece(mine, 0U, file_good, 4096U));
	zassert_equal(update_job_piece(other, 4096U, &file_good[4096], 4096U), -EPERM);
	zassert_equal(update_job_end(other), -EPERM);
	zassert_equal(update_job_cancel(other), -EPERM);
	update_job_session_gone(other);
	now = state();
	zassert_equal(now.next, 4096U);
	zassert_equal(now.size, sizeof(file_good));
	zassert_equal(slot.writes, 1U);
	zassert_ok(update_job_cancel(mine));
	expect_normal(-ECANCELED);

	begin(sizeof(file_good));
	update_job_session_gone(mine);
	expect_normal(-ECONNRESET);

	begin(sizeof(file_good));
	both(59000U);
	zassert_equal(state().state, UPDATE_RECEIVE);
	expect_safe();
	both(1500U);
	expect_normal(-ETIMEDOUT);
}

/* The session ends while the hash is open; then a good file must still pass. */
ZTEST(update_job, test_the_session_ends_during_the_check)
{
	begin(sizeof(file_good));
	send(file_good, sizeof(file_good));
	zassert_true(update_job_server_pass());
	zassert_true(update_job_server_pass());
	update_job_session_gone(mine);
	zassert_false(update_job_server_pass());
	expect_normal(-ECONNRESET);
	begin(sizeof(file_good));
	send(file_good, sizeof(file_good));
	both(1000U);
	zassert_equal(state().state, UPDATE_RESTART);
	zassert_equal(slot.marks, 1U);
}

/* A main loop that does not show the update: no erase, and an error after 5 s. */
ZTEST(update_job, test_no_light)
{
	zassert_ok(update_job_begin(mine, sizeof(file_good)));
	for (int i = 0; i < 24; i++) {
		(void)update_job_server_pass();
		k_msleep(200);
	}
	zassert_equal(state().state, UPDATE_WAIT_LIGHT);
	k_msleep(400);
	(void)update_job_server_pass();
	zassert_equal(slot.opens, 0U);
	expect_normal(-ETIME);
}

/* The answer of the main loop for an upload that is over does not count for the next one. */
ZTEST(update_job, test_an_old_light)
{
	zassert_ok(update_job_begin(mine, sizeof(file_good)));
	loop(200U);
	zassert_ok(update_job_cancel(mine));
	loop(3000U);
	zassert_true(ring_is_green());
	zassert_ok(update_job_begin(mine, sizeof(file_good)));
	(void)update_job_server_pass();
	zassert_equal(state().state, UPDATE_WAIT_LIGHT);
	zassert_equal(slot.opens, 0U);
	both(100U);
	zassert_equal(state().state, UPDATE_RECEIVE);
	zassert_ok(update_job_cancel(mine));
}

/* The button does nothing, also with a press that ends after the update. */
ZTEST(update_job, test_the_button)
{
	begin(sizeof(file_good));
	hold_button(true, 200U);
	hold_button(false, 200U);
	zassert_true(flow_thread_light_on());
	hold_button(true, 11000U);
	expect_safe();
	hold_button(false, 200U);
	zassert_equal(fake_restart.restarts, 0U);
	hold_button(true, 6000U);
	zassert_ok(update_job_cancel(mine));
	loop(6000U);
	hold_button(false, 200U);
	zassert_equal(fake_restart.restarts, 0U);
	zassert_true(flow_thread_light_on());
	hold_button(true, 200U);
	hold_button(false, 200U);
	zassert_false(flow_thread_light_on(), "the next press counts");
}

/* SW-042: a reset that is not complete. */
ZTEST(update_job, test_an_open_reset)
{
	static const uint8_t kind = RESET_FACTORY;

	zassert_ok(cfg_service_set(CFG_SETTINGS, CFG_ID_RESET, &kind, 1U));
	zassert_equal(update_job_begin(mine, sizeof(file_good)), -EBUSY);
	zassert_false(update_job_busy());
	zassert_ok(cfg_service_wipe(CFG_SETTINGS));
	loop(500U);
	begin(sizeof(file_good));
	zassert_equal(update_job_begin(mine, sizeof(file_good)), -EBUSY, "one runs");
	zassert_ok(update_job_cancel(mine));
}

ZTEST(update_job, test_a_file_that_is_too_large)
{
	zassert_equal(update_job_begin(mine, sizeof(slot.data) + 1U), -EFBIG);
	expect_normal(-EFBIG);
}

/* The record says "tried", but then the upload ends without a mark: the old record comes back. */
ZTEST(update_job, test_an_end_after_the_record)
{
	enum { SESSION, TIME, MARK, WAYS };

	set_last(RESULT_BACK);
	update_job_started();
	for (int way = 0; way < WAYS; way++) {
		begin(sizeof(file_good));
		send(file_good, sizeof(file_good));
		while (update_job_server_pass()) {
		}
		zassert_equal(state().state, UPDATE_CHECK);
		zassert_equal(last().result, RESULT_TRIED);
		if (way == SESSION) {
			update_job_session_gone(mine);
			(void)update_job_server_pass();
			expect_normal(-ECONNRESET);
		} else if (way == TIME) { /* the main loop does not save */
			k_msleep(UPDATE_STORE_MS + 10);
			(void)update_job_server_pass();
			expect_normal(-ENOSPC);
		} else {
			slot.mark_rc = -EIO;
			both(500U);
			slot.marks = 0U;
			expect_normal(-EIO);
		}
		zassert_equal(last().result, RESULT_BACK);
		expect_stored(RESULT_BACK);
	}
}

/* Saves until `count`, or until the store has no more room. Gives the number of saves. */
static uint32_t fill_store(uint32_t count)
{
	uint32_t n = 0U;

	fake_init(&settings, 1U);
	restart_store();
	while ((n < count) && (cfg_service_state(CFG_SETTINGS) != CFG_FULL)) {
		uint8_t data[UPDATE_RECORD_LEN] = {(uint8_t)RESULT_BACK, (uint8_t)n, 0U, 0U,
						   (uint8_t)(n >> 8)};

		zassert_ok(cfg_service_set(CFG_SETTINGS, CFG_ID_UPDATE, data, sizeof(data)));
		while (cfg_service_state(CFG_SETTINGS) == CFG_PENDING) {
			loop(20U);
		}
		n++;
		zassert_true(n < 5000U);
	}
	return n;
}

/* The store erases only at a start of the device. */
ZTEST(update_job, test_a_store_without_room)
{
	uint32_t all = fill_store(UINT32_MAX);

	update_job_started();
	begin(sizeof(file_good));
	send(file_good, sizeof(file_good));
	both(500U);
	expect_normal(-ENOSPC);
	zassert_equal(last().result, RESULT_BACK);

	/* the record takes the last room: it is saved, so the update goes on */
	zassert_equal(fill_store(all - 1U), all - 1U);
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	begin(sizeof(file_good));
	send(file_good, sizeof(file_good));
	both(500U);
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_FULL);
	zassert_equal(state().state, UPDATE_RESTART, "%d", state().error);
	zassert_equal(slot.marks, 1U);
}

/* ---- a firmware on trial ---- */

/* The start of the firmware `hash`, with the record of its update in the settings. */
static void start_trial(const uint8_t *hash, bool trial)
{
	set_last(RESULT_TRIED);
	slot.on_trial = trial;
	(void)memcpy(slot.running, hash, IMAGE_HASH_LEN);
	zassert_ok(update_job_init(&flash));
	update_job_started();
}

ZTEST(update_job, test_a_healthy_firmware)
{
	start_trial(&file_good[AT_HASH], true);
	zassert_true(update_job_busy(), "the poll and the button wait");
	loop(100U);
	power_cap_zephyr_hold(false); /* as the end of app_start */
	loop(100U);
	zassert_true(is_default());
	zassert_equal(update_job_begin(mine, sizeof(file_good)), -EBUSY);
	hold_button(true, 11000U);
	hold_button(false, 200U);
	zassert_equal(fake_restart.restarts, 0U, "SW-042");
	loop(7000U);
	zassert_true(is_default(), "a swap can come: the current stays low");
	zassert_false(ring_shows_update(), "the normal picture");
	zassert_equal(slot.confirms, 0U);
	zassert_equal(last().result, RESULT_TRIED);
	loop(4000U);
	zassert_equal(slot.confirms, 1U);
	zassert_false(update_job_busy());
	zassert_equal(newest(), EV_UPDATE_OK);
	loop(3000U);
	expect_stored(RESULT_OK);
	zassert_false(is_default());
	zassert_true(ring_is_green());
	loop(10000U);
	zassert_equal(fake_restart.restarts, 0U);
	/* the next start gives no new event */
	event_log_add(EV_LOGIN);
	zassert_ok(update_job_init(&flash));
	update_job_started();
	loop(1000U);
	zassert_equal(newest(), EV_LOGIN);
	zassert_equal(last().result, RESULT_OK);
}

/* Each thing that must be good. The reason is in the flash and the ring shows the update before the
 * restart; the bootloader does the rest. */
ZTEST(update_job, test_a_firmware_that_is_not_healthy)
{
	enum { SERVER, WIFI, PORT, WRITE, FLOW, WAYS };

	for (int way = 0; way < WAYS; way++) {
		k_tid_t flow = NULL;
		int64_t start;

		before(NULL);
		if (way == FLOW) {
			k_thread_foreach(find_flow, &flow);
			zassert_not_null(flow);
			k_thread_suspend(flow);
		}
		server_runs = way != SERVER;
		wifi_runs = way != WIFI;
		port = (way == PORT) ? NET_PORT_CLOSED : NET_PORT_OPEN;
		slot.confirm_rc = (way == WRITE) ? -EIO : 0;
		start = k_uptime_get();
		start_trial(&file_good[AT_HASH], true);
		loop(24500U - (uint32_t)(k_uptime_get() - start));
		zassert_equal(fake_restart.restarts, 0U, "way %d", way);
		zassert_true(is_default());
		while (fake_restart.restarts == 0U) {
			loop(20U);
			zassert_true((k_uptime_get() - start) < 27000, "way %d", way);
		}
		zassert_true(slot.on_trial);
		zassert_true(ring_shows_update());
		zassert_true(is_default(), "until the swap");
		zassert_equal(slot.confirms, (way == WRITE) ? 5U : 0U, "way %d: %u", way,
			      slot.confirms);
		expect_stored(RESULT_TRIED);
		zassert_equal(last().reason, REASON_NOT_HEALTHY);
		if (flow != NULL) {
			k_thread_resume(flow);
		}
	}
}

/* SW-041: the old firmware reads what the new one saved on trial. */
ZTEST(update_job, test_settings_on_trial)
{
	static const uint8_t old[IMAGE_HASH_LEN] = {7, 7, 7};
	static const char name[] = "desk";
	char back[sizeof(name)] = {0};

	start_trial(&file_good[AT_HASH], true);
	loop(1000U);
	zassert_ok(cfg_service_set(CFG_SETTINGS, CFG_ID_DEVICE_NAME, name, sizeof(name)));
	loop(500U);
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	restart_store();
	slot.on_trial = false;
	(void)memcpy(slot.running, old, sizeof(old));
	zassert_ok(update_job_init(&flash));
	update_job_started();
	zassert_equal(last().result, RESULT_BACK);
	zassert_equal(cfg_service_get(CFG_SETTINGS, CFG_ID_DEVICE_NAME, back, sizeof(back)),
		      (int)sizeof(name));
	zassert_mem_equal(back, name, sizeof(name));
}

/* No network, or one that comes late: no reason to go back. */
ZTEST(update_job, test_a_trial_without_a_network)
{
	start_trial(&file_good[AT_HASH], true);
	port = NET_PORT_NONE;
	loop(19000U);
	port = NET_PORT_CLOSED;
	loop(3000U);
	zassert_equal(slot.confirms, 0U);
	port = NET_PORT_OPEN;
	loop(100U);
	zassert_equal(slot.confirms, 1U);
	before(NULL);
	start_trial(&file_good[AT_HASH], true);
	port = NET_PORT_NONE;
	loop(21000U);
	zassert_equal(slot.confirms, 1U);
}

/* The other starts after an update: rows of the table in section 4.5. */
ZTEST(update_job, test_the_result_after_a_start)
{
	static const uint8_t old[IMAGE_HASH_LEN] = {7, 7, 7};
	static const uint8_t usb[IMAGE_HASH_LEN] = {5};
	uint8_t hash[UPDATE_HASH_PART];

	start_trial(old, false);
	zassert_false(update_job_busy());
	zassert_equal(newest(), EV_UPDATE_BACK);
	loop(500U);
	expect_stored(RESULT_BACK);
	/* confirmed, but the power went before the record was saved */
	start_trial(&file_good[AT_HASH], false);
	zassert_equal(newest(), EV_UPDATE_OK);
	loop(500U);
	expect_stored(RESULT_OK);
	event_log_add(EV_LOGIN);
	start_trial(usb, false);
	zassert_equal(newest(), EV_LOGIN);
	loop(500U);
	expect_stored(RESULT_NONE);
	update_job_hash(hash);
	zassert_mem_equal(hash, usb, sizeof(hash));
	/* a hash that is not known proves nothing */
	slot.running_rc = -EIO;
	set_last(RESULT_TRIED);
	zassert_equal(update_job_init(&flash), -EIO);
	update_job_started();
	zassert_equal(last().result, RESULT_TRIED);
	update_job_hash(hash);
	zassert_equal(hash[0], 0U);
}

ZTEST_SUITE(update_job, NULL, setup, before, NULL, NULL);
