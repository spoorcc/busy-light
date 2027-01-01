/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-389 (SW-030, SYS-012, SYS-019; ADR-0039; plan 39 section 4.2, N14 and N15): the Wi-Fi thread
 * with a false radio and a false flash. The plan, the records and the settings are real. Time is
 * the simulated clock.
 */
#include <errno.h>
#include <stdio.h>
#include <string.h>

#include <psa/crypto.h>
#include <zephyr/kernel.h>
#include <zephyr/net/hostname.h>
#include <zephyr/net/net_ip.h>
#include <zephyr/ztest.h>

#include "cfg/cfg_service.h"
#include "event_log.h"
#include "fake_flash.h"
#include "flow_thread.h"
#include "net/identity.h"
#include "net/net_server.h"
#include "net/setup_net.h"
#include "poll/poll_thread.h"
#include "wifi/wifi_store.h"
#include "wifi/wifi_thread.h"

#define WEB "correct horse"
#define PASS 20
#define IP(a, b, c, d) net_htonl(((uint32_t)(a) << 24) | ((b) << 16) | ((c) << 8) | (d))

static struct fake_flash flash;
static struct identity_public id;
static const struct wifi_login home = {"Home", "home password", WS_PERSONAL};
static const struct wifi_login cafe = {"Cafe", "", WS_OPEN};

/* ---- the parts around the thread ---- */

static struct {
	/* the answers of the test */
	uint32_t address;
	int ap_rc;
	int join_rc;
	int scan_rc;
	/* what happened */
	bool ap;
	bool ap_gone; /* a fault of the radio */
	char ap_name[WIFI_SSID_MAX + 1U];
	char ap_password[IDENTITY_PASSPHRASE_LEN + 1U];
	uint32_t ap_starts;
	struct wifi_login login; /* the last join */
	uint32_t attempt;
	uint32_t joins;
	uint32_t leaves;
	uint32_t scans;
	uint32_t offs;
	uint32_t passes;
	bool misuse; /* a call from another thread */
} radio;

static struct {
	bool online;
	uint32_t time_server;
	enum device_pattern pattern;
	enum net_mode mode;
	uint32_t mode_address;
	uint32_t setups; /* changes to NET_SETUP */
	bool dns;
} seen;
static bool no_random;
static struct net_if ap_iface;
static int dns_rc;

psa_status_t __real_mbedtls_psa_external_get_random(void *context, uint8_t *p, size_t len,
						    size_t *got);
psa_status_t __wrap_mbedtls_psa_external_get_random(void *context, uint8_t *p, size_t len,
						    size_t *got)
{
	return no_random ? PSA_ERROR_HARDWARE_FAILURE
			 : __real_mbedtls_psa_external_get_random(context, p, len, got);
}

const struct identity_public *identity_get(void) { return &id; }
void flow_thread_pattern_wifi(enum device_pattern p) { seen.pattern = p; }
void poll_thread_online(bool online, uint32_t dhcp_time_server)
{
	seen.online = online;
	seen.time_server = dhcp_time_server;
}

void net_server_mode(enum net_mode mode, struct net_if *iface, uint32_t address)
{
	seen.setups += ((mode == NET_SETUP) && (seen.mode != NET_SETUP)) ? 1U : 0U;
	seen.mode = mode;
	seen.mode_address = address;
	zassert_equal_ptr(iface, (mode == NET_SETUP) ? &ap_iface : NULL);
}
uint32_t setup_net_address(void) { return IP(192, 168, 4, 1); }
int setup_dns_open(struct net_if *iface)
{
	zassert_equal_ptr(iface, &ap_iface);
	seen.dns = dns_rc == 0;
	return dns_rc;
}
void setup_dns_close(void) { seen.dns = false; }
/* A phone that asks all the time. */
void setup_dns_wait(uint32_t ms) { k_msleep(MIN((int32_t)ms, PASS / 2)); }

static void check_thread(void)
{
	radio.misuse |= strcmp(k_thread_name_get(k_current_get()), "wifi") != 0;
}

static int fake_ap(const char *ssid, const char *password)
{
	check_thread();
	if (radio.ap_rc != 0) {
		return radio.ap_rc;
	}
	radio.ap = ssid != NULL;
	radio.ap_gone = false;
	if (radio.ap) {
		(void)strcpy(radio.ap_name, ssid);
		(void)strcpy(radio.ap_password, password);
		radio.ap_starts++;
	}
	return 0;
}

static int fake_join(const struct wifi_login *login, uint32_t attempt)
{
	check_thread();
	radio.address = 0U;
	if (login == NULL) {
		radio.leaves++;
		return 0;
	}
	radio.login = *login;
	radio.attempt = attempt;
	radio.joins++;
	return radio.join_rc;
}

static int fake_scan(void)
{
	check_thread();
	radio.scans++;
	return radio.scan_rc;
}

static int fake_off(void)
{
	check_thread();
	radio.offs++;
	return 0;
}

static void fake_pass(void)
{
	check_thread();
	radio.passes++;
}

static bool fake_ap_there(void) { return !radio.ap_gone; }

static struct net_if *fake_ap_iface(void) { return &ap_iface; }
static uint32_t fake_address(void) { return radio.address; }
static uint32_t fake_time_server(void) { return IP(10, 0, 0, 9); }

const struct wifi_port *wifi_port_get(void)
{
	static const struct wifi_port port = {.off = fake_off,
					      .ap_there = fake_ap_there,
					      .pass = fake_pass,
					      .scan = fake_scan,
					      .ap = fake_ap,
					      .ap_iface = fake_ap_iface,
					      .join = fake_join,
					      .address = fake_address,
					      .time_server = fake_time_server};

	return &port;
}

/* ---- help ---- */

/* The main loop, which saves. */
static void loop(uint32_t ms)
{
	int64_t end = k_uptime_get() + (int64_t)ms;

	while (k_uptime_get() < end) {
		cfg_service_step(k_uptime_get_32());
		k_msleep(MIN(PASS, MAX(end - k_uptime_get(), 1)));
	}
}

static struct wifi_info info(void)
{
	struct wifi_info now;

	wifi_thread_info(&now);
	return now;
}

/* ADR-0048: the page without TLS only while the setup network is on, and TLS only in the network of
 * the user. */
static void expect_server(enum wifi_state state)
{
	bool setup = radio.ap && ((state == W_SETUP) || (state == W_TRY) || (state == W_SAVE) ||
				  (state == W_DONE));
	enum net_mode want = setup ? NET_SETUP : ((state == W_ONLINE) ? NET_LAN : NET_OFF);

	zassert_equal(seen.mode, want, "state %d", (int)state);
	zassert_equal(seen.dns, setup);
	zassert_equal(seen.mode_address, (want == NET_SETUP) ? setup_net_address()
					 : (want == NET_LAN) ? radio.address
							     : 0U);
}

static void expect(enum wifi_state state, enum wifi_reason reason)
{
	struct wifi_info now = info();

	zassert_equal(now.state, state, "state %d", (int)now.state);
	zassert_equal(now.reason, reason, "reason %d", (int)now.reason);
	zassert_false(radio.misuse);
	expect_server(state);
}

static void find(const struct k_thread *thread, void *to)
{
	if (strcmp(k_thread_name_get((k_tid_t)thread), "wifi") == 0) {
		*(k_tid_t *)to = (k_tid_t)thread;
	}
}

/* A new start of the device. The thread sleeps, so it has no lock. */
static void restart_with(int ap_rc)
{
	k_tid_t old = NULL;

	k_thread_foreach(find, &old);
	if (old != NULL) {
		k_thread_abort(old);
	}
	(void)memset(&radio, 0, sizeof(radio));
	radio.ap_rc = ap_rc;
	(void)memset(&seen, 0, sizeof(seen));
	seen.pattern = DP_COUNT;
	fake_power_on(&flash);
	(void)cfg_service_init(CFG_SETTINGS, &flash.api);
	wifi_thread_start();
	loop(100U);
}

static void restart(void) { restart_with(0); }

static void answer(enum wifi_event e)
{
	wifi_thread_event(e, radio.attempt);
	loop(PASS);
}

static void give_address(uint32_t address)
{
	answer(WE_JOINED);
	radio.address = address;
	answer(WE_ADDRESS);
}

static int records(void)
{
	static const uint16_t ids[] = {CFG_ID_WIFI, CFG_ID_WEB_PASSWORD, CFG_ID_MARK_KEY};
	uint8_t raw[128];
	int n = 0;

	for (size_t i = 0U; i < ARRAY_SIZE(ids); i++) {
		n += (cfg_service_get(CFG_SETTINGS, ids[i], raw, sizeof(raw)) > 0) ? 1 : 0;
	}
	return n;
}

static void expect_stored(const struct wifi_login *l)
{
	struct wifi_login got;

	zassert_equal(wifi_store_load(&got), WB_CONFIGURED);
	zassert_mem_equal(&got, l, sizeof(got));
}

/* From the setup to a device that is online. */
static void configure(void)
{
	zassert_ok(wifi_thread_setup(&home, WEB));
	loop(PASS);
	give_address(IP(192, 168, 1, 20));
	loop(1000U);
	expect(W_DONE, WR_NONE);
	zassert_ok(wifi_thread_setup_done());
	loop(PASS);
	expect(W_ONLINE, WR_NONE);
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	no_random = false;
	(void)strcpy(id.ssid, "Lumnal-A1B2C3");
	(void)strcpy(id.host, "lumnal-a1b2c3");
	(void)strcpy(id.passphrase, "ABCDEFGH23456789");
	fake_init(&flash, 5U);
	restart();
}

static void *setup(void)
{
	zassert_equal(psa_crypto_init(), PSA_SUCCESS);
	return NULL;
}

/* ---- the setup ---- */

ZTEST(wifi_thread, test_setup)
{
	expect(W_SETUP, WR_NONE);
	zassert_equal(seen.pattern, DP_SETUP);
	zassert_true(radio.ap);
	zassert_str_equal(radio.ap_name, "Lumnal-A1B2C3");
	zassert_str_equal(radio.ap_password, "ABCDEFGH23456789");
	zassert_equal(radio.scans, 1U);
	zassert_str_equal(info().ssid, "");
	zassert_str_equal(info().host, "lumnal-a1b2c3.local");

	zassert_ok(wifi_thread_setup(&home, WEB));
	zassert_equal(wifi_thread_setup(&cafe, WEB), -EBUSY, "one form at a time");
	loop(PASS);
	expect(W_TRY, WR_NONE);
	zassert_equal(seen.pattern, DP_CONNECTING);
	zassert_mem_equal(&radio.login, &home, sizeof(home));
	zassert_str_equal(info().ssid, "Home");
	zassert_true(radio.ap, "the phone stays connected");
	answer(WE_JOINED);
	loop(1000U);
	zassert_equal(records(), 0, "nothing is saved before there is an address");
	radio.address = IP(192, 168, 1, 20);
	answer(WE_ADDRESS);
	expect(W_SAVE, WR_NONE);
	loop(1000U);
	expect(W_DONE, WR_NONE);
	zassert_equal(seen.pattern, DP_READY);
	zassert_equal(records(), 3);
	zassert_equal(radio.ap_starts, 1U, "one setup network without a break");
	zassert_false(seen.online);
	zassert_ok(wifi_thread_setup_done());
	loop(PASS);
	expect(W_ONLINE, WR_NONE);
	zassert_false(radio.ap);
	zassert_true(seen.online);
	zassert_equal(seen.time_server, IP(10, 0, 0, 9));
	zassert_equal(seen.pattern, DP_NONE);
	zassert_equal(info().address, IP(192, 168, 1, 20));
	zassert_equal(wifi_thread_setup_done(), -EBUSY);
	expect_stored(&home);

	/* the next start joins by itself, and has no setup network */
	restart();
	expect(W_JOIN, WR_NONE);
	zassert_mem_equal(&radio.login, &home, sizeof(home));
	zassert_equal(radio.ap_starts, 0U);
	give_address(IP(192, 168, 1, 21));
	expect(W_ONLINE, WR_NONE);
}

ZTEST(wifi_thread, test_forms_that_are_refused)
{
	struct wifi_login bad = home;

	zassert_equal(wifi_thread_setup(&home, "123456789"), -EINVAL);
	bad.ssid[0] = '\0';
	zassert_equal(wifi_thread_setup(&bad, WEB), -EINVAL);
	zassert_equal(wifi_thread_change(&bad), -EINVAL);
	zassert_equal(wifi_thread_change(&home), -EBUSY, "only online");
	zassert_equal(wifi_thread_setup_done(), -EBUSY);
	no_random = true;
	zassert_equal(wifi_thread_setup(&home, WEB), -EIO);
	loop(100U);
	expect(W_SETUP, WR_NONE);
	zassert_equal(radio.joins, 0U);
}

ZTEST(wifi_thread, test_a_wrong_password_and_again)
{
	zassert_ok(wifi_thread_setup(&home, WEB));
	loop(PASS);
	answer(WE_REFUSED);
	expect(W_SETUP, WR_REFUSED);
	zassert_equal(seen.pattern, DP_SETUP_FAILED);
	zassert_equal(radio.ap_starts, 1U, "the phone stays connected");
	zassert_str_equal(info().ssid, "");
	zassert_equal(records(), 0);
	configure();
	expect_stored(&home);
}

/* The page asks for the result at once after the form. The reason of the last try is old then: the page
 * said "refused" while the device joined with the correct password (CI, 2026-12-31). */
ZTEST(wifi_thread, test_a_waiting_form_has_no_old_reason)
{
	zassert_ok(wifi_thread_setup(&home, WEB));
	loop(PASS);
	answer(WE_REFUSED);
	expect(W_SETUP, WR_REFUSED);
	k_sched_lock();
	zassert_ok(wifi_thread_setup(&home, WEB));
	zassert_equal(info().state, W_SETUP, "the thread did not take it yet");
	zassert_equal(info().reason, WR_NONE);
	k_sched_unlock();
	loop(PASS);
	expect(W_TRY, WR_NONE);
	answer(WE_REFUSED);
	expect(W_SETUP, WR_REFUSED);
	configure();
}

/* An event of an old join must not end the new one. */
ZTEST(wifi_thread, test_late_events)
{
	uint32_t old;

	zassert_ok(wifi_thread_setup(&home, WEB));
	loop(PASS);
	old = radio.attempt;
	answer(WE_NOT_FOUND);
	zassert_ok(wifi_thread_setup(&cafe, WEB));
	loop(PASS);
	zassert_not_equal(radio.attempt, old);
	wifi_thread_event(WE_REFUSED, old);
	wifi_thread_event(WE_ADDRESS, old);
	loop(100U);
	expect(W_TRY, WR_NONE);
	wifi_thread_event(WE_SCAN_DONE, 0U);
	loop(100U);
	expect(W_TRY, WR_NONE);
}

/* A home network with the addresses of the setup network: it must stop at once. */
ZTEST(wifi_thread, test_the_same_addresses)
{
	static const uint32_t near[] = {IP(192, 168, 3, 255), IP(192, 168, 5, 0)};

	zassert_ok(wifi_thread_setup(&home, WEB));
	loop(PASS);
	give_address(IP(192, 168, 4, 77));
	loop(1000U);
	expect(W_ONLINE, WR_NONE);
	zassert_false(radio.ap);
	for (size_t i = 0U; i < ARRAY_SIZE(near); i++) {
		fake_init(&flash, 6U);
		restart();
		zassert_ok(wifi_thread_setup(&home, WEB));
		loop(PASS);
		give_address(near[i]);
		loop(1000U);
		expect(W_DONE, WR_NONE);
	}
}

/* N15: the settings refuse, or the flash fails. No later save may write the network. */
/* SW-045 (4): the radio stopped, and it can start again later. */
ZTEST(wifi_thread, test_the_setup_network_comes_back)
{
	expect(W_SETUP, WR_NONE);
	zassert_equal(seen.mode, NET_SETUP);
	radio.ap_gone = true;
	radio.ap_rc = -EBUSY;
	loop(2000U);
	zassert_equal(seen.mode, NET_OFF, "the server has no port open");
	zassert_false(seen.dns);
	zassert_equal(info().state, W_SETUP);
	radio.ap_rc = 0;
	loop(1000U);
	zassert_true(radio.ap);
	zassert_equal(radio.ap_starts, 2U);
	zassert_equal(seen.mode, NET_SETUP);
	zassert_true(seen.dns);
	loop(5000U);
	zassert_equal(radio.ap_starts, 2U);
}

ZTEST(wifi_thread, test_a_setup_that_is_not_saved)
{
	/* the flash takes no write: CFG_FAILED */
	flash.bad_write = true;
	zassert_ok(wifi_thread_setup(&home, WEB));
	loop(PASS);
	give_address(IP(192, 168, 1, 20));
	loop(12000U);
	expect(W_SETUP, WR_NOT_SAVED);
	zassert_equal(records(), 0, "the refused records are gone");
	zassert_false(seen.online);
	flash.bad_write = false;
	zassert_ok(cfg_service_set(CFG_SETTINGS, CFG_ID_FLOW, "other", 5U));
	loop(5000U);
	zassert_equal(cfg_service_state(CFG_SETTINGS), CFG_SAVED);
	restart();
	expect(W_SETUP, WR_NONE);
	zassert_equal(records(), 0);
	/* the area takes no change at all */
	zassert_ok(cfg_service_wipe(CFG_SETTINGS));
	zassert_ok(wifi_thread_setup(&home, WEB));
	loop(PASS);
	give_address(IP(192, 168, 1, 20));
	loop(100U);
	expect(W_SETUP, WR_NOT_SAVED);
	zassert_ok(wifi_thread_setup(&home, WEB), "the next form is taken");
}

/* The main loop does not save: the time limit of the plan. */
ZTEST(wifi_thread, test_a_save_without_an_end)
{
	zassert_ok(wifi_thread_setup(&home, WEB));
	k_msleep(PASS);
	answer(WE_JOINED);
	wifi_thread_event(WE_ADDRESS, radio.attempt);
	k_msleep(9900);
	expect(W_SAVE, WR_NONE);
	k_msleep(700);
	expect(W_SETUP, WR_NOT_SAVED);
	zassert_equal(records(), 0);
}

ZTEST(wifi_thread, test_the_setup_ends_after_10_min)
{
	loop(599000U);
	expect(W_SETUP, WR_NONE);
	loop(2000U);
	expect(W_IDLE, WR_NONE);
	zassert_false(radio.ap);
	zassert_equal(radio.offs, 1U);
	zassert_equal(seen.pattern, DP_NOT_SET_UP);
	zassert_equal(wifi_thread_setup(&home, WEB), -EBUSY);
}

ZTEST(wifi_thread, test_a_setup_network_that_does_not_start)
{
	fake_init(&flash, 6U);
	dns_rc = -EADDRINUSE; /* the setup works without a name server: the label has the address */
	restart();
	zassert_false(seen.dns);
	loop(4000U);
	dns_rc = 0;
	loop(2000U);
	zassert_true(seen.dns, "it tries again");
	radio.ap_rc = -EIO;
	zassert_ok(wifi_thread_setup(&home, WEB));
	loop(PASS);
	give_address(IP(192, 168, 1, 20));
	loop(1000U);
	zassert_ok(wifi_thread_setup_done());
	loop(PASS);
	expect(W_ONLINE, WR_NONE); /* a stop that fails does not hold the device */
	/* the start fails, and then it works */
	fake_init(&flash, 7U);
	restart_with(-EIO);
	expect(W_SETUP, WR_NONE);
	zassert_false(radio.ap);
	radio.ap_rc = 0;
	loop(1000U);
	zassert_true(radio.ap);
	zassert_equal(radio.ap_starts, 1U);
}

/* SYS-017: 5 s on the button. */
ZTEST(wifi_thread, test_the_button)
{
	zassert_false(wifi_thread_button(), "the setup network is there");
	loop(601000U);
	expect(W_IDLE, WR_NONE);
	zassert_false(wifi_thread_button());
	loop(PASS);
	expect(W_SETUP, WR_NONE);
	zassert_true(radio.ap);
	zassert_ok(wifi_thread_setup(&home, WEB));
	loop(PASS);
	expect(W_TRY, WR_NONE);
	zassert_false(wifi_thread_button(), "not during a try");
	loop(PASS);
	expect(W_TRY, WR_NONE);
	give_address(IP(192, 168, 1, 20));
	loop(1000U);
	expect(W_DONE, WR_NONE);
	zassert_false(wifi_thread_button());
	zassert_ok(wifi_thread_setup_done());
	loop(PASS);
	expect(W_ONLINE, WR_NONE);
	zassert_true(wifi_thread_button(), "setup again");
	loop(PASS);
	expect(W_ONLINE, WR_NONE);
	restart();
	zassert_true(wifi_thread_button(), "also when the network is not there");
}

/* A reset that is not complete: the old settings can be there, so no join and no setup. */
ZTEST(wifi_thread, test_half_a_reset)
{
	static const uint8_t kind = 2U;

	configure();
	zassert_ok(cfg_service_set(CFG_SETTINGS, CFG_ID_RESET, &kind, 1U));
	loop(3000U);
	restart();
	expect(W_IDLE, WR_NONE);
	zassert_equal(seen.pattern, DP_CONN_LOST);
	zassert_equal(radio.ap_starts + radio.joins, 0U);
	zassert_false(wifi_thread_button());
	loop(PASS);
	zassert_equal(radio.ap_starts, 0U);
}

/* ---- a device with a network ---- */

ZTEST(wifi_thread, test_a_loss_and_the_return)
{
	int64_t from;

	configure();
	radio.address = 0U;
	answer(WE_LOST);
	expect(W_LOST, WR_NONE);
	zassert_false(seen.online);
	zassert_equal(seen.pattern, DP_NONE, "the light goes on");
	loop(300000U);
	zassert_equal(seen.pattern, DP_CONN_LOST);
	zassert_equal(radio.ap_starts, 1U, "no setup network");
	/* the network is back just after a try: at most a wait of 60 s and a try of 30 s */
	from = k_uptime_get();
	while (info().state != W_ONLINE) {
		if (info().state == W_JOIN) {
			give_address(IP(192, 168, 1, 30));
		}
		loop(PASS);
		zassert_true((k_uptime_get() - from) < 95000);
	}
	zassert_true(seen.online);
	loop(1000U);
	zassert_equal(seen.pattern, DP_NONE);
	zassert_mem_equal(&radio.login, &home, sizeof(home));
	expect_stored(&home);
}

/* The queue was full, so the event of the loss is not there. */
ZTEST(wifi_thread, test_a_loss_without_an_event)
{
	configure();
	for (uint32_t i = 0U; i < 40U; i++) {
		wifi_thread_event(WE_NONE, 0U); /* more than the queue takes */
	}
	zassert_equal(wifi_thread_change(&cafe), -EBUSY, "no room for the form");
	loop(1000U);
	expect(W_ONLINE, WR_NONE);
	radio.address = 0U;
	loop(1000U);
	expect(W_LOST, WR_NONE);
	zassert_false(seen.online);
}

/* SW-036: a loss and a join, one time each. */
/* The router gives another address while the link stays (P3). */
ZTEST(wifi_thread, test_a_new_address)
{
	struct event e[EVENT_LOG_MAX];
	size_t count;

	configure();
	restart();
	give_address(IP(10, 0, 0, 5));
	expect(W_ONLINE, WR_NONE);
	count = event_log_read(e, ARRAY_SIZE(e));
	seen.online = false;
	radio.address = IP(10, 0, 0, 77);
	answer(WE_ADDRESS);
	loop(PASS);
	expect(W_ONLINE, WR_NONE); /* the server has the new one */
	zassert_true(seen.online, "the poll starts again");
	zassert_equal(radio.joins, 1U);
	zassert_equal(event_log_read(e, ARRAY_SIZE(e)), count, "it was not lost");
	seen.online = false;
	loop(2000U);
	zassert_false(seen.online, "one time");
}

/* The port does the work that an event left. It gets its turn in each state. */
ZTEST(wifi_thread, test_the_turn_of_the_port)
{
	uint32_t before;

	expect(W_SETUP, WR_NONE);
	before = radio.passes;
	loop(5000U);
	zassert_true(radio.passes - before >= 9U);
	configure();
	restart();
	give_address(IP(10, 0, 0, 5));
	before = radio.passes;
	loop(5000U);
	zassert_true(radio.passes - before >= 9U);
}

/* SYS-042: mDNS answers for this name. */
ZTEST(wifi_thread, test_the_name) { zassert_str_equal(net_hostname_get(), id.host); }

ZTEST(wifi_thread, test_the_events)
{
	struct event got[EVENT_LOG_MAX];
	uint16_t losses = 0U; /* of the other tests */
	uint16_t count;

	configure();
	for (size_t i = event_log_read(got, ARRAY_SIZE(got)); i > 0U; i--) {
		losses = (got[i - 1U].kind == EV_LOST) ? got[i - 1U].count : losses;
	}
	zassert_equal(event_log_read(got, 1U), 1U);
	zassert_equal(got[0].kind, EV_JOINED);
	count = got[0].count; /* other tests joined too */
	loop(5000U);
	zassert_equal(event_log_read(got, 1U), 1U);
	zassert_equal(got[0].count, count);
	radio.address = 0U;
	loop(3000U);
	(void)event_log_read(got, 2U);
	zassert_equal(got[0].kind, EV_LOST);
	zassert_equal(got[0].count, losses + 1U);
	zassert_equal(got[1].kind, EV_JOINED);
}

ZTEST(wifi_thread, test_a_join_that_cannot_start)
{
	configure();
	restart();
	radio.join_rc = -EIO;
	loop(30500U);
	expect(W_LOST, WR_TIMEOUT);
	loop(1000U);
	expect(W_JOIN, WR_TIMEOUT);
	zassert_equal(radio.joins, 2U);
	loop(30500U);
	expect(W_LOST, WR_TIMEOUT);
	zassert_equal(radio.ap_starts, 0U);
}

/* ---- another network ---- */

ZTEST(wifi_thread, test_a_change)
{
	configure();
	zassert_ok(wifi_thread_change(&cafe));
	loop(PASS);
	expect(W_CHANGE, WR_NONE);
	zassert_false(seen.online);
	zassert_str_equal(info().ssid, "Cafe");
	zassert_mem_equal(&radio.login, &cafe, sizeof(cafe));
	expect_stored(&home);
	/* 192.168.4.x has no meaning here: there is no setup network */
	give_address(IP(192, 168, 4, 9));
	loop(1000U);
	expect(W_ONLINE, WR_NONE);
	zassert_true(seen.online);
	expect_stored(&cafe);
	zassert_equal(records(), 3, "the web password stays");
	restart();
	zassert_mem_equal(&radio.login, &cafe, sizeof(cafe));
}

ZTEST(wifi_thread, test_a_change_that_fails)
{
	configure();
	zassert_ok(wifi_thread_change(&cafe));
	loop(PASS);
	answer(WE_REFUSED);
	expect(W_JOIN, WR_REFUSED);
	zassert_mem_equal(&radio.login, &home, sizeof(home));
	zassert_str_equal(info().ssid, "Home");
	give_address(IP(192, 168, 1, 20));
	expect(W_ONLINE, WR_REFUSED);
	/* it is not saved: the old network comes back in the settings too */
	flash.bad_write = true;
	zassert_ok(wifi_thread_change(&cafe));
	loop(PASS);
	give_address(IP(10, 0, 0, 2));
	loop(12000U);
	zassert_equal(info().reason, WR_NOT_SAVED);
	zassert_mem_equal(&radio.login, &home, sizeof(home));
	expect_stored(&home);
	flash.bad_write = false;
	loop(5000U);
	restart();
	expect(W_JOIN, WR_NONE);
	zassert_mem_equal(&radio.login, &home, sizeof(home));
}

/* ---- the start ---- */

ZTEST(wifi_thread, test_faults_open_no_setup_network)
{
	static const struct {
		uint16_t id;
		const char *data;
	} bad[] = {{CFG_ID_WIFI, "x"}, {CFG_ID_WEB_PASSWORD, "y"}};
	uint8_t large[WIFI_RECORD_MAX + 1U] = {1U};

	for (size_t i = 0U; i < 3U; i++) {
		fake_init(&flash, 20U + (uint32_t)i);
		restart();
		configure();
		if (i < 2U) {
			zassert_ok(cfg_service_set(CFG_SETTINGS, bad[i].id, bad[i].data, 1U));
		} else {
			zassert_ok(
			    cfg_service_set(CFG_SETTINGS, CFG_ID_WIFI, large, sizeof(large)));
		}
		loop(3000U);
		restart();
		expect(W_IDLE, WR_NONE);
		zassert_equal(seen.pattern, DP_CONN_LOST);
		zassert_equal(radio.ap_starts + radio.joins, 0U);
	}
	/* the settings cannot be read */
	restart();
	zassert_equal(cfg_service_init(CFG_SETTINGS, NULL), -EIO);
	zassert_equal(wifi_store_load(&(struct wifi_login){0}), WB_FAULT);
	/* no identity: there is no passphrase for a setup network */
	fake_init(&flash, 9U);
	id.passphrase[0] = '\0';
	restart();
	expect(W_IDLE, WR_NONE);
	zassert_equal(radio.ap_starts, 0U);
}

/* A network without a web password is no complete setup. */
ZTEST(wifi_thread, test_half_a_setup)
{
	zassert_ok(wifi_store_save_network(&home));
	loop(3000U);
	restart();
	expect(W_SETUP, WR_NONE);
	zassert_equal(wifi_store_save_network(&(struct wifi_login){0}), -EINVAL);
	zassert_equal(wifi_store_save_setup(&(struct wifi_setup){0}), -EINVAL);
}

/* ---- the list of networks ---- */

static void found(const char *ssid, int8_t rssi)
{
	struct wifi_net net = {.rssi = rssi, .security = WS_PERSONAL};

	(void)strcpy(net.ssid, ssid);
	wifi_thread_found(&net);
}

ZTEST(wifi_thread, test_the_list_of_networks)
{
	struct wifi_net nets[WIFI_NETS_MAX + 1U];
	char name[8];

	found("b", -60);
	found("", -10); /* it hides its name */
	found("a", -50);
	found("c", -70);
	found("c", -80); /* another router with the same name */
	zassert_equal(wifi_thread_nets(nets, ARRAY_SIZE(nets)), 3U);
	zassert_str_equal(nets[0].ssid, "a");
	zassert_str_equal(nets[1].ssid, "b");
	zassert_equal(nets[2].rssi, -70);
	zassert_equal(nets[2].security, WS_PERSONAL);
	found("c", -65); /* better, at the same place */
	zassert_equal(wifi_thread_nets(nets, 3U), 3U);
	zassert_equal(nets[2].rssi, -65);
	found("c", -40); /* to the front */
	zassert_equal(wifi_thread_nets(nets, ARRAY_SIZE(nets)), 3U);
	zassert_str_equal(nets[0].ssid, "c");
	zassert_str_equal(nets[2].ssid, "b");
	zassert_equal(wifi_thread_nets(nets, 1U), 1U);
	for (uint32_t i = 0U; i < WIFI_NETS_MAX; i++) {
		(void)snprintf(name, sizeof(name), "n%u", i);
		found(name, (int8_t)(-20 - (int)i));
	}
	zassert_equal(wifi_thread_nets(nets, ARRAY_SIZE(nets)), WIFI_NETS_MAX);
	zassert_str_equal(nets[15].ssid, "n15");
	found("weak", -90);
	zassert_equal(wifi_thread_nets(nets, ARRAY_SIZE(nets)), WIFI_NETS_MAX);
	zassert_str_equal(nets[15].ssid, "n15");
	found("strong", -10);
	zassert_equal(wifi_thread_nets(nets, ARRAY_SIZE(nets)), WIFI_NETS_MAX);
	zassert_str_equal(nets[0].ssid, "strong");
	zassert_str_equal(nets[15].ssid, "n14");
}

ZTEST(wifi_thread, test_a_new_scan)
{
	struct wifi_net net;

	zassert_equal(wifi_thread_scan(), -EBUSY, "the first one runs");
	answer(WE_SCAN_DONE);
	found("old", -50);
	zassert_ok(wifi_thread_scan());
	zassert_equal(wifi_thread_scan(), -EBUSY);
	loop(100U);
	zassert_equal(radio.scans, 2U);
	zassert_equal(wifi_thread_nets(&net, 1U), 0U, "a new list");
	/* a scan without an end */
	loop(14000U);
	zassert_equal(wifi_thread_scan(), -EBUSY);
	loop(2000U);
	radio.scan_rc = -EIO;
	zassert_ok(wifi_thread_scan());
	loop(100U);
	zassert_equal(radio.scans, 3U);
	radio.scan_rc = 0;
	zassert_ok(wifi_thread_scan(), "one that did not start is over");
	/* not during a join */
	loop(20000U);
	zassert_ok(wifi_thread_setup(&home, WEB));
	loop(PASS);
	zassert_equal(wifi_thread_scan(), -EBUSY);
}

ZTEST_SUITE(wifi_thread, NULL, setup, before, NULL, NULL);
