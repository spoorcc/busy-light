/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Host normalisation, refused addresses, allow-list and credential slot matching of a flow
 * (plan 30 sections 4.4 and 5.2; SW-014, verified by TC-358). Pure cases only; the network cases
 * (redirects, rebinding at connect, http with a credential) belong to increment 1b.
 *
 * The expected values are written by hand from the requirement, not computed by the code.
 */
#include <errno.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "flow_credentials.h"
#include "flow_hosts.h"

static int norm(const char *authority, uint16_t def, char *host, size_t cap, uint16_t *port)
{
	return flow_host_normalise(authority, def, host, cap, port);
}

/* Normalise with the HTTPS default port and check the host and port. */
static void expect_norm(const char *authority, const char *host_want, uint16_t port_want)
{
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port = 0U;

	zassert_equal(norm(authority, FLOW_HTTPS_PORT, host, sizeof(host), &port), 0, "%s", authority);
	zassert_equal(strcmp(host, host_want), 0, "%s -> %s", authority, host);
	zassert_equal(port, port_want, "%s", authority);
}

static void expect_norm_einval(const char *authority)
{
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port = 0U;

	zassert_equal(norm(authority, FLOW_HTTPS_PORT, host, sizeof(host), &port), -EINVAL, "%s",
		      authority);
}

static struct flow_host_ctx self_ctx(void)
{
	struct flow_host_ctx c = {
		.own_names = {"lumnal", "Lumnal-Dev", NULL, NULL},
		.own_ipv4 = 0xC0A80A05U, /* 192.168.10.5 */
	};

	return c;
}

static void expect_cred(const struct flow_cred_slot *slot, const char *scheme,
			const char *authority, int want)
{
	zassert_equal(flow_cred_match(slot, scheme, authority), want, "%s %s", scheme, authority);
}

static struct flow_cred_slot jenkins_slot(void)
{
	struct flow_cred_slot s = {.name = "jenkins-main", .host = "ci.example.org", .port = 443};

	return s;
}

/* ---- normalisation: accepted forms -------------------------------------------------------- */

ZTEST_SUITE(flow_hosts, NULL, NULL, NULL, NULL, NULL);

ZTEST(flow_hosts, test_lower_case_and_default_port)
{
	expect_norm("ci.example.org", "ci.example.org", 443);
	expect_norm("CI.Example.ORG", "ci.example.org", 443);
	expect_norm("ci.example.org.", "ci.example.org", 443);
}

ZTEST(flow_hosts, test_explicit_port_is_kept)
{
	expect_norm("ci.example.org:8443", "ci.example.org", 8443);
	expect_norm("ci.example.org:1", "ci.example.org", 1);
	expect_norm("ci.example.org:65535", "ci.example.org", 65535);
	expect_norm("ci.example.org:00080", "ci.example.org", 80);
}

ZTEST(flow_hosts, test_default_port_is_applied_only_without_a_port)
{
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port = 0U;

	zassert_equal(norm("host.local", 80, host, sizeof(host), &port), 0);
	zassert_equal(port, 80U);
	zassert_equal(norm("host.local:81", 80, host, sizeof(host), &port), 0);
	zassert_equal(port, 81U);
}

ZTEST(flow_hosts, test_dotted_decimal_ipv4_is_accepted)
{
	expect_norm("10.0.0.1", "10.0.0.1", 443);
	expect_norm("1.2.3.4.", "1.2.3.4", 443);
	expect_norm("255.255.255.255", "255.255.255.255", 443);
	expect_norm("0.1.2.3", "0.1.2.3", 443);
}

ZTEST(flow_hosts, test_punycode_name_is_accepted)
{
	expect_norm("xn--bcher-kva.example", "xn--bcher-kva.example", 443);
}

ZTEST(flow_hosts, test_name_with_numeric_inner_label_is_accepted)
{
	expect_norm("1a.example.org", "1a.example.org", 443);
	/* not IPv4 spellings: the top label is not numeric */
	expect_norm("1.2.3.a", "1.2.3.a", 443);
	expect_norm("1.2.3.4x", "1.2.3.4x", 443);
	expect_norm("host-1.example.org", "host-1.example.org", 443);
}

ZTEST(flow_hosts, test_label_and_host_length_limits)
{
	char label63[64];
	char label64[65];
	char host65[67];
	char host64[65];
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port = 0U;

	/* one label of 63 characters: accepted */
	memset(label63, 'a', 63U);
	label63[63] = '\0';
	zassert_equal(norm(label63, 443, host, sizeof(host), &port), 0);
	zassert_equal(strlen(host), 63U);

	/* one label of 64 characters: over the label limit */
	memset(label64, 'a', 64U);
	label64[64] = '\0';
	expect_norm_einval(label64);

	/* 62 + "." + 1 = 64 characters in two labels: the host limit, accepted */
	memset(host64, 'b', 62U);
	host64[62] = '.';
	host64[63] = 'x';
	host64[64] = '\0';
	zassert_equal(norm(host64, 443, host, sizeof(host), &port), 0);
	zassert_equal(strlen(host), 64U);

	/* 65 characters in two labels: over the host limit */
	memset(host65, 'c', 63U);
	host65[63] = '.';
	host65[64] = 'x';
	host65[65] = '\0';
	expect_norm_einval(host65);

	/* 66 characters with no port: the host length check, not the label check, refuses it */
	memset(host65, 'd', 33U);
	host65[33] = '.';
	memset(&host65[34], 'e', 32U);
	host65[66] = '\0';
	expect_norm_einval(host65);
}

ZTEST(flow_hosts, test_host_length_cap_is_checked)
{
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port = 0U;
	char four[] = "a.b.c.d";

	zassert_equal(norm(four, 443, host, 3U, &port), -EINVAL);
	zassert_equal(norm(four, 443, host, 0U, &port), -EINVAL);
	zassert_equal(norm(four, 443, host, 8U, &port), 0);
}

/* ---- normalisation: refused forms (SW-014 list) ------------------------------------------- */

ZTEST(flow_hosts, test_userinfo_is_refused)
{
	expect_norm_einval("user@ci.example.org");
	expect_norm_einval("user:pass@ci.example.org");
	expect_norm_einval("@ci.example.org");
}

ZTEST(flow_hosts, test_ipv6_literal_is_refused)
{
	expect_norm_einval("[::1]");
	expect_norm_einval("[::1]:443");
	expect_norm_einval("[2001:db8::1]");
}

ZTEST(flow_hosts, test_non_canonical_ipv4_is_refused)
{
	expect_norm_einval("127.1");
	expect_norm_einval("0x7f.0.0.1");
	expect_norm_einval("010.0.0.1");
	expect_norm_einval("256.1.1.1");
	expect_norm_einval("1.2.3.4.5");
	expect_norm_einval("1.2.3");
	expect_norm_einval("2130706433");
	expect_norm_einval("1.2..3");
	expect_norm_einval("1.2.3.4..");
	expect_norm_einval("1..2.3");
	expect_norm_einval("1.2.3.0000");
	expect_norm_einval("1.2.3.1234");
	expect_norm_einval("1.2.3.");
	expect_norm_einval(".1.2.3.4");
	expect_norm_einval("1.2.3.4.5.");
	expect_norm_einval("1.2.3.-4");
	expect_norm_einval("ci-.example.org");
	expect_norm_einval("-ci.example.org");
	expect_norm_einval("example.123");
}

ZTEST(flow_hosts, test_host_characters_are_refused)
{
	expect_norm_einval("ci.example.org/job");
	expect_norm_einval("ci.example.org?x=1");
	expect_norm_einval("ci example.org");
	expect_norm_einval("ci%2eexample.org");
	expect_norm_einval("bücher.example");
	expect_norm_einval("ci_example.org");
	expect_norm_einval("ci\x01.example.org");
	/* the characters just outside a-z, A-Z and 0-9 */
	expect_norm_einval("ci{example.org");
	expect_norm_einval("ci`example.org");
	expect_norm_einval("ci[example.org");
	expect_norm_einval("ci/example.org");
}

ZTEST(flow_hosts, test_empty_and_dot_only_hosts_are_refused)
{
	expect_norm_einval("");
	expect_norm_einval(".");
	expect_norm_einval("..");
	expect_norm_einval(":443");
	expect_norm_einval("a..b");
	expect_norm_einval(".a");
	expect_norm_einval("a.b..");
}

ZTEST(flow_hosts, test_bad_ports_are_refused)
{
	expect_norm_einval("ci.example.org:");
	expect_norm_einval("ci.example.org:0");
	expect_norm_einval("ci.example.org:00");
	expect_norm_einval("ci.example.org:65536");
	expect_norm_einval("ci.example.org:99999");
	expect_norm_einval("ci.example.org:123456");
	expect_norm_einval("ci.example.org:443a");
	expect_norm_einval("ci.example.org:-1");
	expect_norm_einval("ci.example.org:+443");
	expect_norm_einval("ci.example.org:80:90");
	expect_norm_einval("ci.example.org: 443");
}

ZTEST(flow_hosts, test_default_port_zero_is_refused)
{
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port = 0U;

	zassert_equal(norm("ci.example.org", 0, host, sizeof(host), &port), -EINVAL);
	zassert_equal(norm("ci.example.org:443", 0, host, sizeof(host), &port), 0);
}

ZTEST(flow_hosts, test_authority_longer_than_the_limit_is_refused)
{
	char long_auth[80];

	memset(long_auth, 'a', sizeof(long_auth) - 1U);
	long_auth[sizeof(long_auth) - 1U] = '\0';
	expect_norm_einval(long_auth);
}

ZTEST(flow_hosts, test_null_and_bad_arguments_are_refused)
{
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port = 0U;

	zassert_equal(norm(NULL, 443, host, sizeof(host), &port), -EINVAL);
	zassert_equal(norm("ci.example.org", 443, NULL, sizeof(host), &port), -EINVAL);
	zassert_equal(norm("ci.example.org", 443, host, sizeof(host), NULL), -EINVAL);
}

/* ---- refused addresses and names --------------------------------------------------------- */

ZTEST(flow_hosts, test_fixed_refused_addresses)
{
	zassert_true(flow_host_refused_fixed("127.0.0.1"));
	zassert_true(flow_host_refused_fixed("127.255.255.255"));
	zassert_true(flow_host_refused_fixed("169.254.1.1"));
	zassert_true(flow_host_refused_fixed("169.254.255.255"));
	zassert_true(flow_host_refused_fixed("224.0.0.1"));
	zassert_true(flow_host_refused_fixed("239.255.255.255"));
	zassert_true(flow_host_refused_fixed("0.0.0.0"));
	zassert_true(flow_host_refused_fixed("0.1.2.3"));
	zassert_true(flow_host_refused_fixed("255.255.255.255"));
}

ZTEST(flow_hosts, test_fixed_refused_names_and_malformed_input)
{
	zassert_true(flow_host_refused_fixed("localhost"));
	zassert_true(flow_host_refused_fixed("printer.localhost"));
	zassert_true(flow_host_refused_fixed("a.b.localhost"));
	zassert_true(flow_host_refused_fixed("127.1"));
	zassert_true(flow_host_refused_fixed("2130706433"));
	zassert_true(flow_host_refused_fixed(NULL));
	zassert_true(flow_host_refused_fixed(""));
	/* longer than a host can be: refused without reading past it */
	zassert_true(flow_host_refused_fixed("abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyz"));
}

ZTEST(flow_hosts, test_fixed_allowed_names_and_addresses)
{
	zassert_false(flow_host_refused_fixed("ci.example.org"));
	zassert_false(flow_host_refused_fixed("mylocalhost"));
	zassert_false(flow_host_refused_fixed("localhost.example.org"));
	zassert_false(flow_host_refused_fixed("10.0.0.1"));
	zassert_false(flow_host_refused_fixed("192.168.1.10"));
	zassert_false(flow_host_refused_fixed("172.16.0.1"));
	zassert_false(flow_host_refused_fixed("128.0.0.1"));
	zassert_false(flow_host_refused_fixed("223.255.255.255"));
	zassert_false(flow_host_refused_fixed("169.253.255.255"));
	zassert_false(flow_host_refused_fixed("169.255.0.0"));
	zassert_false(flow_host_refused_fixed("localhos"));
	zassert_false(flow_host_refused_fixed("printer.localhest"));
}

ZTEST(flow_hosts, test_refused_with_own_names_and_address)
{
	struct flow_host_ctx self = self_ctx();

	zassert_true(flow_host_refused(NULL, &self));
	zassert_true(flow_host_refused("localhost", NULL));
	zassert_true(flow_host_refused("127.0.0.1", &self));
	/* own names, compared without case */
	zassert_true(flow_host_refused("lumnal", &self));
	zassert_true(flow_host_refused("lumnal-dev", &self));
	zassert_false(flow_host_refused("lumnal-dev2", &self));
	zassert_false(flow_host_refused("lumnal-dex", &self));
	zassert_false(flow_host_refused("xumnal", &self));
	zassert_false(flow_host_refused("lumna", &self));
	/* own address */
	zassert_true(flow_host_refused("192.168.10.5", &self));
	zassert_false(flow_host_refused("192.168.10.6", &self));
	/* no own names and no own address: nothing extra is refused */
	{
		struct flow_host_ctx none = {.own_names = {NULL, NULL, NULL, NULL}, .own_ipv4 = 0U};

		zassert_false(flow_host_refused("ci.example.org", &none));
		zassert_false(flow_host_refused("192.168.10.5", &none));
		zassert_true(flow_host_refused("0.0.0.0", &none));
	}
	zassert_false(flow_host_refused("ci.example.org", &self));
	zassert_false(flow_host_refused("ci.example.org", NULL));
}

/* ---- allow-list ------------------------------------------------------------------------------ */

ZTEST(flow_hosts, test_allow_list_match_needs_host_and_port)
{
	struct flow_host_entry list[2] = {
		{.host = "ci.example.org", .port = 443},
		{.host = "10.0.0.7", .port = 8080},
	};

	zassert_true(flow_host_allowed(list, 2U, "ci.example.org", 443));
	zassert_true(flow_host_allowed(list, 2U, "10.0.0.7", 8080));
	zassert_false(flow_host_allowed(list, 2U, "ci.example.org", 8443));
	zassert_false(flow_host_allowed(list, 2U, "10.0.0.7", 443));
	zassert_false(flow_host_allowed(list, 2U, "other.example.org", 443));
	/* the second entry is not searched when n is 1 */
	zassert_false(flow_host_allowed(list, 1U, "10.0.0.7", 8080));
	zassert_false(flow_host_allowed(list, 0U, "ci.example.org", 443));
	zassert_false(flow_host_allowed(NULL, 2U, "ci.example.org", 443));
	zassert_false(flow_host_allowed(list, 2U, NULL, 443));
}

/* ---- credential slots (SW-014) ----------------------------------------------------------- */

ZTEST(flow_hosts, test_credential_is_sent_to_the_exact_slot)
{
	struct flow_cred_slot s = jenkins_slot();

	expect_cred(&s, "https", "ci.example.org", 0);
	expect_cred(&s, "https", "ci.example.org:443", 0);
	expect_cred(&s, "https", "ci.example.org:443", 0);
}

ZTEST(flow_hosts, test_credential_host_case_and_trailing_dot_are_the_same_host)
{
	struct flow_cred_slot s = jenkins_slot();

	expect_cred(&s, "https", "CI.EXAMPLE.ORG", 0);
	expect_cred(&s, "https", "ci.example.org.", 0);
	expect_cred(&s, "https", "Ci.Example.Org.:443", 0);
}

ZTEST(flow_hosts, test_credential_other_host_or_suffix_is_not_sent)
{
	struct flow_cred_slot s = jenkins_slot();

	expect_cred(&s, "https", "evil.example.org", -EACCES);
	expect_cred(&s, "https", "ci.example.org.evil.net", -EACCES);
	expect_cred(&s, "https", "example.org", -EACCES);
	expect_cred(&s, "https", "xci.example.org", -EACCES);
	expect_cred(&s, "https", "ci.example.org..", -EACCES);
}

ZTEST(flow_hosts, test_credential_other_port_is_not_sent)
{
	struct flow_cred_slot s = jenkins_slot();

	expect_cred(&s, "https", "ci.example.org:8443", -EACCES);
	expect_cred(&s, "https", "ci.example.org:80", -EACCES);

	s.port = 8443;
	expect_cred(&s, "https", "ci.example.org:8443", 0);
	expect_cred(&s, "https", "ci.example.org", -EACCES);
}

ZTEST(flow_hosts, test_credential_scheme_must_be_https)
{
	struct flow_cred_slot s = jenkins_slot();

	expect_cred(&s, "http", "ci.example.org", -EACCES);
	expect_cred(&s, "http", "ci.example.org:443", -EACCES);
	expect_cred(&s, "HTTPS", "ci.example.org", -EACCES);
	expect_cred(&s, "ftp", "ci.example.org", -EACCES);
	expect_cred(&s, "", "ci.example.org", -EACCES);
}

ZTEST(flow_hosts, test_credential_userinfo_is_not_sent)
{
	struct flow_cred_slot s = jenkins_slot();

	expect_cred(&s, "https", "ci.example.org@evil.net", -EACCES);
	expect_cred(&s, "https", "user@ci.example.org", -EACCES);
	expect_cred(&s, "https", "user:pw@ci.example.org:443", -EACCES);
}

ZTEST(flow_hosts, test_credential_ipv6_and_non_canonical_ipv4_are_not_sent)
{
	struct flow_cred_slot s = jenkins_slot();

	expect_cred(&s, "https", "[::1]", -EACCES);
	expect_cred(&s, "https", "[2001:db8::1]:443", -EACCES);
	expect_cred(&s, "https", "0x7f.0.0.1", -EACCES);
	expect_cred(&s, "https", "2130706433", -EACCES);
}

ZTEST(flow_hosts, test_credential_refused_address_is_not_sent_even_to_a_matching_slot)
{
	struct flow_cred_slot s = {.name = "local", .host = "127.0.0.1", .port = 443};
	struct flow_cred_slot t = {.name = "link", .host = "169.254.10.10", .port = 443};
	struct flow_cred_slot u = {.name = "name", .host = "localhost", .port = 443};

	expect_cred(&s, "https", "127.0.0.1", -EACCES);
	expect_cred(&t, "https", "169.254.10.10", -EACCES);
	expect_cred(&u, "https", "localhost", -EACCES);
}

ZTEST(flow_hosts, test_credential_non_normalised_slot_host_never_matches)
{
	/* the store holds the host normalised; a slot that is not never matches (fails closed) */
	struct flow_cred_slot s = {.name = "upper", .host = "CI.example.org", .port = 443};

	expect_cred(&s, "https", "ci.example.org", -EACCES);
}

ZTEST(flow_hosts, test_credential_null_arguments_are_refused)
{
	struct flow_cred_slot s = jenkins_slot();

	expect_cred(NULL, "https", "ci.example.org", -EACCES);
	expect_cred(&s, NULL, "ci.example.org", -EACCES);
	expect_cred(&s, "https", NULL, -EACCES);
}
