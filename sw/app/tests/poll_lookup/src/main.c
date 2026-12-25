/* SPDX-License-Identifier: Apache-2.0 */
/* TC-358 (SW-014; plan 38 M6d): the address of a server, without the option for the PC. */
#include <string.h>

#include <zephyr/ztest.h>

#include "poll/poll_lookup.h"

#define OWN 0xC0A80105U /* 192.168.1.5 */

static const struct flow_host_ctx self = {.own_names = {"lumnal-1234.local"}, .own_ipv4 = OWN};
static struct net_sockaddr_in to;

static struct {
	int rc;
	uint32_t addr;	  /* of the first IPv4 entry */
	bool other_first; /* an entry that is not IPv4 comes first */
	bool only_other;
	bool empty;
	uint32_t asks;
	uint32_t frees;
	char host[FLOW_HOST_MAX + 1U];
} dns;
static struct zsock_addrinfo entries[3];
static struct net_sockaddr addrs[3];

int __wrap_zsock_getaddrinfo(const char *host, const char *service,
			     const struct zsock_addrinfo *hints, struct zsock_addrinfo **res);
void __wrap_zsock_freeaddrinfo(struct zsock_addrinfo *list);

static void entry(size_t i, bool ipv4, uint32_t addr, bool last)
{
	entries[i] = (struct zsock_addrinfo){.ai_family = ipv4 ? NET_AF_INET : NET_AF_INET6,
					     .ai_addr = &addrs[i],
					     .ai_next = last ? NULL : &entries[i + 1U]};
	net_sin(&addrs[i])->sin_addr.s_addr = net_htonl(addr);
}

int __wrap_zsock_getaddrinfo(const char *host, const char *service,
			     const struct zsock_addrinfo *hints, struct zsock_addrinfo **res)
{
	zassert_is_null(service);
	zassert_equal(hints->ai_family, NET_AF_INET);
	dns.asks++;
	(void)snprintf(dns.host, sizeof(dns.host), "%s", host);
	if (dns.rc != 0) {
		return dns.rc;
	}
	*res = dns.empty ? NULL : entries;
	if (dns.only_other) {
		entry(0U, false, dns.addr, true);
	} else if (dns.other_first) {
		entry(0U, false, 1U, false);
		entry(1U, true, dns.addr, false);
		entry(2U, true, 0x08080808U, true);
	} else {
		entry(0U, true, dns.addr, true);
	}
	return 0;
}
void __wrap_zsock_freeaddrinfo(struct zsock_addrinfo *list)
{
	ARG_UNUSED(list);
	dns.frees++;
}

static enum poll_reason name(uint32_t addr)
{
	dns.addr = addr;
	return poll_lookup("ci.example.com", 8443U, &self, &to);
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	(void)memset(&dns, 0, sizeof(dns));
	(void)memset(&to, 0, sizeof(to));
}

ZTEST(poll_lookup, test_name)
{
	zassert_equal(name(0xC0A80109U), POLL_OK);
	zassert_str_equal(dns.host, "ci.example.com");
	zassert_equal(to.sin_family, NET_AF_INET);
	zassert_equal(net_ntohs(to.sin_port), 8443U);
	zassert_equal(net_ntohl(to.sin_addr.s_addr), 0xC0A80109U);
	dns.other_first = true;
	zassert_equal(name(0x0A000001U), POLL_OK);
	zassert_equal(net_ntohl(to.sin_addr.s_addr), 0x0A000001U, "the first IPv4 address");
	zassert_equal(dns.frees, 2U);
}

ZTEST(poll_lookup, test_no_address)
{
	dns.rc = DNS_EAI_FAIL;
	zassert_equal(name(1U), POLL_NAME);
	dns.rc = 0;
	dns.empty = true;
	zassert_equal(name(1U), POLL_NAME);
	dns.empty = false;
	dns.only_other = true;
	zassert_equal(name(0x0A000001U), POLL_NAME);
	zassert_equal(to.sin_family, 0, "nothing is written");
}

/* Also when a good name gives the address. */
ZTEST(poll_lookup, test_refused_addresses)
{
	static const uint32_t refused[] = {0U,		OWN,	     0x7F000001U, 0x7F000002U,
					   0xA9FE0101U, 0xE0000001U, 0xFFFFFFFFU};

	for (size_t i = 0U; i < ARRAY_SIZE(refused); i++) {
		zassert_equal(name(refused[i]), POLL_ADDRESS, "%x", refused[i]);
	}
	zassert_equal(to.sin_family, 0, "nothing is written");
	zassert_equal(poll_lookup("127.0.0.1", 443U, &self, &to), POLL_ADDRESS);
	zassert_equal(poll_lookup("169.254.1.1", 443U, &self, &to), POLL_ADDRESS);
	zassert_equal(poll_lookup("192.168.1.5", 443U, &self, &to), POLL_ADDRESS);
	zassert_equal(poll_lookup("192.168.1.5", 443U, &poll_self, &to), POLL_OK, "not known");
}

ZTEST(poll_lookup, test_no_question)
{
	zassert_equal(poll_lookup("localhost", 443U, &self, &to), POLL_ADDRESS);
	zassert_equal(poll_lookup("a.localhost", 443U, &self, &to), POLL_ADDRESS);
	zassert_equal(poll_lookup("lumnal-1234.local", 443U, &self, &to), POLL_ADDRESS);
	zassert_equal(poll_lookup("10.1.2.3", 443U, &self, &to), POLL_OK);
	zassert_equal(net_ntohl(to.sin_addr.s_addr), 0x0A010203U);
	zassert_equal(dns.asks, 0U);
}

ZTEST_SUITE(poll_lookup, NULL, NULL, before, NULL, NULL);
