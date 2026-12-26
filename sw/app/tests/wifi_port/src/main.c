/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-389 (SYS-012, SYS-013, SW-030; ADR-0039; plan 39 sections 4.2 and 4.3): the port for the chip
 * with a driver that has the rules of the real one. The network stack, the DHCP server and the DHCP
 * client are those of Zephyr. Nothing here shows that the radio of the chip works.
 */
#include <errno.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/net/net_ip.h>
#include <zephyr/ztest.h>

#include <zephyr/net/dhcpv4.h>
#include <zephyr/net/dhcpv4_server.h>

#include "fake_driver.h"
#include "wifi/wifi_port.h"
#include "wifi/wifi_radio.h"

#define PASS_MS 50
#define IP(a, b, c, d) net_htonl(((uint32_t)(a) << 24) | ((b) << 16) | ((c) << 8) | (d))

static const struct wifi_login home = {"Home", "home password", WS_PERSONAL};
static const struct wifi_login cafe = {"Cafe", "", WS_OPEN};
static const struct wifi_port *port;

static struct {
	enum wifi_event event[32];
	uint32_t attempt[32];
	size_t count;
	struct wifi_net net[8];
	size_t nets;
	uint32_t stops;
	uint8_t away[8];
	size_t aways;
	uint32_t waits;
} seen;

/* ---- the parts around the port ---- */

void wifi_thread_event(enum wifi_event e, uint32_t attempt)
{
	if (e == WE_NONE) {
		return; /* only to be soon */
	}
	zassert_true(seen.count < ARRAY_SIZE(seen.event));
	seen.event[seen.count] = e;
	seen.attempt[seen.count] = attempt;
	seen.count++;
}

void wifi_thread_found(const struct wifi_net *net)
{
	zassert_true(seen.nets < ARRAY_SIZE(seen.net));
	seen.net[seen.nets] = *net;
	seen.nets++;
}

int wifi_radio_stop(void)
{
	seen.stops++;
	drv.state = F_STOPPED;
	return 0;
}

bool wifi_radio_has(const uint8_t mac[6]) { return !drv.event_lost || (mac[5] != 1U); }

int wifi_radio_send_away(const uint8_t mac[6])
{
	seen.away[seen.aways] = mac[5];
	seen.aways++;
	return 0;
}

static void run(uint32_t ms)
{
	for (uint32_t t = 0U; t < ms; t += PASS_MS) {
		port->pass();
		k_msleep(PASS_MS);
	}
}

static void expect(enum wifi_event e, uint32_t attempt)
{
	zassert_equal(seen.count, 1U, "%u events, first %d", (uint32_t)seen.count,
		      (int)seen.event[0]);
	zassert_equal(seen.event[0], e, "%d", (int)seen.event[0]);
	zassert_equal(seen.attempt[0], attempt);
	seen.count = 0U;
}

static bool dhcp_runs(void) { return drv_sta->config.dhcpv4.state != NET_DHCPV4_DISABLED; }

/* What the DHCP client does at the end. */
static void address_comes(uint32_t address)
{
	struct net_in_addr a = {.s_addr = address};

	zassert_not_null(net_if_ipv4_addr_add(drv_sta, &a, NET_ADDR_MANUAL, 0U));
	net_mgmt_event_notify(NET_EVENT_IPV4_DHCP_BOUND, drv_sta);
	k_msleep(1);
}

static void address_goes(uint32_t address)
{
	struct net_in_addr a = {.s_addr = address};

	(void)net_if_ipv4_addr_rm(drv_sta, &a);
}

static void joined(uint32_t attempt)
{
	zassert_ok(port->join(&home, attempt));
	fake_joined();
	run(100U);
	expect(WE_JOINED, attempt);
}

/* ---- a join ---- */

ZTEST(wifi_port, test_a_join_and_a_loss)
{
	zassert_ok(port->join(&home, 7U));
	zassert_equal(drv.connects, 1U, "at once");
	zassert_str_equal(drv.ssid, "Home");
	zassert_str_equal(drv.psk, "home password");
	zassert_equal(drv.security, WIFI_SECURITY_TYPE_WPA_AUTO_PERSONAL);
	zassert_false(dhcp_runs());
	fake_joined();
	run(100U);
	expect(WE_JOINED, 7U);
	zassert_true(dhcp_runs());
	zassert_equal(port->address(), 0U);
	zassert_equal(port->time_server(), 0U);

	drv_sta->config.dhcpv4.ntp_addr.s_addr = IP(10, 0, 0, 9);
	address_comes(IP(10, 0, 0, 5));
	expect(WE_ADDRESS, 7U);
	zassert_equal(port->address(), IP(10, 0, 0, 5));
	zassert_equal(port->time_server(), IP(10, 0, 0, 9));

	fake_lost();
	k_msleep(1);
	expect(WE_LOST, 7U);
	zassert_equal(port->address(), 0U, "at once, also when the stack still has it");
	zassert_equal(port->time_server(), 0U);
	run(100U);
	zassert_false(dhcp_runs());
	run(5000U);
	zassert_equal(drv.connects, 1U, "the plan decides about the next join");
	zassert_equal(seen.count, 0U);
	address_goes(IP(10, 0, 0, 5));
}

ZTEST(wifi_port, test_an_open_network)
{
	zassert_ok(port->join(&cafe, 1U));
	zassert_str_equal(drv.ssid, "Cafe");
	zassert_str_equal(drv.psk, "");
	zassert_equal(drv.security, WIFI_SECURITY_TYPE_NONE);
}

ZTEST(wifi_port, test_a_name_and_a_password_of_the_largest_length)
{
	struct wifi_login l = {.security = WS_PERSONAL};

	(void)memset(l.ssid, 'n', WIFI_SSID_MAX);
	(void)memset(l.password, 'p', WIFI_PASSWORD_MAX);
	zassert_ok(port->join(&l, 1U));
	zassert_str_equal(drv.ssid, l.ssid);
	zassert_str_equal(drv.psk, l.password);
}

/* The driver refuses a join while it has the old one. The new join waits for its end. */
ZTEST(wifi_port, test_from_one_network_to_another)
{
	joined(1U);
	zassert_ok(port->join(&cafe, 2U));
	zassert_equal(drv.connects, 1U, "not yet");
	zassert_equal(drv.disconnects, 1U);
	run(100U);
	zassert_equal(drv.connects, 2U);
	zassert_str_equal(drv.ssid, "Cafe");
	zassert_equal(seen.count, 0U, "the old join gives no event");
	fake_joined();
	run(100U);
	expect(WE_JOINED, 2U);
}

ZTEST(wifi_port, test_a_new_join_during_a_join)
{
	zassert_ok(port->join(&home, 1U));
	zassert_ok(port->join(&cafe, 2U));
	fake_joined(); /* the old one, at the last moment */
	k_msleep(1);
	zassert_equal(seen.count, 0U);
	run(100U);
	zassert_equal(drv.connects, 2U);
	zassert_str_equal(drv.ssid, "Cafe");
	zassert_equal(seen.count, 0U);
}

ZTEST(wifi_port, test_leave)
{
	joined(1U);
	zassert_ok(port->join(NULL, 0U));
	zassert_equal(port->address(), 0U);
	run(5000U);
	zassert_false(dhcp_runs());
	zassert_equal(drv.connects, 1U);
	zassert_equal(seen.count, 0U);
	zassert_ok(port->join(NULL, 0U));
	zassert_equal(drv.disconnects, 1U, "nothing to leave");
}

/* The driver did not tell the end, and still has the old join. It tells the refusal in the return
 * value and in an event, which comes before the return or after it. */
static void never_ends(int early)
{
	joined(1U);
	drv.early = early;
	drv.silent = true;
	zassert_ok(port->join(&cafe, 2U));
	run(1500U);
	zassert_equal(drv.connects, 1U);
	run(1000U);
	zassert_equal(drv.connects, 2U, "it was refused");
	zassert_equal(drv.disconnects, 2U);
	drv.silent = false;
	drv.early = -1;
	run(5000U);
	zassert_equal(drv.connects, 4U, "after the end of the second refusal: %u", drv.connects);
	zassert_equal(drv.state, F_CONNECTING);
	zassert_equal(seen.count, 0U, "event %d", (int)seen.event[0]);
	fake_failed(WIFI_STATUS_CONN_FAIL);
	run(100U);
	zassert_equal(seen.count, 0U, "the refusal of the driver was no try");
	fake_failed(WIFI_STATUS_CONN_FAIL);
	run(100U);
	zassert_equal(seen.count, 0U);
	fake_failed(WIFI_STATUS_CONN_FAIL);
	run(100U);
	expect(WE_REFUSED, 2U);
}
ZTEST(wifi_port, test_an_end_that_never_comes) { never_ends(-1); }
ZTEST(wifi_port, test_an_end_that_never_comes_early) { never_ends(0); }

ZTEST(wifi_port, test_a_driver_that_cannot_start_the_join)
{
	drv.connect_rc = -EAGAIN;
	zassert_ok(port->join(&home, 1U));
	run(1100U);
	zassert_equal(drv.connects, 3U, "again after 500 ms: %u", drv.connects);
	zassert_equal(seen.count, 0U);
	drv.connect_rc = 0;
	run(600U);
	zassert_equal(drv.state, F_CONNECTING);
	zassert_str_equal(drv.psk, "home password");
}

/* ---- why a join failed ---- */

ZTEST(wifi_port, test_a_wrong_password)
{
	zassert_ok(port->join(&home, 3U));
	fake_failed(WIFI_STATUS_CONN_WRONG_PASSWORD);
	run(5000U);
	expect(WE_REFUSED, 3U);
	zassert_equal(drv.connects, 1U);
}

ZTEST(wifi_port, test_a_network_that_is_not_there)
{
	zassert_ok(port->join(&home, 3U));
	for (uint32_t i = 1U; i <= 3U; i++) {
		zassert_equal(seen.count, 0U, "one lost beacon is no answer");
		zassert_equal(drv.connects, i);
		fake_failed(WIFI_STATUS_CONN_AP_NOT_FOUND);
		run(100U);
	}
	run(5000U);
	expect(WE_NOT_FOUND, 3U);
	zassert_equal(drv.connects, 3U);
}

/* The router ends the link before there is an address. */
ZTEST(wifi_port, test_a_loss_before_the_address)
{
	joined(3U);
	for (uint32_t i = 2U; i <= 3U; i++) {
		fake_lost();
		run(100U);
		zassert_equal(drv.connects, i, "again");
		zassert_str_equal(drv.psk, "home password");
		zassert_equal(seen.count, 0U);
		fake_joined();
		run(100U);
		expect(WE_JOINED, 3U);
	}
	fake_lost();
	run(5000U);
	expect(WE_LOST, 3U);
	zassert_equal(drv.connects, 3U);
}

/* The driver tells the end of the link when there is no link yet. */
ZTEST(wifi_port, test_a_loss_during_the_join)
{
	zassert_ok(port->join(&home, 3U));
	wifi_mgmt_raise_disconnect_result_event(drv_sta, 0);
	drv.state = F_STARTED;
	run(100U);
	zassert_equal(drv.connects, 2U);
	zassert_equal(seen.count, 0U);
}

/* A device that is not set up can have power for a month. */
ZTEST(wifi_port, test_a_join_after_a_month)
{
	joined(1U);
	zassert_ok(port->join(NULL, 0U));
	run(100U);
	k_sleep(K_HOURS(24 * 30));
	seen.count = 0U;
	zassert_ok(port->join(&home, 2U));
	run(100U);
	zassert_equal(drv.connects, 2U);
}

ZTEST(wifi_port, test_a_failure_without_a_reason)
{
	zassert_ok(port->join(&home, 3U));
	fake_failed(WIFI_STATUS_CONN_TIMEOUT);
	run(100U);
	zassert_equal(drv.connects, 2U);
	fake_failed(WIFI_STATUS_CONN_FAIL);
	run(100U);
	zassert_equal(drv.connects, 3U);
	zassert_str_equal(drv.psk, "home password");
	zassert_equal(seen.count, 0U);
	fake_failed(WIFI_STATUS_CONN_FAIL);
	run(5000U);
	expect(WE_REFUSED, 3U);
	zassert_equal(drv.connects, 3U);

	zassert_ok(port->join(&home, 4U));
	fake_failed(WIFI_STATUS_CONN_FAIL);
	run(100U);
	zassert_equal(seen.count, 0U, "each join has its own tries");
}

ZTEST(wifi_port, test_a_result_before_the_call_returns)
{
	drv.early = WIFI_STATUS_CONN_SUCCESS;
	zassert_ok(port->join(&home, 1U));
	run(100U);
	expect(WE_JOINED, 1U);
	zassert_true(dhcp_runs());
	zassert_ok(port->join(NULL, 0U));
	run(100U);
	drv.early = WIFI_STATUS_CONN_AP_NOT_FOUND;
	zassert_ok(port->join(&home, 2U));
	run(100U);
	fake_failed(WIFI_STATUS_CONN_AP_NOT_FOUND);
	run(100U);
	fake_failed(WIFI_STATUS_CONN_AP_NOT_FOUND);
	run(100U);
	expect(WE_NOT_FOUND, 2U);
	zassert_equal(drv.connects, 4U);
}

/* An address of the old join, or of the setup network, is no news. */
ZTEST(wifi_port, test_an_address_without_a_join)
{
	net_mgmt_event_notify(NET_EVENT_IPV4_DHCP_BOUND, drv_sta);
	k_msleep(1);
	zassert_equal(seen.count, 0U);
	joined(1U);
	net_mgmt_event_notify(NET_EVENT_IPV4_DHCP_BOUND, drv_ap);
	k_msleep(1);
	zassert_equal(seen.count, 0U);
	wifi_mgmt_raise_connect_result_event(drv_sta, WIFI_STATUS_CONN_FAIL);
	k_msleep(1);
	zassert_equal(seen.count, 0U, "a late result");
}

/* ---- the start and the scan ---- */

static void wait(void) { seen.waits++; }

ZTEST(wifi_port, test_on)
{
	int64_t from = k_uptime_get();

	zassert_ok(port->on(wait));
	zassert_within(k_uptime_get() - from, 330, 60);
	zassert_true(seen.waits >= 8U);
	seen.count = 0U;
	drv.scan_rc = -EIO;
	zassert_equal(port->on(wait), -EIO);
	drv.scan_rc = 0;
	drv.no_scan = true;
	from = k_uptime_get();
	zassert_ok(port->on(wait), "the radio runs");
	zassert_within(k_uptime_get() - from, 5000, 2600);
	zassert_true(k_uptime_get() - from >= 5000);
}

ZTEST(wifi_port, test_scan)
{
	static const struct {
		enum wifi_security_type type;
		uint8_t is;
	} types[] = {{WIFI_SECURITY_TYPE_NONE, WS_OPEN},
		     {WIFI_SECURITY_TYPE_PSK, WS_PERSONAL},
		     {WIFI_SECURITY_TYPE_SAE, WS_PERSONAL},
		     {WIFI_SECURITY_TYPE_WPA_AUTO_PERSONAL, WS_PERSONAL},
		     {WIFI_SECURITY_TYPE_WEP, WS_UNSUPPORTED},
		     {WIFI_SECURITY_TYPE_WPA_PSK, WS_UNSUPPORTED},
		     {WIFI_SECURITY_TYPE_EAP, WS_UNSUPPORTED}};

	zassert_ok(port->scan());
	for (size_t i = 0U; i < ARRAY_SIZE(types); i++) {
		fake_net("net", 3U, -40 - (int)i, types[i].type);
	}
	zassert_equal(seen.nets, ARRAY_SIZE(types));
	for (size_t i = 0U; i < ARRAY_SIZE(types); i++) {
		zassert_equal(seen.net[i].security, types[i].is, "%u", (uint32_t)i);
		zassert_equal(seen.net[i].rssi, -40 - (int)i);
		zassert_str_equal(seen.net[i].ssid, "net");
	}
	seen.nets = 0U;
	fake_net("a\0b", 3U, -40, WIFI_SECURITY_TYPE_PSK);
	fake_net("12345678901234567890123456789012", 40U, -40, WIFI_SECURITY_TYPE_PSK);
	zassert_equal(seen.nets, 0U, "no such names");
	fake_net("12345678901234567890123456789012", 32U, -40, WIFI_SECURITY_TYPE_PSK);
	zassert_equal(seen.nets, 1U);
	zassert_str_equal(seen.net[0].ssid, "12345678901234567890123456789012");
	run(400U);
	expect(WE_SCAN_DONE, 0U);
	drv.scan_rc = -EIO;
	zassert_equal(port->scan(), -EIO);
}

/* The driver cannot scan while it leaves a network. */
ZTEST(wifi_port, test_scan_while_it_leaves)
{
	joined(1U);
	zassert_ok(port->join(NULL, 0U));
	zassert_ok(port->scan());
	zassert_equal(drv.scans, 0U);
	run(400U);
	zassert_equal(drv.scans, 1U);
	expect(WE_SCAN_DONE, 0U);

	joined(2U);
	drv.scan_rc = -EIO;
	zassert_ok(port->join(NULL, 0U));
	zassert_ok(port->scan());
	run(200U);
	expect(WE_SCAN_DONE, 0U); /* so that the page does not wait */
}

ZTEST(wifi_port, test_off)
{
	joined(1U);
	zassert_ok(port->join(NULL, 0U));
	zassert_ok(port->scan());
	zassert_ok(port->off());
	run(5000U);
	zassert_equal(seen.stops, 1U);
	zassert_equal(drv.scans, 0U, "a scan would start the radio again");
	zassert_equal(drv.connects, 1U);
}

ZTEST(wifi_port, test_mac)
{
	static const uint8_t want[6] = {2, 0, 0, 0, 0, 1};
	uint8_t got[6];

	port->mac(got);
	zassert_mem_equal(got, want, sizeof(got));
}

/* ---- the setup network ---- */

static bool has_address(void)
{
	struct net_in_addr a = {.s_addr = IP(192, 168, 4, 1)};
	struct net_if *iface = NULL;

	return (net_if_ipv4_addr_lookup(&a, &iface) != NULL) && (iface == drv_ap);
}

static bool server_runs(void)
{
	struct net_in_addr first = {.s_addr = IP(192, 168, 4, 2)};
	int rc = net_dhcpv4_server_start(drv_ap, &first);

	if (rc == 0) {
		(void)net_dhcpv4_server_stop(drv_ap);
	}
	return rc == -EALREADY;
}

ZTEST(wifi_port, test_the_setup_network)
{
	zassert_equal_ptr(port->ap_iface(), drv_ap);
	zassert_ok(port->ap("Lumnal-ABCDEF", "PASSPHRASEOF2345"));
	zassert_true(drv.ap);
	zassert_str_equal(drv.ssid, "Lumnal-ABCDEF");
	zassert_str_equal(drv.psk, "PASSPHRASEOF2345");
	zassert_equal(drv.security, WIFI_SECURITY_TYPE_PSK);
	zassert_true(has_address());
	zassert_true(server_runs());
	zassert_ok(port->ap(NULL, NULL));
	zassert_false(drv.ap);
	zassert_false(has_address(), "the network of the user cannot reach the address");
	zassert_false(server_runs());

	drv.ap_rc = -EIO;
	zassert_equal(port->ap("Lumnal-ABCDEF", "PASSPHRASEOF2345"), -EIO);
	zassert_false(has_address());
	zassert_false(server_runs());
	drv.ap_rc = 0;
	zassert_ok(port->ap("Lumnal-ABCDEF", "PASSPHRASEOF2345"), "and again");

	/* a stop that fails is not the end of it */
	drv.ap_stop_rc = -EIO;
	zassert_equal(port->ap(NULL, NULL), -EIO);
	run(100U);
	zassert_true(drv.ap);
	drv.ap_stop_rc = 0;
	run(100U);
	zassert_false(drv.ap);
}

ZTEST(wifi_port, test_one_client)
{
	zassert_ok(port->ap("Lumnal-ABCDEF", "PASSPHRASEOF2345"));
	fake_client(1U, true);
	fake_client(1U, true);
	run(100U);
	zassert_equal(seen.aways, 0U);
	for (uint8_t i = 2U; i < 8U; i++) {
		fake_client(i, true);
	}
	run(100U);
	zassert_equal(seen.aways, 4U, "as many as the driver accepts");
	for (uint8_t i = 0U; i < 4U; i++) {
		zassert_equal(seen.away[i], i + 2U);
	}
	fake_client(2U, false);
	run(100U);
	fake_client(3U, true);
	run(100U);
	zassert_equal(seen.aways, 5U, "the first one is still there");
	fake_client(1U, false);
	fake_client(4U, true);
	run(100U);
	zassert_equal(seen.aways, 5U, "its place is free");
	zassert_true(server_runs());
}

/* The event of a client that left can be lost. */
ZTEST(wifi_port, test_a_client_without_an_end)
{
	zassert_ok(port->ap("Lumnal-ABCDEF", "PASSPHRASEOF2345"));
	fake_client(1U, true);
	run(100U);
	drv.event_lost = true;
	run(100U);
	fake_client(2U, true);
	run(100U);
	zassert_equal(seen.aways, 0U, "the place is free");
}

/* A client that comes at the end of the setup network has no effect on the next one. */
ZTEST(wifi_port, test_a_client_after_the_end)
{
	zassert_ok(port->ap("Lumnal-ABCDEF", "PASSPHRASEOF2345"));
	fake_client(1U, true);
	fake_client(2U, true);
	fake_client(1U, false);
	zassert_ok(port->ap(NULL, NULL));
	run(100U);
	zassert_equal(seen.aways, 0U);
	zassert_false(server_runs());
}

static uint32_t lease(uint8_t mac_end)
{
	uint8_t mac[6] = {2, 0, 0, 0, 1, mac_end};
	uint32_t got = 0U;

	net_if_dormant_on(drv_sta);
	(void)net_if_down(drv_sta);
	(void)net_if_set_link_addr(drv_sta, mac, sizeof(mac), NET_LINK_ETHERNET);
	(void)net_if_up(drv_sta);
	net_if_dormant_off(drv_sta);
	net_dhcpv4_start(drv_sta);
	for (int i = 0; (i < 200) && (drv_sta->config.dhcpv4.state != NET_DHCPV4_BOUND); i++) {
		port->pass();
		k_msleep(50);
	}
	if (drv_sta->config.dhcpv4.state == NET_DHCPV4_BOUND) {
		got = drv_sta->config.dhcpv4.requested_ip.s_addr;
	}
	net_dhcpv4_stop(drv_sta);
	return got;
}

/* The real DHCP client of Zephyr, on the other interface, takes the place of the phone. */
ZTEST(wifi_port, test_the_next_client_gets_the_address)
{
	zassert_ok(port->ap("Lumnal-ABCDEF", "PASSPHRASEOF2345"));
	drv.bridge = true;
	fake_client(1U, true);
	zassert_equal(lease(1U), IP(192, 168, 4, 2));
	zassert_equal(lease(2U), 0U, "the lease of the first one is for a day");
	fake_client(1U, false);
	fake_client(2U, true);
	run(100U);
	zassert_equal(lease(2U), IP(192, 168, 4, 2));
}

static void before(void *unused)
{
	static uint8_t mac[6] = {2, 0, 0, 0, 0, 1};

	ARG_UNUSED(unused);
	port = wifi_port_get();
	drv.silent = false;
	(void)port->join(NULL, 0U);
	run(200U);
	(void)port->ap(NULL, NULL);
	fake_driver_reset();
	run(2500U);
	(void)net_if_down(drv_sta);
	(void)net_if_set_link_addr(drv_sta, mac, sizeof(mac), NET_LINK_ETHERNET);
	(void)net_if_up(drv_sta);
	(void)memset(&seen, 0, sizeof(seen));
}

ZTEST_SUITE(wifi_port, NULL, NULL, before, NULL, NULL);
