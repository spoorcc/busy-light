/* SPDX-License-Identifier: Apache-2.0 */
/* See setup_net.h. */
#include "setup_net.h"

#include <errno.h>

#include <zephyr/kernel.h>
#include <zephyr/net/socket.h>

#include "wifi/captive_dns.h"

static int dns = -1;

static uint32_t address_of(const char *text)
{
	struct net_in_addr a = {0};

	(void)zsock_inet_pton(NET_AF_INET, text, &a);
	return a.s_addr;
}

uint32_t setup_net_address(void) { return address_of(CONFIG_LUMNAL_SETUP_ADDRESS); }

bool setup_net_member(const struct net_sockaddr_in *from)
{
	uint32_t mask = address_of(CONFIG_LUMNAL_SETUP_MASK);

	return (from->sin_family == NET_AF_INET) &&
	       ((from->sin_addr.s_addr & mask) == (setup_net_address() & mask));
}

/* Without the interface there is no socket: the network of the user must not reach it. */
static int bind_interface(int fd, struct net_if *iface)
{
	struct net_ifreq r = {0};
	int rc;

	if (iface == NULL) {
		return IS_ENABLED(CONFIG_ARCH_POSIX) ? 0 : -ENODEV;
	}
	rc = net_if_get_name(iface, r.ifr_name, sizeof(r.ifr_name));
	if (rc <= 0) {
		return -ENODEV;
	}
	rc = zsock_setsockopt(fd, ZSOCK_SOL_SOCKET, ZSOCK_SO_BINDTODEVICE, &r, sizeof(r));
	return (rc == 0) ? 0 : -errno;
}

int setup_net_socket(int type, uint16_t port, struct net_if *iface)
{
	struct net_sockaddr_in addr = {.sin_family = NET_AF_INET, .sin_port = net_htons(port)};
	int one = 1;
	int fd = zsock_socket(NET_AF_INET, type,
			      (type == NET_SOCK_STREAM) ? NET_IPPROTO_TCP : NET_IPPROTO_UDP);
	int rc;

	if (fd < 0) {
		return -errno;
	}
	addr.sin_addr.s_addr = setup_net_address();
	rc = bind_interface(fd, iface);
	if ((rc == 0) &&
	    ((zsock_setsockopt(fd, ZSOCK_SOL_SOCKET, ZSOCK_SO_REUSEADDR, &one, sizeof(one)) != 0) ||
	     (zsock_bind(fd, (struct net_sockaddr *)&addr, sizeof(addr)) != 0))) {
		rc = -errno;
	}
	if (rc != 0) {
		(void)zsock_close(fd);
		return rc;
	}
	return fd;
}

int setup_dns_open(struct net_if *iface)
{
	setup_dns_close();
	dns = setup_net_socket(NET_SOCK_DGRAM, CONFIG_LUMNAL_SETUP_DNS_PORT, iface);
	return (dns >= 0) ? 0 : dns;
}

void setup_dns_close(void)
{
	if (dns >= 0) {
		(void)zsock_close(dns);
	}
	dns = -1;
}

void setup_dns_wait(uint32_t ms)
{
	static uint8_t packet[CAPTIVE_DNS_MAX];
	struct zsock_pollfd wait = {.fd = dns, .events = ZSOCK_POLLIN};
	struct net_sockaddr_in from = {0};
	net_socklen_t from_len = sizeof(from);
	ssize_t n;
	size_t len;

	if (dns < 0) {
		k_msleep((int32_t)ms);
		return;
	}
	if ((zsock_poll(&wait, 1, (int)ms) <= 0) || ((wait.revents & ZSOCK_POLLIN) == 0)) {
		return;
	}
	n = zsock_recvfrom(dns, packet, sizeof(packet), ZSOCK_MSG_DONTWAIT,
			   (struct net_sockaddr *)&from, &from_len);
	if ((n <= 0) || !setup_net_member(&from)) {
		return;
	}
	len = captive_dns_answer(setup_net_address(), packet, (size_t)n);
	if (len > 0U) {
		(void)zsock_sendto(dns, packet, len, 0, (struct net_sockaddr *)&from, from_len);
	}
}
