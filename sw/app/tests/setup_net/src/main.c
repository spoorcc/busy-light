/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-392 (SW-026, SYS-012; plan 39 N12): the network of the user cannot reach the setup page and
 * its name server. The IP stack of Zephyr has two interfaces here, as on the chip: the access
 * point and the station. The test puts raw packets in, and reads what comes out.
 */
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/net/dummy.h>
#include <zephyr/net/net_if.h>
#include <zephyr/net/net_pkt.h>
#include <zephyr/net/socket.h>
#include <zephyr/ztest.h>

#include "net/setup_net.h"

#define WAIT_MS 50
#define SENDER_PORT 40000U
#define SYN 0x02U
#define RST 0x04U
#define SYN_ACK 0x12U
#define UDP 17U
#define TCP 6U

/* ---- two interfaces ---- */

struct out {
	uint32_t count;
	uint8_t last[128]; /* the last packet, with its IPv4 header */
	size_t len;
};
static struct out ap_out;
static struct out station_out;

static void interface_init(struct net_if *iface)
{
	static uint8_t mac[2][6] = {{2U, 0U, 0U, 0U, 0U, 1U}, {2U, 0U, 0U, 0U, 0U, 2U}};
	bool ap = net_if_get_device(iface)->data == &ap_out;

	(void)net_if_set_link_addr(iface, mac[ap ? 0 : 1], sizeof(mac[0]), NET_LINK_DUMMY);
}
static int interface_send(const struct device *dev, struct net_pkt *pkt)
{
	struct out *o = dev->data;

	net_pkt_cursor_init(pkt);
	o->len = MIN(net_pkt_get_len(pkt), sizeof(o->last));
	(void)net_pkt_read(pkt, o->last, o->len);
	o->count++;
	return 0;
}
static const struct dummy_api api = {.iface_api.init = interface_init, .send = interface_send};
NET_DEVICE_INIT(ap_dev, "ap", NULL, NULL, &ap_out, NULL, CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &api,
		DUMMY_L2, NET_L2_GET_CTX_TYPE(DUMMY_L2), 1500);
NET_DEVICE_INIT(station_dev, "station", NULL, NULL, &station_out, NULL,
		CONFIG_KERNEL_INIT_PRIORITY_DEFAULT, &api, DUMMY_L2, NET_L2_GET_CTX_TYPE(DUMMY_L2),
		1500);

static struct net_if *ap;
static struct net_if *station;

static struct net_in_addr ip(uint8_t a, uint8_t b, uint8_t c, uint8_t d)
{
	return (struct net_in_addr){{{a, b, c, d}}};
}

static void add(struct net_if *iface, struct net_in_addr address)
{
	struct net_in_addr mask = ip(255U, 255U, 255U, 0U);

	zassert_not_null(net_if_ipv4_addr_add(iface, &address, NET_ADDR_MANUAL, 0U));
	zassert_true(net_if_ipv4_set_netmask_by_addr(iface, &address, &mask));
	(void)net_if_up(iface);
}

static void *setup(void)
{
	ap = net_if_lookup_by_dev(DEVICE_GET(ap_dev));
	station = net_if_lookup_by_dev(DEVICE_GET(station_dev));
	add(ap, ip(192U, 168U, 4U, 1U));
	add(station, ip(10U, 0U, 0U, 2U));
	return NULL;
}

/* ---- packets ---- */

static void put16(uint8_t *to, uint32_t v)
{
	to[0] = (uint8_t)(v >> 8U);
	to[1] = (uint8_t)v;
}

/* An IPv4 packet for 192.168.4.1 arrives on this interface. */
static void arrives(struct net_if *iface, uint8_t proto, struct net_in_addr from,
		    const uint8_t *part, size_t part_len)
{
	uint8_t ip4[20] = {0x45U, 0U, 0U, 0U, 0U, 0U, 0U, 0U, 64U, proto};
	struct net_in_addr to = ip(192U, 168U, 4U, 1U);
	uint32_t sum = 0U;
	struct net_pkt *pkt =
	    net_pkt_rx_alloc_with_buffer(iface, sizeof(ip4) + part_len, NET_AF_INET, 0, K_NO_WAIT);

	zassert_not_null(pkt);
	put16(&ip4[2], sizeof(ip4) + part_len);
	(void)memcpy(&ip4[12], &from, 4U);
	(void)memcpy(&ip4[16], &to, 4U);
	for (size_t i = 0U; i < sizeof(ip4); i += 2U) {
		sum += ((uint32_t)ip4[i] << 8U) + ip4[i + 1U];
	}
	put16(&ip4[10], ~((sum & 0xFFFFU) + (sum >> 16U)));
	zassert_ok(net_pkt_write(pkt, ip4, sizeof(ip4)));
	zassert_ok(net_pkt_write(pkt, part, part_len));
	(void)memset(&ap_out, 0, sizeof(ap_out));
	(void)memset(&station_out, 0, sizeof(station_out));
	zassert_ok(net_recv_data(iface, pkt));
	k_msleep(WAIT_MS);
}

/* The client asks for a connection. True: the device accepts it. */
static bool connects(struct net_if *iface, struct net_in_addr from)
{
	static uint32_t port = SENDER_PORT;
	uint8_t syn[20] = {0};
	bool accepted;

	port++; /* a new connection each time */
	put16(&syn[0], port);
	put16(&syn[2], CONFIG_LUMNAL_SETUP_PORT);
	syn[7] = 1U;
	syn[12] = 0x50U;
	syn[13] = SYN;
	put16(&syn[14], 1000U);
	arrives(iface, TCP, from, syn, sizeof(syn));
	accepted = (ap_out.last[33] == SYN_ACK) || (station_out.last[33] == SYN_ACK);
	/* The client goes away. A connection that has not ended keeps the port in use, also for a
	 * socket with SO_REUSEADDR: so the server tries to open its port again and again. */
	syn[7] = 2U;
	syn[13] = RST;
	arrives(iface, TCP, from, syn, sizeof(syn));
	return accepted;
}

/* The client asks for a name. True: it gets the address of the device. */
static bool asks(struct net_if *iface, struct net_in_addr from)
{
	static const uint8_t dns[] = {0, 7, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 'a', 0, 0, 1, 0, 1};
	uint8_t udp[8U + sizeof(dns)] = {0};
	const size_t want = 20U + sizeof(udp) + 16U;

	put16(&udp[0], SENDER_PORT);
	put16(&udp[2], CONFIG_LUMNAL_SETUP_DNS_PORT);
	put16(&udp[4], sizeof(udp));
	(void)memcpy(&udp[8], dns, sizeof(dns));
	arrives(iface, UDP, from, udp, sizeof(udp));
	setup_dns_wait(WAIT_MS);
	k_msleep(WAIT_MS);
	return ((ap_out.len == want) && (ap_out.last[9] == UDP)) ||
	       ((station_out.len == want) && (station_out.last[9] == UDP));
}

static int listen_on(struct net_if *iface)
{
	int fd = setup_net_socket(NET_SOCK_STREAM, CONFIG_LUMNAL_SETUP_PORT, iface);

	zassert_true(fd >= 0, "%d", fd);
	zassert_ok(zsock_listen(fd, 4));
	return fd;
}

/* ---- */

ZTEST(setup_net, test_the_page)
{
	int fd = listen_on(ap);

	zassert_true(connects(ap, ip(192U, 168U, 4U, 2U)), "the phone");
	zassert_false(connects(station, ip(10U, 0U, 0U, 9U)), "the network of the user");
	zassert_false(connects(station, ip(192U, 168U, 4U, 2U)), "with an address of the setup");
	(void)zsock_close(fd);
}

/* The danger is real, and this test can see it: without the interface the stack accepts it. */
ZTEST(setup_net, test_the_address_alone_is_not_enough)
{
	int fd = listen_on(NULL);

	zassert_true(connects(station, ip(10U, 0U, 0U, 9U)));
	(void)zsock_close(fd);
}

ZTEST(setup_net, test_the_name_server)
{
	zassert_ok(setup_dns_open(ap));
	zassert_true(asks(ap, ip(192U, 168U, 4U, 2U)), "the phone");
	zassert_mem_equal(&ap_out.last[ap_out.len - 4U], ((uint8_t[]){192U, 168U, 4U, 1U}), 4U);
	zassert_false(asks(station, ip(10U, 0U, 0U, 9U)), "the network of the user");
	zassert_false(asks(station, ip(192U, 168U, 4U, 2U)), "with an address of the setup");
	zassert_false(asks(ap, ip(192U, 168U, 5U, 2U)), "an address that we did not give");
	setup_dns_close();
	zassert_false(asks(ap, ip(192U, 168U, 4U, 2U)), "closed");
	zassert_ok(setup_dns_open(ap), "and open again");
	zassert_ok(setup_dns_open(ap), "also without a close");
	zassert_true(asks(ap, ip(192U, 168U, 4U, 2U)));
	setup_dns_close();
}

ZTEST(setup_net, test_a_wrong_question_gets_nothing)
{
	static const uint8_t udp[] = {0x9C, 0x40, 0, CONFIG_LUMNAL_SETUP_DNS_PORT, 0, 9, 0, 0, 1};

	zassert_ok(setup_dns_open(ap));
	arrives(ap, UDP, ip(192U, 168U, 4U, 2U), udp, sizeof(udp));
	setup_dns_wait(WAIT_MS);
	zassert_equal(ap_out.count, 0U);
	setup_dns_close();
}

ZTEST(setup_net, test_no_socket)
{
	int all[CONFIG_NET_MAX_CONTEXTS];
	size_t n = 0U;

	/* the interface has no name */
	zassert_ok(net_if_set_name(ap, ""));
	zassert_true(setup_net_socket(NET_SOCK_STREAM, 80U, ap) < 0);
	zassert_ok(net_if_set_name(ap, "ap"));
	/* no memory for a socket */
	while (n < ARRAY_SIZE(all)) {
		all[n] = zsock_socket(NET_AF_INET, NET_SOCK_DGRAM, NET_IPPROTO_UDP);
		if (all[n] < 0) {
			break;
		}
		n++;
	}
	zassert_true(setup_dns_open(ap) < 0);
	while (n > 0U) {
		n--;
		(void)zsock_close(all[n]);
	}
	zassert_ok(setup_dns_open(ap), "nothing stays open");
	setup_dns_close();
}

ZTEST(setup_net, test_the_member)
{
	static const struct {
		uint8_t at[4];
		bool in;
	} all[] = {{{192U, 168U, 4U, 0U}, true},
		   {{192U, 168U, 4U, 255U}, true},
		   {{192U, 168U, 3U, 255U}, false},
		   {{192U, 168U, 5U, 0U}, false},
		   {{127U, 0U, 0U, 1U}, false}};
	struct net_sockaddr_in from = {.sin_family = NET_AF_INET};

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		(void)memcpy(&from.sin_addr, all[i].at, 4U);
		zassert_equal(setup_net_member(&from), all[i].in, "%zu", i);
	}
	from.sin_family = NET_AF_INET6;
	(void)memcpy(&from.sin_addr, all[0].at, 4U);
	zassert_false(setup_net_member(&from));
}

ZTEST_SUITE(setup_net, NULL, setup, NULL, NULL, NULL);
