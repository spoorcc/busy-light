/* SPDX-License-Identifier: Apache-2.0 */
/* See fake_driver.h. */
#include "fake_driver.h"

#include <errno.h>
#include <string.h>

#include <zephyr/device.h>
#include <zephyr/kernel.h>
#include <zephyr/net/ethernet.h>
#include <zephyr/net/net_pkt.h>
#include <zephyr/net/wifi_nm.h>

#define END_MS 20
#define SCAN_MS 300

struct fake_driver drv;
struct net_if *drv_sta, *drv_ap;
static scan_result_cb_t scan_cb;

void fake_start(void)
{
	if (drv.state == F_STOPPED) {
		drv.state = F_STARTED;
		drv.power = 80;
		drv.limited = false;
		drv.starts++;
	}
}

static void end_work(struct k_work *w)
{
	bool joined = drv.state == F_CONNECTED;

	ARG_UNUSED(w);
	if ((drv.state != F_CONNECTED) && (drv.state != F_CONNECTING)) {
		return;
	}
	drv.state = F_STARTED;
	if (joined) {
		net_if_dormant_on(drv_sta);
		wifi_mgmt_raise_disconnect_result_event(drv_sta, 0);
	} else {
		wifi_mgmt_raise_connect_result_event(drv_sta, WIFI_STATUS_CONN_FAIL);
	}
}
static K_WORK_DELAYABLE_DEFINE(end_later, end_work);

static void scan_work(struct k_work *w)
{
	ARG_UNUSED(w);
	if (scan_cb != NULL) {
		scan_cb(drv_sta, 0, NULL);
	}
	scan_cb = NULL;
}
static K_WORK_DELAYABLE_DEFINE(scan_later, scan_work);

static int connect(const struct device *dev, struct net_if *iface,
		   struct wifi_connect_req_params *p)
{
	ARG_UNUSED(dev);
	drv.connects++;
	if ((drv.state == F_CONNECTING) || (drv.state == F_CONNECTED)) {
		wifi_mgmt_raise_connect_result_event(iface, WIFI_STATUS_CONN_FAIL);
		if (drv.early >= 0) {
			k_msleep(1);
		}
		return -EALREADY;
	}
	fake_start();
	if (drv.connect_rc != 0) {
		return drv.connect_rc;
	}
	(void)memset(drv.ssid, 0, sizeof(drv.ssid));
	(void)memset(drv.psk, 0, sizeof(drv.psk));
	(void)memcpy(drv.ssid, p->ssid, p->ssid_length);
	if (p->psk_length > 0U) {
		(void)memcpy(drv.psk, p->psk, p->psk_length);
	}
	drv.security = p->security;
	drv.state = F_CONNECTING;
	if (drv.early >= 0) {
		if (drv.early == WIFI_STATUS_CONN_SUCCESS) {
			fake_joined();
		} else {
			fake_failed(drv.early);
		}
		drv.early = -1;
		k_msleep(1); /* so that it is there before the return */
	}
	return 0;
}

static int disconnect(const struct device *dev, struct net_if *iface)
{
	ARG_UNUSED(dev);
	ARG_UNUSED(iface);
	drv.disconnects++;
	if (!drv.silent) {
		(void)k_work_schedule(&end_later, K_MSEC(END_MS));
	}
	return 0;
}

static int scan(const struct device *dev, struct net_if *iface, struct wifi_scan_params *p,
		scan_result_cb_t cb)
{
	ARG_UNUSED(dev);
	ARG_UNUSED(iface);
	ARG_UNUSED(p);
	drv.scans++;
	if (drv.scan_rc != 0) {
		return drv.scan_rc;
	}
	fake_start();
	scan_cb = cb;
	if (!drv.no_scan) {
		(void)k_work_schedule(&scan_later, K_MSEC(SCAN_MS));
	}
	return 0;
}

static int ap_enable(const struct device *dev, struct net_if *iface,
		     struct wifi_connect_req_params *p)
{
	ARG_UNUSED(dev);
	if (drv.ap_rc != 0) {
		return drv.ap_rc;
	}
	fake_start();
	(void)memset(drv.ssid, 0, sizeof(drv.ssid));
	(void)memset(drv.psk, 0, sizeof(drv.psk));
	(void)memcpy(drv.ssid, p->ssid, p->ssid_length);
	(void)memcpy(drv.psk, p->psk, p->psk_length);
	drv.security = p->security;
	drv.channel = p->channel;
	drv.ap = true;
	net_if_dormant_off(iface);
	return 0;
}

static int ap_disable(const struct device *dev, struct net_if *iface)
{
	ARG_UNUSED(dev);
	if (drv.ap_stop_rc != 0) {
		return drv.ap_stop_rc;
	}
	fake_start(); /* as the driver, also when it was stopped */
	drv.ap = false;
	net_if_dormant_on(iface);
	return 0;
}

static const struct wifi_mgmt_ops ops = {.scan = scan,
					 .connect = connect,
					 .disconnect = disconnect,
					 .ap_enable = ap_enable,
					 .ap_disable = ap_disable};
DEFINE_WIFI_NM_INSTANCE(fake_nm, &ops);

static void init_iface(struct net_if *iface, uint8_t last, enum wifi_nm_iface_type type)
{
	static uint8_t macs[2][6] = {{2, 0, 0, 0, 0, 0}, {2, 0, 0, 0, 0, 0}};
	uint8_t *mac = macs[last - 1U];

	mac[5] = last;
	(void)net_if_set_link_addr(iface, mac, 6U, NET_LINK_ETHERNET);
	net_eth_set_if_type_wifi(iface);
	ethernet_init(iface);
	(void)wifi_nm_register_mgd_type_iface(wifi_nm_get_instance("fake_nm"), type, iface);
	net_if_dormant_on(iface);
}

static void init_sta(struct net_if *iface)
{
	drv_sta = iface;
	init_iface(iface, 1U, WIFI_TYPE_STA);
}

static void init_ap(struct net_if *iface)
{
	drv_ap = iface;
	init_iface(iface, 2U, WIFI_TYPE_SAP);
}

/* The stack drops a packet from an address of its own. So the DHCP server gets another one on the
 * way to the DHCP client: the last byte 1 becomes 254. */
static void other_source(uint8_t *frame, size_t len)
{
	uint8_t *ip = &frame[14];
	uint32_t sum = 0U;

	if ((len < 42U) || (ip[0] != 0x45U) || (ip[9] != NET_IPPROTO_UDP) || (ip[15] != 1U)) {
		return;
	}
	ip[15] = 254U;
	ip[10] = 0U;
	ip[11] = 0U;
	for (size_t i = 0U; i < 20U; i += 2U) {
		sum += ((uint32_t)ip[i] << 8) | ip[i + 1U];
	}
	sum = (sum & 0xFFFFU) + (sum >> 16);
	sum = ~((sum & 0xFFFFU) + (sum >> 16));
	ip[10] = (uint8_t)(sum >> 8);
	ip[11] = (uint8_t)sum;
	ip[26] = 0U; /* UDP without a checksum */
	ip[27] = 0U;
}

static int send(const struct device *dev, struct net_pkt *pkt)
{
	static uint8_t frame[NET_ETH_MAX_FRAME_SIZE];
	struct net_if *to = (net_pkt_iface(pkt) == drv_sta) ? drv_ap : drv_sta;
	size_t len = net_pkt_get_len(pkt);
	struct net_pkt *copy;

	ARG_UNUSED(dev);
	if (!drv.bridge) {
		return 0;
	}
	if (net_pkt_read(pkt, frame, len) < 0) {
		return -EIO;
	}
	if (to == drv_sta) {
		other_source(frame, len);
	}
	copy = net_pkt_rx_alloc_with_buffer(to, len, NET_AF_UNSPEC, 0, K_NO_WAIT);
	if (copy == NULL) {
		return -ENOMEM;
	}
	(void)net_pkt_write(copy, frame, len);
	return net_recv_data(to, copy);
}

/* The functions of wifi_mgmt come from fake_nm. */
static const struct ethernet_api sta_api = {.iface_api.init = init_sta, .send = send};
static const struct ethernet_api ap_api = {.iface_api.init = init_ap, .send = send};

ETH_NET_DEVICE_INIT(fake_sta, "fake_sta", NULL, NULL, NULL, NULL, CONFIG_ETH_INIT_PRIORITY,
		    &sta_api, NET_ETH_MTU);
ETH_NET_DEVICE_INIT(fake_ap, "fake_ap", NULL, NULL, NULL, NULL, CONFIG_ETH_INIT_PRIORITY, &ap_api,
		    NET_ETH_MTU);

void fake_driver_reset(void)
{
	(void)k_work_cancel_delayable(&end_later);
	(void)k_work_cancel_delayable(&scan_later);
	scan_cb = NULL;
	drv = (struct fake_driver){.early = -1};
	net_if_dormant_on(drv_sta);
}

void fake_joined(void)
{
	drv.state = F_CONNECTED;
	net_if_dormant_off(drv_sta);
	wifi_mgmt_raise_connect_result_event(drv_sta, WIFI_STATUS_CONN_SUCCESS);
}

void fake_failed(int status)
{
	drv.state = F_STARTED;
	wifi_mgmt_raise_connect_result_event(drv_sta, status);
}

void fake_lost(void) { end_work(NULL); }

void fake_client(uint8_t last_of_mac, bool there)
{
	struct wifi_ap_sta_info info = {.mac = {0xAA, 0, 0, 0, 0, last_of_mac}, .mac_length = 6U};

	if (there) {
		wifi_mgmt_raise_ap_sta_connected_event(drv_ap, &info);
	} else {
		wifi_mgmt_raise_ap_sta_disconnected_event(drv_ap, &info);
	}
}

void fake_net(const char *ssid, size_t len, int rssi, enum wifi_security_type security)
{
	struct wifi_scan_result r = {
	    .ssid_length = (uint8_t)len, .rssi = (int8_t)rssi, .security = security};

	(void)memcpy(r.ssid, ssid, MIN(len, sizeof(r.ssid)));
	scan_cb(drv_sta, 0, &r);
	k_msleep(1);
}
