/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The radio of the simulation (plan 39 section 6.2; native_sim only): the networks of sim_wifi.c.
 * As with the chip, an event can arrive after its join is over. The addresses are those of the PC.
 */
#include <cmdline.h>
#include <string.h>

#include <nsi_host_trampolines.h>
#include <soc.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/net/net_ip.h>

#include "sim/sim_wifi.h"
#include "wifi_port_sim.h"
#include "wifi_store.h"

LOG_MODULE_REGISTER(wifi_sim, LOG_LEVEL_INF);

#define SCAN_MS 200
#define JOIN_MS 150
#define ADDRESS_MS 50
#define LEAVE_MS 30 /* the event of the old network arrives after the start of the new join */
#define PASS_MS 20
#define LOOPBACK 0x7F000001U

static K_MUTEX_DEFINE(lock);
static bool new_device;	 /* --new */
static bool first_start; /* the identity is new */

/* Under the lock. */
static struct {
	struct wifi_login login;
	uint32_t attempt;
	uint32_t left; /* the attempt of the network that it left; 0: none */
	bool joined;
	bool address;
} now;

static void join_work(struct k_work *work);
static void address_work(struct k_work *work);
static void leave_work(struct k_work *work);
static void scan_work(struct k_work *work);
static K_WORK_DELAYABLE_DEFINE(join_later, join_work);
static K_WORK_DELAYABLE_DEFINE(address_later, address_work);
static K_WORK_DELAYABLE_DEFINE(leave_later, leave_work);
static K_WORK_DELAYABLE_DEFINE(scan_later, scan_work);

static void take(void) { (void)k_mutex_lock(&lock, K_FOREVER); }
static void give(void) { (void)k_mutex_unlock(&lock); }

/* ---- the answers of the radio, on the work queue ---- */

static void join_work(struct k_work *work)
{
	enum wifi_event e;
	uint32_t attempt;

	ARG_UNUSED(work);
	take();
	e = sim_wifi_join(&now.login);
	now.joined = e == WE_JOINED;
	attempt = now.attempt;
	give();
	if (e == WE_JOINED) {
		(void)k_work_schedule(&address_later, K_MSEC(ADDRESS_MS));
	}
	wifi_thread_event(e, attempt);
}

static void address_work(struct k_work *work)
{
	struct sim_wifi_net there;
	uint32_t attempt;
	bool good;

	ARG_UNUSED(work);
	take();
	good = now.joined && sim_wifi_find(now.login.ssid, &there) && (there.mode == SIM_WIFI_OK);
	now.address = good;
	attempt = now.attempt;
	give();
	if (good) {
		wifi_thread_event(WE_ADDRESS, attempt);
	}
}

static void leave_work(struct k_work *work)
{
	uint32_t attempt;

	ARG_UNUSED(work);
	take();
	attempt = now.left;
	give();
	wifi_thread_event(WE_LOST, attempt);
}

static void find_all(void)
{
	struct sim_wifi_net there;

	for (size_t i = 0U; sim_wifi_get(i, &there); i++) {
		if (there.mode != SIM_WIFI_GONE) {
			wifi_thread_found(&there.net);
		}
	}
}

static void scan_work(struct k_work *work)
{
	ARG_UNUSED(work);
	find_all();
	wifi_thread_event(WE_SCAN_DONE, 0U);
}

void wifi_port_sim_set_up(void)
{
	struct wifi_setup s = {.login = {SIM_WIFI_HOME, SIM_WIFI_PASSWORD, WS_PERSONAL}};
	struct wifi_login there;
	int rc;

	/* After a reset, which starts the program again, the device stays as the reset left it. */
	if (new_device || !first_start || (nsi_host_getenv("NATIVE_SIM_RESET_CAUSE") != NULL) ||
	    (wifi_store_load(&there) != WB_EMPTY)) {
		return;
	}
	rc = wifi_store_prepare(&s, SIM_WIFI_WEB_PASSWORD);
	rc = (rc == 0) ? wifi_store_save_setup(&s) : rc;
	if (rc != 0) {
		LOG_ERR("no network for the simulation: %d", rc);
	}
}

static int sim_on(void (*pass)(void))
{
	for (int32_t t = 0; t < SCAN_MS; t += PASS_MS) {
		pass();
		k_msleep(PASS_MS);
	}
	find_all();
	first_start = true;
	return 0;
}

void wifi_port_sim_changed(void)
{
	struct sim_wifi_net there;
	uint32_t attempt = 0U;

	take();
	if (now.joined && sim_wifi_find(now.login.ssid, &there) && (there.mode != SIM_WIFI_OK)) {
		attempt = now.attempt;
		now.joined = false;
		now.address = false;
	}
	give();
	if (attempt != 0U) {
		wifi_thread_event(WE_LOST, attempt);
	}
}

/* ---- the port ---- */

/* The network that it leaves gives an event later. */
static void leave(void)
{
	(void)k_work_cancel_delayable(&join_later);
	(void)k_work_cancel_delayable(&address_later);
	if (now.joined) {
		now.left = now.attempt;
		(void)k_work_schedule(&leave_later, K_MSEC(LEAVE_MS));
	}
	now.joined = false;
	now.address = false;
}

static int sim_join(const struct wifi_login *login, uint32_t attempt)
{
	take();
	leave();
	now.attempt = attempt;
	if (login != NULL) {
		now.login = *login;
		(void)k_work_schedule(&join_later, K_MSEC(JOIN_MS));
	}
	give();
	return 0;
}

/* The mode has no other effect here. power_cap_zephyr.c writes it in the log. */
static void sim_full(bool full) { ARG_UNUSED(full); }

static bool sim_ap_there(void) { return true; }

static int sim_off(void) { return sim_join(NULL, 0U); }

static void sim_pass(void) {}

static int sim_scan(void)
{
	(void)k_work_schedule(&scan_later, K_MSEC(SCAN_MS));
	return 0;
}

static int sim_ap(const char *ssid, const char *password)
{
	ARG_UNUSED(password);
	LOG_INF("setup network: %s", (ssid != NULL) ? ssid : "off");
	return 0;
}

/* The setup network is the loopback of the PC. */
static struct net_if *sim_ap_iface(void) { return NULL; }

static uint32_t sim_address(void)
{
	bool there;

	take();
	there = now.address;
	give();
	return there ? net_htonl(LOOPBACK) : 0U;
}

static uint32_t sim_time_server(void) { return 0U; }

static void sim_mac(uint8_t to[6])
{
	static const uint8_t mac[6] = {0x02, 0x00, 0x00, 0x51, 0x4D, 0x01};

	(void)memcpy(to, mac, sizeof(mac));
}

const struct wifi_port *wifi_port_get(void)
{
	static const struct wifi_port port = {.full = sim_full,
					      .on = sim_on,
					      .off = sim_off,
					      .pass = sim_pass,
					      .scan = sim_scan,
					      .ap = sim_ap,
					      .ap_there = sim_ap_there,
					      .ap_iface = sim_ap_iface,
					      .join = sim_join,
					      .address = sim_address,
					      .time_server = sim_time_server,
					      .mac = sim_mac};

	return &port;
}

static void add_options(void)
{
	static struct args_struct_t options[] = {
	    {.option = "new",
	     .is_switch = true,
	     .type = 'b',
	     .dest = &new_device,
	     .descript = "A new device: it is not set up, and it opens the setup network"},
	    ARG_TABLE_ENDMARKER};

	native_add_command_line_opts(options);
}
NATIVE_TASK(add_options, PRE_BOOT_1, 1);
