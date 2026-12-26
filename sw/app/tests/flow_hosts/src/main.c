/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Host rules and credential slots of a flow, the pure cases of plan 30 T10 (TC-358 for SW-014).
 * The network cases (redirect, name that changes its address, large answer) are not here.
 */
#include <errno.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "flow/flow_credentials.h"
#include "flow/flow_hosts.h"

#define L63 "aaaaaaaaaabbbbbbbbbbccccccccccddddddddddeeeeeeeeeeffffffffffggg"

static char host[FLOW_HOST_MAX + 1U];
static uint16_t port;

ZTEST(flow_hosts, test_normalise)
{
	static const struct {
		const char *in;
		const char *host; /* NULL: refused */
		uint16_t port;
	} t[] = {
	    {"ci.example.org", "ci.example.org", 443U},
	    {"CI.Example.ORG.", "ci.example.org", 443U},
	    {"ci.example.org.:8443", "ci.example.org", 8443U},
	    {"a:1", "a", 1U},
	    {"a:65535", "a", 65535U},
	    {"a:0443", "a", 443U},
	    {"xn--bcher-kva.example", "xn--bcher-kva.example", 443U},
	    {"192.168.0.255", "192.168.0.255", 443U},
	    {"1a.2b", "1a.2b", 443U},
	    {L63, L63, 443U},
	    {"", NULL, 0U},
	    {".", NULL, 0U},
	    {"a..b", NULL, 0U},
	    {"a..", NULL, 0U},
	    {".a", NULL, 0U},
	    {"-a", NULL, 0U},
	    {"a-", NULL, 0U},
	    {"a-.b", NULL, 0U},
	    {"a_b", NULL, 0U},
	    {"user@a", NULL, 0U},
	    {"user:1@a", NULL, 0U},
	    {"[::1]", NULL, 0U},
	    {"a%2eb", NULL, 0U},
	    {"b\xC3\xBC", NULL, 0U},
	    {"a b", NULL, 0U},
	    {"a{", NULL, 0U},
	    {"a.0b", "a.0b", 443U},
	    {L63 "g", NULL, 0U},
	    {L63 ".a", NULL, 0U},
	    {"a:", NULL, 0U},
	    {"a:0", NULL, 0U},
	    {"a:65536", NULL, 0U},
	    {"a:99999999999", NULL, 0U},
	    {"a:1x", NULL, 0U},
	    {"a:-1", NULL, 0U},
	    /* every other spelling of an IPv4 address */
	    {"127.1", NULL, 0U},
	    {"2130706433", NULL, 0U},
	    {"0x7f.0.0.1", NULL, 0U},
	    {"0x7f000001", NULL, 0U},
	    {"127.0.0.0x1", NULL, 0U},
	    {"010.0.0.1", NULL, 0U},
	    {"1.2.3.256", NULL, 0U},
	    {"1.2.3.4.5", NULL, 0U},
	    {"1.2.3.1000", NULL, 0U},
	    {"a.1", NULL, 0U},
	};

	for (size_t i = 0U; i < ARRAY_SIZE(t); i++) {
		int rc = flow_host_normalise(t[i].in, 443U, host, sizeof(host), &port);

		zassert_equal(rc, (t[i].host != NULL) ? 0 : -EINVAL, "%s", t[i].in);
		if (t[i].host != NULL) {
			zassert_str_equal(host, t[i].host);
			zassert_equal(port, t[i].port, "%s", t[i].in);
		}
	}
	/* a buffer that is one byte too small */
	zassert_equal(flow_host_normalise("abc", 1U, host, 3U, &port), -EINVAL);
	zassert_equal(flow_host_normalise("abc", 1U, host, 4U, &port), 0);
}

ZTEST(flow_hosts, test_url)
{
	bool https;
	size_t path;

	zassert_equal(
	    flow_url_split("https://A.example/x?y", &https, host, sizeof(host), &port, &path), 0);
	zassert_true(https);
	zassert_str_equal(host, "a.example");
	zassert_equal(port, 443U);
	zassert_equal(path, 17U);
	zassert_equal(flow_url_split("http://a?q", &https, host, sizeof(host), &port, &path), 0);
	zassert_false(https);
	zassert_equal(port, 80U);
	zassert_equal(path, 8U);
	zassert_equal(flow_url_split("http://a", &https, host, sizeof(host), &port, &path), 0);
	zassert_equal(path, 8U);
	zassert_equal(flow_url_split("ftp://a", &https, host, sizeof(host), &port, &path), -EINVAL);
	zassert_equal(flow_url_split("HTTP://a", &https, host, sizeof(host), &port, &path),
		      -EINVAL);
	zassert_equal(flow_url_split("//a", &https, host, sizeof(host), &port, &path), -EINVAL);
	/* a browser reads this as the host b */
	zassert_equal(flow_url_split("http://a@b/", &https, host, sizeof(host), &port, &path),
		      -EINVAL);
	zassert_equal(flow_url_split("http://a\\@b/", &https, host, sizeof(host), &port, &path),
		      -EINVAL);
	zassert_equal(flow_url_split("http://" L63 L63, &https, host, sizeof(host), &port, &path),
		      -EINVAL);
}

ZTEST(flow_hosts, test_refused)
{
	const struct flow_host_ctx self = {{"lumnal.local", NULL, "lumnal", NULL}, 0xC0A80107U};
	const struct flow_host_ctx nobody = {{NULL, NULL, NULL, NULL}, 0U};
	static const char *const no[] = {"localhost",	"a.localhost", "127.0.0.1",
					 "127.255.0.1", "0.0.0.0",     "169.254.1.1",
					 "224.0.0.1",	"240.0.0.1",   "255.255.255.255",
					 "192.168.1.7", "lumnal",      "lumnal.local"};
	static const char *const yes[] = {"localhost.example", "notlocalhost",	  "128.0.0.1",
					  "126.0.0.1",	       "1.0.0.1",	  "169.253.1.1",
					  "169.255.1.1",       "223.255.255.255", "192.168.1.8",
					  "lumnal.example"};

	for (size_t i = 0U; i < ARRAY_SIZE(no); i++) {
		zassert_true(flow_host_refused(no[i], &self), "%s", no[i]);
	}
	for (size_t i = 0U; i < ARRAY_SIZE(yes); i++) {
		zassert_false(flow_host_refused(yes[i], &self), "%s", yes[i]);
	}
	zassert_false(flow_host_refused("192.168.1.7", &nobody));
	zassert_false(flow_host_refused("lumnal", &nobody));
}

ZTEST(flow_hosts, test_allow_list_is_default_deny)
{
	static const struct flow_host_entry list[] = {{"a.example", 443U}, {"b.example", 8443U}};

	zassert_false(flow_host_allowed(NULL, 0U, "a.example", 443U));
	zassert_true(flow_host_allowed(list, 2U, "a.example", 443U));
	zassert_true(flow_host_allowed(list, 2U, "b.example", 8443U));
	zassert_false(flow_host_allowed(list, 2U, "b.example", 443U));
	zassert_false(flow_host_allowed(list, 2U, "x.a.example", 443U));
	zassert_false(flow_host_allowed(list, 1U, "b.example", 8443U));
}

ZTEST(flow_hosts, test_credential_goes_to_one_server_only)
{
	static const struct flow_cred_slot slots[] = {
	    {"ci", "ci.example.org", 443U}, {"alt", "ci.example.org", 8443U}, {"empty", "", 443U}};

	zassert_equal(flow_cred_match(&slots[0], "https", "ci.example.org"), 0);
	zassert_equal(flow_cred_match(&slots[0], "https", "CI.example.org.:443"), 0);
	zassert_equal(flow_cred_match(&slots[1], "https", "ci.example.org:8443"), 0);
	zassert_equal(flow_cred_match(&slots[0], "http", "ci.example.org:443"), -EACCES);
	zassert_equal(flow_cred_match(&slots[0], "HTTPS", "ci.example.org"), -EACCES);
	zassert_equal(flow_cred_match(&slots[0], "https", "ci.example.org:8443"), -EACCES);
	zassert_equal(flow_cred_match(&slots[1], "https", "ci.example.org"), -EACCES);
	zassert_equal(flow_cred_match(&slots[0], "https", "ci.example.org.evil.example"), -EACCES);
	zassert_equal(flow_cred_match(&slots[0], "https", "x.ci.example.org"), -EACCES);
	zassert_equal(flow_cred_match(&slots[0], "https", "u@ci.example.org"), -EACCES);
	zassert_equal(flow_cred_match(&slots[2], "https", ""), -EACCES);
	zassert_equal(flow_cred_match(&slots[2], "https", "a"), -EACCES);

	zassert_equal_ptr(flow_cred_find(slots, 3U, "alt"), &slots[1]);
	zassert_is_null(flow_cred_find(slots, 3U, "al"));
	zassert_is_null(flow_cred_find(slots, 3U, ""));
}

ZTEST_SUITE(flow_hosts, NULL, NULL, NULL, NULL, NULL);
