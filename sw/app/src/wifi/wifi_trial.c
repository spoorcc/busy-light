/* SPDX-License-Identifier: Apache-2.0 */
/* See wifi_trial.h. CONFIG_LUMNAL_TRIAL_LIMIT: on is the limited mode, off only reads. */
#include "net/net_server.h"
#include "wifi_trial.h"

#include <string.h>

#include <esp_wifi.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/net/net_if.h>
#include <zephyr/net/net_mgmt.h>
#include <zephyr/net/socket.h>
#include <zephyr/net/wifi_mgmt.h>
#include <zephyr/random/random.h>

LOG_MODULE_REGISTER(trial, LOG_LEVEL_INF);

#define LIMIT 72
#define CYCLES 50U
#define CYCLE_MS 60000U

volatile int trial_mark;
static void tell(struct k_timer *t)
{
	ARG_UNUSED(t);
	extern int esp_rom_printf(const char *fmt, ...);
	k_tid_t me = k_current_get(); /* the thread that the timer interrupted */

	esp_rom_printf("TRIAL mark %d, runs: %s prio %d\n", trial_mark, k_thread_name_get(me),
		       k_thread_priority_get(me));
}
static K_TIMER_DEFINE(teller, tell, NULL);
static bool begun;
static bool limited = IS_ENABLED(CONFIG_LUMNAL_TRIAL_LIMIT);
static uint32_t errors;
static uint32_t raised;

static void look(const char *what)
{
	int8_t p = -1;
	esp_err_t rc = esp_wifi_get_max_tx_power(&p);

	LOG_INF("TRIAL power after %s: rc %d value %d", what, (int)rc, (int)p);
	if (!limited || (rc != ESP_OK) || (p <= LIMIT)) {
		return;
	}
	raised++;
	rc = esp_wifi_set_max_tx_power(LIMIT);
	(void)esp_wifi_get_max_tx_power(&p);
	LOG_WRN("TRIAL corrected after %s: rc %d value %d", what, (int)rc, (int)p);
	if ((rc != ESP_OK) || (p > LIMIT)) {
		errors++;
	}
}

static void one(const char *name, esp_err_t rc)
{
	if (rc != ESP_OK) {
		errors++;
	}
	LOG_INF("TRIAL call %s: %d", name, (int)rc);
}

void trial_before(const char *what)
{
	wifi_mode_t mode = ESP32_WIFI_MODE_NULL;
	int8_t p = -1;

	if (begun) {
		return;
	}
	begun = true;
	(void)esp_wifi_get_mode(&mode);
	LOG_INF("TRIAL begin before %s, mode %d", what, (int)mode);
	if (!limited) {
		return;
	}
	one("stop", esp_wifi_stop());
	if (CONFIG_LUMNAL_TRIAL_ORDER >= 1) {
		one("mode both", esp_wifi_set_mode(ESP32_WIFI_MODE_APSTA));
	}
	if (CONFIG_LUMNAL_TRIAL_ORDER == 2) {
		LOG_INF("TRIAL protocol g+n station %d, access point %d",
			(int)esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N),
			(int)esp_wifi_set_protocol(WIFI_IF_AP, WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N));
	}
	one("no 11b station", esp_wifi_config_11b_rate(WIFI_IF_STA, true));
	one("no 11b access point", esp_wifi_config_11b_rate(WIFI_IF_AP, true));
	if (CONFIG_LUMNAL_TRIAL_ORDER >= 1) {
		one("mode station", esp_wifi_set_mode(ESP32_WIFI_MODE_STA));
	}
	one("start", esp_wifi_start());
	one("set power", esp_wifi_set_max_tx_power(LIMIT));
	one("get power", esp_wifi_get_max_tx_power(&p));
	LOG_INF("TRIAL begin done, value %d", (int)p);
}

void trial_after(const char *what, int rc)
{
	if (rc != 0) {
		LOG_WRN("TRIAL driver %s: %d", what, rc);
	}
	look(what);
}

void trial_stopped(void) { begun = false; }

/* The server must not have an open port when the radio stops: it loops (found in this trial). */
static int stop_all(int (*off)(void))
{
	net_server_mode(NET_OFF, NULL, 0U);
	k_msleep(500);
	return off();
}

static int ap_on(void)
{
	static char password[17];
	const char *const name =
	    limited ? "trial-limited" : "trial-full";
	struct wifi_connect_req_params p = {.ssid = (const uint8_t *)name,
					    .ssid_length = (uint8_t)strlen(name),
					    .psk = (const uint8_t *)password,
					    .psk_length = 16U,
					    .security = WIFI_SECURITY_TYPE_PSK,
					    .channel = 1U};

	for (size_t i = 0U; i < 16U; i++) {
		password[i] = (char)('a' + (sys_rand32_get() % 26U));
	}
	LOG_INF("TRIAL key %s %s", name, password); /* a new one each time, only for the trial */
	return net_mgmt(NET_REQUEST_WIFI_AP_ENABLE, net_if_get_wifi_sap(), &p, sizeof(p));
}

static int ap_off(void)
{
	return net_mgmt(NET_REQUEST_WIFI_AP_DISABLE, net_if_get_wifi_sap(), NULL, 0U);
}

/* Messages for everyone on the access point, one after the other: their time on the air shows the speed. */
static void send_to_all(void)
{
	static uint8_t message[1400];
	static int fd = -1;
	static uint32_t number;
	static uint32_t sent;
	struct net_sockaddr_in to = {.sin_family = NET_AF_INET, .sin_port = net_htons(7777)};
	uint32_t begin = k_uptime_get_32();
	int on = 1;

	if (fd < 0) {
		struct net_in_addr own;
		struct net_in_addr mask;

		(void)net_addr_pton(NET_AF_INET, "192.168.77.1", &own);
		(void)net_addr_pton(NET_AF_INET, "255.255.255.0", &mask);
		(void)net_if_ipv4_addr_add(net_if_get_wifi_sap(), &own, NET_ADDR_MANUAL, 0U);
		(void)net_if_ipv4_set_netmask_by_addr(net_if_get_wifi_sap(), &own, &mask);
		fd = zsock_socket(NET_AF_INET, NET_SOCK_DGRAM, NET_IPPROTO_UDP);
		(void)zsock_setsockopt(fd, ZSOCK_SOL_SOCKET, ZSOCK_SO_BROADCAST, &on, sizeof(on));
	}
	(void)net_addr_pton(NET_AF_INET, "192.168.77.255", &to.sin_addr);
	while ((k_uptime_get_32() - begin) < 300U) {
		message[0] = limited ? 1U : 0U;
		(void)memcpy(&message[4], &number, sizeof(number));
		if (zsock_sendto(fd, message, sizeof(message), 0, (struct net_sockaddr *)&to,
				 sizeof(to)) > 0) {
			number++;
			sent++;
		} else {
			if (sent == 0U) {
				LOG_WRN("TRIAL send: %d", errno);
			}
			k_msleep(1);
		}
	}
}

bool trial_holds_join(void) { return IS_ENABLED(CONFIG_LUMNAL_TRIAL_AIR); }

/* Full and limited in turn, 20 s each, only the access point and scans, for a receiver near it. */
static void air(int (*off)(void), int (*scan)(void))
{
	static uint32_t turn_ms;
	static uint32_t scan_ms;
	uint32_t now = k_uptime_get_32();

	if ((turn_ms == 0U) || ((now - turn_ms) > 25000U)) {
		turn_ms = now;
		limited = !limited;
		LOG_INF("TRIAL air stop: %d, next limited %d", stop_all(off), limited);
		begun = false;
		if (!limited) { /* the setting can stay: put it back */
			one("stop", esp_wifi_stop());
			one("11b station", esp_wifi_config_11b_rate(WIFI_IF_STA, false));
			one("11b access point", esp_wifi_config_11b_rate(WIFI_IF_AP, false));
			one("start", esp_wifi_start());
			one("power", esp_wifi_set_max_tx_power(80));
			begun = true;
		}
		trial_before("access point");
		trial_after("access point on", ap_on());
		scan_ms = now;
	} else if ((now - scan_ms) > 60000U) {
		scan_ms = now;
		(void)scan();
	} else {
		send_to_all();
	}
}

void trial_pass(bool has_address, int (*off)(void), int (*scan)(void))
{
	static enum { ONLINE, AP, PAUSE, CYCLE, DONE } step;
	static uint32_t since;
	static uint32_t n;
	static uint32_t slowest;
	static bool was;
	uint32_t now = k_uptime_get_32();

	if (trial_holds_join()) {
		air(off, scan);
		return;
	}
	if (since == 0U) {
		k_timer_start(&teller, K_SECONDS(20), K_SECONDS(20));
		since = now;
	}
	if (has_address != was) {
		was = has_address;
		if (step != CYCLE) {
			since = now;
		}
	}
	if (step == ONLINE) {
		if (has_address && ((now - since) > CONFIG_LUMNAL_TRIAL_AP_MS / 3U)) {
			trial_before("access point");
			trial_after("access point on", ap_on());
			step = AP;
			since = now;
		}
	} else if (step == AP) {
		if ((now - since) > CONFIG_LUMNAL_TRIAL_AP_MS) {
			trial_after("access point off", ap_off());
			step = PAUSE;
			since = now;
		}
	} else if (step == PAUSE) {
		if ((now - since) > 5000U) {
			LOG_INF("TRIAL cycle 1 begins");
			LOG_INF("TRIAL cycle 1 stop: %d", stop_all(off));
			step = CYCLE;
			since = now;
		}
	} else if (step == CYCLE) {
		if (has_address && ((now - since) > 1000U)) {
			n++;
			slowest = MAX(slowest, now - since);
			look("join");
			LOG_INF("TRIAL cycle %u joined after %u ms", n, now - since);
		} else if ((now - since) > CYCLE_MS) {
			n++;
			errors++;
			LOG_ERR("TRIAL cycle %u no address", n);
		} else {
			return;
		}
		if (n < CYCLES) {
			int rc = stop_all(off);

			LOG_INF("TRIAL cycle %u stop: %d", n + 1U, rc);
			since = now;
		} else {
			step = DONE;
			LOG_INF("TRIAL DONE limit %d, cycles %u, errors %u, raised %u, slowest %u ms",
				limited, n, errors, raised, slowest);
		}
	} else {
		/* stays online */
	}
}
