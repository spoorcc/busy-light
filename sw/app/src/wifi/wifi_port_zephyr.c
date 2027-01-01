/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The radio of the chip (SYS-012, SYS-013, SW-030; ADR-0039; plan 39 sections 4.2 and 4.3), through
 * wifi_mgmt of Zephyr. The driver refuses a join while it still has the old one, and tells the end
 * of the old one later. So an event only changes the state here, and pass(), in the Wi-Fi thread,
 * does what is then possible. The handlers run in the thread of net_mgmt.
 */
#include <errno.h>
#include <string.h>

#include <mbedtls/platform_util.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/net/net_if.h>

/* these need net_if.h before them */
#include <zephyr/net/dhcpv4.h>
#include <zephyr/net/dhcpv4_server.h>
#include <zephyr/net/net_ip.h>
#include <zephyr/net/net_mgmt.h>
#include <zephyr/net/wifi_mgmt.h>

#include "event_log.h"
#include "net/setup_net.h"
#include "power_cap_zephyr.h"
#include "radio_limit.h"
#include "wifi_port.h"
#include "wifi_radio.h"

LOG_MODULE_REGISTER(wifi_port, LOG_LEVEL_INF);

#define ON_MS 5000
#define ON_LOOK_MS 20
#define LEAVE_MS 2000U /* the driver did not tell the end */
#define AGAIN_MS 500U  /* the driver could not start the join */
#define TRIES 3U       /* a join often fails one time without a reason */
#define SETUP_CHANNEL 1U
#define MAC_LEN 6U
#define NO_RESULT (-1)
#define AWAY_MAX 4U /* the driver accepts 5 clients; one stays */

enum link { L_IDLE, L_JOINING, L_UP, L_LEAVING };

static K_MUTEX_DEFINE(lock);

/* Under the lock. */
static enum link link;
static uint32_t link_ms; /* since when it leaves, or since when the driver could not start a join */
static struct wifi_login want;
static bool wanted;   /* a join that did not start yet */
static bool rest;     /* the driver could not start it: not at once again */
static bool starting; /* the driver tells a refusal two times: as an event, and to the caller */
static int early;     /* the result of a join that came in this time; NO_RESULT: none */
static bool refused;  /* the event of a refusal comes later */
static uint8_t tries;
static uint32_t attempt;
static bool dhcp_wanted;
static bool has_address; /* since the join */
static bool scan_done;
static bool scan_later;
static struct {
	bool there;
	uint8_t mac[MAC_LEN];
	uint8_t away[AWAY_MAX][MAC_LEN];
	size_t away_count;
	bool left; /* the next client must get the address */
} client;

static const struct radio_limit_calls radio = {wifi_radio_stop, wifi_radio_no_11b, wifi_radio_start,
					       wifi_radio_set_power, wifi_radio_get_power};

/* Only the Wi-Fi thread, and before it on(). */
static struct radio_limit limit = {.calls = &radio,
				   .full = !IS_ENABLED(CONFIG_LUMNAL_RADIO_LIMIT)};
static bool ap_stays; /* the driver did not stop the setup network */
static bool dhcp_on;
static bool ap_on;

static void take(void) { (void)k_mutex_lock(&lock, K_FOREVER); }
static void give(void) { (void)k_mutex_unlock(&lock); }

static struct net_if *sta(void) { return net_if_get_wifi_sta(); }
static struct net_if *ap_iface(void) { return net_if_get_wifi_sap(); }

static uint32_t sta_address(void)
{
	const struct net_in_addr *a = net_if_ipv4_get_global_addr(sta(), NET_ADDR_PREFERRED);

	return (a != NULL) ? a->s_addr : 0U;
}

/* ---- the events, in the thread of net_mgmt ---- */

static uint8_t security_of(enum wifi_security_type type)
{
	switch (type) {
	case WIFI_SECURITY_TYPE_NONE:
		return WS_OPEN;
	case WIFI_SECURITY_TYPE_PSK:
	case WIFI_SECURITY_TYPE_SAE:
	case WIFI_SECURITY_TYPE_WPA_AUTO_PERSONAL:
		return WS_PERSONAL;
	default:
		return WS_UNSUPPORTED;
	}
}

static void found(const struct wifi_scan_result *r)
{
	struct wifi_net net = {.rssi = r->rssi, .security = security_of(r->security)};

	/* A name with a zero byte is not shown. */
	if ((r->ssid_length > WIFI_SSID_MAX) || (memchr(r->ssid, 0, r->ssid_length) != NULL)) {
		return;
	}
	(void)memcpy(net.ssid, r->ssid, r->ssid_length);
	wifi_thread_found(&net);
}

/* The driver has nothing any more. It can wake the Wi-Fi thread, so do it last. */
static void idle(void)
{
	link = L_IDLE;
	rest = false;
	dhcp_wanted = false;
	if (wanted) {
		wifi_thread_event(WE_NONE, 0U); /* so that the next join does not wait */
	}
}

static void forget_login(void) { mbedtls_platform_zeroize(&want, sizeof(want)); }

static void join_result(int status)
{
	if (!starting && refused && (status == WIFI_STATUS_CONN_FAIL)) {
		refused = false; /* the join of now is not over */
		return;
	}
	if (link == L_LEAVING) {
		if (status != WIFI_STATUS_CONN_SUCCESS) {
			idle();
		}
		return; /* else the end of it still comes */
	}
	if (link != L_JOINING) {
		return;
	}
	if (starting) {
		early = status;
		return;
	}
	if (status == WIFI_STATUS_CONN_SUCCESS) {
		link = L_UP;
		dhcp_wanted = true;
		has_address = false;
		wifi_thread_event(WE_JOINED, attempt);
		return;
	}
	tries++;
	if ((status == WIFI_STATUS_CONN_WRONG_PASSWORD) || (tries >= TRIES)) {
		forget_login();
		wifi_thread_event(
		    (status == WIFI_STATUS_CONN_AP_NOT_FOUND) ? WE_NOT_FOUND : WE_REFUSED, attempt);
	} else {
		wanted = true;
	}
	idle();
}

static void lost(void)
{
	if (link == L_UP) {
		tries++;
		if (!has_address && (tries < TRIES)) {
			wanted = true; /* the plan still waits for the address */
		} else {
			wifi_thread_event(WE_LOST, attempt);
		}
	}
	if (link == L_JOINING) {
		join_result(WIFI_STATUS_CONN_FAIL);
	} else {
		idle();
	}
}

static void client_came(const uint8_t *mac)
{
	if (client.there && (memcmp(client.mac, mac, MAC_LEN) != 0)) {
		if (client.away_count < AWAY_MAX) {
			(void)memcpy(client.away[client.away_count], mac, MAC_LEN);
			client.away_count++;
		}
		return;
	}
	client.there = true;
	(void)memcpy(client.mac, mac, MAC_LEN);
}

static void client_went(const uint8_t *mac)
{
	if (client.there && (memcmp(client.mac, mac, MAC_LEN) == 0)) {
		client.there = false;
		client.left = true;
	}
}

#define WIFI_EVENTS                                                                                \
	(NET_EVENT_WIFI_SCAN_RESULT | NET_EVENT_WIFI_SCAN_DONE | NET_EVENT_WIFI_CONNECT_RESULT |   \
	 NET_EVENT_WIFI_DISCONNECT_RESULT | NET_EVENT_WIFI_AP_STA_CONNECTED |                      \
	 NET_EVENT_WIFI_AP_STA_DISCONNECTED)

static void on_wifi(uint64_t event, struct net_if *iface, void *info, size_t len, void *user)
{
	ARG_UNUSED(iface);
	ARG_UNUSED(len);
	ARG_UNUSED(user);
	if (event == NET_EVENT_WIFI_SCAN_RESULT) {
		found(info); /* without the lock: it takes that of the thread */
		return;
	}
	take();
	switch (event) {
	case NET_EVENT_WIFI_SCAN_DONE:
		scan_done = true;
		wifi_thread_event(WE_SCAN_DONE, 0U);
		break;
	case NET_EVENT_WIFI_CONNECT_RESULT:
		join_result(((const struct wifi_status *)info)->status);
		break;
	case NET_EVENT_WIFI_DISCONNECT_RESULT:
		lost();
		break;
	case NET_EVENT_WIFI_AP_STA_CONNECTED:
		client_came(((const struct wifi_ap_sta_info *)info)->mac);
		break;
	default: /* NET_EVENT_WIFI_AP_STA_DISCONNECTED */
		client_went(((const struct wifi_ap_sta_info *)info)->mac);
		break;
	}
	give();
}
NET_MGMT_REGISTER_EVENT_HANDLER(lumnal_wifi, WIFI_EVENTS, on_wifi, NULL);

static void on_address(uint64_t event, struct net_if *iface, void *info, size_t len, void *user)
{
	ARG_UNUSED(event);
	ARG_UNUSED(info);
	ARG_UNUSED(len);
	ARG_UNUSED(user);
	take();
	if ((link == L_UP) && (iface == sta())) {
		has_address = true;
		forget_login();
		wifi_thread_event(WE_ADDRESS, attempt);
	}
	give();
}
NET_MGMT_REGISTER_EVENT_HANDLER(lumnal_address, NET_EVENT_IPV4_DHCP_BOUND, on_address, NULL);

/* ---- the Wi-Fi thread ---- */

static void ap_down(void);

/* The result of radio_limit_begin or radio_limit_look. After a fault nothing is in the air. */
static int limited(int rc)
{
	power_cap_zephyr_radio_stuck(limit.stuck);
	if (rc != -EIO) {
		return rc;
	}
	LOG_ERR("the limit of the radio failed%s", limit.stuck ? ", and it does not stop" : "");
	event_log_add(EV_RADIO);
	take();
	lost();
	give();
	if (ap_on) {
		ap_down();
	}
	return rc;
}

static int radio_begin(void) { return limited(radio_limit_begin(&limit, k_uptime_get_32())); }
static int radio_look(void) { return limited(radio_limit_look(&limit, k_uptime_get_32())); }

static int driver_scan(void)
{
	int rc = radio_begin();

	rc = (rc == 0) ? net_mgmt(NET_REQUEST_WIFI_SCAN, sta(), NULL, 0U) : rc;
	return (rc == 0) ? radio_look() : rc;
}

/* The driver must have nothing. Its events can come before this returns. */
static void start_join(void)
{
	static struct wifi_connect_req_params p;
	int rc = radio_begin();

	if (rc != 0) {
		return; /* the login waits */
	}
	p = (struct wifi_connect_req_params){.ssid = (const uint8_t *)want.ssid,
					     .ssid_length = (uint8_t)strlen(want.ssid),
					     .security = WIFI_SECURITY_TYPE_NONE,
					     .channel = WIFI_CHANNEL_ANY};
	if (want.security == WS_PERSONAL) {
		p.psk = (const uint8_t *)want.password;
		p.psk_length = (uint8_t)strlen(want.password);
		p.security = WIFI_SECURITY_TYPE_WPA_AUTO_PERSONAL; /* WPA2 or WPA3 */
	}
	take();
	wanted = false;
	link = L_JOINING;
	starting = true;
	early = NO_RESULT;
	give();
	rc = net_mgmt(NET_REQUEST_WIFI_CONNECT, sta(), &p, sizeof(p));
	take();
	starting = false;
	refused = (rc == -EALREADY) && (early == NO_RESULT);
	if (rc != 0) {
		link = (rc == -EALREADY) ? L_LEAVING : L_IDLE;
		link_ms = k_uptime_get_32();
		rest = rc != -EALREADY;
		wanted = true; /* the plan has the time limit */
	} else if (early != NO_RESULT) {
		join_result(early);
	} else {
		/* the result comes as an event */
	}
	give();
	if (rc != 0) {
		LOG_WRN("join: %d", rc);
	}
	if (rc == -EALREADY) {
		(void)net_mgmt(NET_REQUEST_WIFI_DISCONNECT, sta(), NULL, 0U);
	}
	(void)radio_look();
}

static void follow_link(void)
{
	uint32_t now = k_uptime_get_32();
	bool dhcp;
	bool begin;
	bool scan;

	take();
	if ((link == L_LEAVING) && ((now - link_ms) >= LEAVE_MS)) {
		idle();
	}
	dhcp = dhcp_wanted;
	rest = rest && ((now - link_ms) < AGAIN_MS);
	begin = wanted && (link == L_IDLE) && !rest;
	scan = scan_later && (link != L_LEAVING);
	scan_later = scan_later && !scan;
	give();
	if (dhcp != dhcp_on) {
		dhcp_on = dhcp;
		if (dhcp) {
			net_dhcpv4_start(sta());
		} else {
			net_dhcpv4_stop(sta());
		}
	}
	if (scan && (driver_scan() != 0)) {
		wifi_thread_event(WE_SCAN_DONE, 0U);
	}
	if (begin) {
		start_join();
	}
}

/* .1 is the device, .2 the client. */
static int dhcp_server_start(void)
{
	struct net_in_addr first = {.s_addr = net_htonl(net_ntohl(setup_net_address()) + 1U)};

	return net_dhcpv4_server_start(ap_iface(), &first);
}

static void follow_clients(void)
{
	uint8_t away[AWAY_MAX][MAC_LEN];
	uint8_t mac[MAC_LEN];
	size_t count;
	bool left;
	bool there;
	int rc;

	take();
	there = client.there;
	(void)memcpy(mac, client.mac, sizeof(mac));
	give();
	/* its event can be lost: the queue of net_mgmt has an end */
	there = there && !wifi_radio_has(mac);
	take();
	if (there) {
		client_went(mac);
	}
	count = client.away_count;
	(void)memcpy(away, client.away, sizeof(away));
	client.away_count = 0U;
	left = client.left;
	client.left = false;
	give();
	if (!ap_on) {
		return;
	}
	for (size_t i = 0U; i < count; i++) {
		rc = wifi_radio_send_away(away[i]);
		LOG_INF("a second client of the setup network: %d", rc);
	}
	if (left) {
		(void)net_dhcpv4_server_stop(ap_iface());
		rc = dhcp_server_start();
		if (rc != 0) {
			LOG_ERR("DHCP server: %d", rc);
		}
	}
}

/* 0: it is off. The driver starts the radio here, and a start brings an old access point back. So
 * after a fault this waits for a radio with its limits. */
static int ap_stop(void)
{
	int rc = radio_begin();

	rc = (rc == 0) ? net_mgmt(NET_REQUEST_WIFI_AP_DISABLE, ap_iface(), NULL, 0U) : rc;
	ap_stays = rc != 0;
	return rc;
}

static void pass(void)
{
	(void)radio_look(); /* also after the events of a scan and a join */
	follow_link();
	follow_clients();
	if (ap_stays) {
		(void)ap_stop();
	}
}

static int scan(void)
{
	bool later;

	take();
	later = link == L_LEAVING;
	scan_later = later;
	give();
	return later ? 0 : driver_scan();
}

static bool scan_goes_on(void)
{
	bool done;

	take();
	done = scan_done;
	give();
	return !done;
}

static int on(void (*each)(void))
{
	int rc;

	take();
	scan_done = false;
	give();
	radio_limit_try_now(&limit); /* the caller waits */
	rc = driver_scan();
	for (int32_t t = 0; (rc == 0) && (t < ON_MS) && scan_goes_on(); t += ON_LOOK_MS) {
		each();
		k_msleep(ON_LOOK_MS);
	}
	return (rc == 0) ? radio_look() : rc;
}

static int join(const struct wifi_login *login, uint32_t number)
{
	bool leave;
	int rc = 0;

	take();
	wanted = login != NULL;
	if (wanted) {
		want = *login;
	} else {
		forget_login();
	}
	tries = 0U;
	attempt = number;
	dhcp_wanted = false;
	leave = (link == L_JOINING) || (link == L_UP);
	if (leave) {
		link = L_LEAVING;
		link_ms = k_uptime_get_32();
	}
	give();
	if (leave) {
		rc = net_mgmt(NET_REQUEST_WIFI_DISCONNECT, sta(), NULL, 0U);
	}
	follow_link();
	return rc;
}

static int off(void)
{
	int rc = join(NULL, 0U);
	int stopped;

	take();
	scan_later = false; /* it would start the radio again */
	give();
	stopped = radio_limit_stop(&limit);
	power_cap_zephyr_radio_stuck(limit.stuck);
	if (stopped == 0) {
		ap_stays = false; /* the same: no start */
	}
	return (rc != 0) ? rc : stopped;
}

static void ap_down(void)
{
	struct net_in_addr own = {.s_addr = setup_net_address()};

	(void)net_dhcpv4_server_stop(ap_iface());
	(void)net_if_ipv4_addr_rm(ap_iface(), &own);
	ap_on = false;
}

static int ap_up(const char *ssid, const char *password)
{
	struct net_in_addr own = {.s_addr = setup_net_address()};
	struct net_in_addr mask = {0};
	struct wifi_connect_req_params p = {.ssid = (const uint8_t *)ssid,
					    .ssid_length = (uint8_t)strlen(ssid),
					    .psk = (const uint8_t *)password,
					    .psk_length = (uint8_t)strlen(password),
					    .security = WIFI_SECURITY_TYPE_PSK,
					    .channel = SETUP_CHANNEL};
	int rc = radio_begin();

	if (rc != 0) {
		return rc;
	}
	(void)net_addr_pton(NET_AF_INET, CONFIG_LUMNAL_SETUP_MASK, &mask);
	if ((net_if_ipv4_addr_add(ap_iface(), &own, NET_ADDR_MANUAL, 0U) == NULL) ||
	    !net_if_ipv4_set_netmask_by_addr(ap_iface(), &own, &mask)) {
		return -ENOMEM;
	}
	take();
	(void)memset(&client, 0, sizeof(client));
	give();
	rc = dhcp_server_start();
	rc = (rc == 0) ? net_mgmt(NET_REQUEST_WIFI_AP_ENABLE, ap_iface(), &p, sizeof(p)) : rc;
	if (rc != 0) {
		ap_down();
		return rc;
	}
	ap_on = true;
	ap_stays = false;
	return radio_look(); /* it takes the access point away when it fails */
}

static int ap(const char *ssid, const char *password)
{
	int rc;

	if (ssid != NULL) {
		return ap_up(ssid, password);
	}
	ap_down();
	rc = ap_stop();
	(void)radio_look(); /* it can stop the radio */
	return rc;
}

static bool ap_there(void) { return ap_on; }

static void full(bool on_full)
{
	limit.full = on_full || !IS_ENABLED(CONFIG_LUMNAL_RADIO_LIMIT);
}

static uint32_t address(void)
{
	bool up;

	take();
	up = link == L_UP;
	give();
	return up ? sta_address() : 0U;
}

static uint32_t time_server(void)
{
	return (address() != 0U) ? sta()->config.dhcpv4.ntp_addr.s_addr : 0U;
}

static void mac(uint8_t to[6]) { (void)memcpy(to, net_if_get_link_addr(sta())->addr, MAC_LEN); }

const struct wifi_port *wifi_port_get(void)
{
	static const struct wifi_port port = {.full = full,
					      .on = on,
					      .off = off,
					      .pass = pass,
					      .scan = scan,
					      .ap = ap,
					      .ap_there = ap_there,
					      .ap_iface = ap_iface,
					      .join = join,
					      .address = address,
					      .time_server = time_server,
					      .mac = mac};

	return &port;
}
