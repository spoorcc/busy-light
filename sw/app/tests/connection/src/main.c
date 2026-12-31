/* SPDX-License-Identifier: Apache-2.0 */
/* TC-388 (SW-029, SYS-030; plan 38 M2): the address, the login and the certificate of a job. */
#include <errno.h>
#include <stdlib.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "poll/connection.h"

#define CHANGED 10000U
#define T8 "abcdefgh"
#define T64 T8 T8 T8 T8 T8 T8 T8 T8
#define GOOD_URL "https://ci.example.com/job/lamp"

static struct connection c;
static struct connection old;
static uint8_t record[CONNECTION_RECORD_MAX];

static void fill(struct connection *to)
{
	*to = (struct connection){.url = GOOD_URL,
				  .user = "robot",
				  .token = "11aa22",
				  .time_server = "pool.ntp.org",
				  .cert_len = 3U,
				  .cert = {0x30U, 0x01U, 0x00U}};
}

/* Without the zero at the end when the text has the size of the buffer. */
static void text(char *to, size_t cap, const char *from)
{
	(void)memset(to, 0, cap);
	(void)memcpy(to, from, MIN(cap, strlen(from)));
}

static int url(const char *value)
{
	fill(&c);
	text(c.url, sizeof(c.url), value);
	return connection_check(&c);
}

static int login(const char *user, const char *token)
{
	fill(&c);
	text(c.user, sizeof(c.user), user);
	text(c.token, sizeof(c.token), token);
	return connection_check(&c);
}

static int time_server(const char *value)
{
	fill(&c);
	text(c.time_server, sizeof(c.time_server), value);
	return connection_check(&c);
}

static void long_url(char *to, size_t len)
{
	(void)memset(to, 'a', len);
	(void)memcpy(to, "https://h/", 10U);
	to[len] = '\0';
}

ZTEST(connection, test_url)
{
	static const char *const bad[] = {"",
					  "/",
					  "http://ci.example.com/job/lamp",
					  "HTTPS://ci.example.com/job/lamp",
					  "https://",
					  "https://ci.example.com",
					  "https://ci.example.com/",
					  "https://ci.example.com///",
					  "https://me:pw@ci.example.com/job/x",
					  "https://ci.example.com/job/x?a=1",
					  "https://ci.example.com/job/x#a",
					  "https://ci.example.com/job/a b",
					  "https://ci.example.com/job/\"x",
					  "https://ci.example.com/job/\\x",
					  "https://ci.example.com/job/\x7f",
					  "https://ci.example.com/job/\xC3\xA9",
					  "https://ci.example.com/job/x\r\nA: b",
					  "https://ci.example.com:0/job/x",
					  "https://ci.example.com:65536/job/x",
					  "https://[::1]/job/x"};
	char longest[CONNECTION_URL_MAX + 3U];

	zassert_ok(url("https://CI.Example.com:8443/job/a%252Fb/~x!//"));
	zassert_str_equal(c.url, "https://CI.Example.com:8443/job/a%252Fb/~x!");
	zassert_str_equal(c.host, "ci.example.com");
	zassert_equal(c.port, 8443U);
	zassert_str_equal(&c.url[c.path], "/job/a%252Fb/~x!");
	zassert_ok(url("https://192.168.1.9/job/x"));
	zassert_equal(c.port, 443U);
	for (size_t i = 0U; i < ARRAY_SIZE(bad); i++) {
		zassert_equal(url(bad[i]), -CONNECTION_URL, "%s", bad[i]);
	}
	long_url(longest, CONNECTION_URL_MAX);
	zassert_ok(url(longest));
	long_url(longest, CONNECTION_URL_MAX + 1U);
	zassert_equal(url(longest), -CONNECTION_URL, "no zero at the end");
}

ZTEST(connection, test_login)
{
	zassert_ok(login("", ""), "no login");
	zassert_ok(login("a b~", "!~"));
	zassert_ok(login(T64, T64));
	zassert_equal(login(T64 "x", "t"), -CONNECTION_USER);
	zassert_equal(login("u", T64 "x"), -CONNECTION_TOKEN);
	zassert_equal(login("a:b", "t"), -CONNECTION_USER);
	zassert_equal(login("a\"", "t"), -CONNECTION_USER);
	zassert_equal(login("a\n", "t"), -CONNECTION_USER);
	zassert_equal(login("", "t"), -CONNECTION_USER);
	zassert_equal(login("u", ""), -CONNECTION_TOKEN);
	zassert_equal(login("u", "a b"), -CONNECTION_TOKEN);
	zassert_equal(login("u", "a\\"), -CONNECTION_TOKEN);
	zassert_ok(login("u", "a:b"));
}

ZTEST(connection, test_certificate_and_time_server)
{
	fill(&c);
	c.cert_len = 0U;
	zassert_equal(connection_check(&c), -CONNECTION_CERT);
	c.cert_len = CONNECTION_CERT_MAX;
	zassert_ok(connection_check(&c));
	c.cert_len = CONNECTION_CERT_MAX + 1U;
	zassert_equal(connection_check(&c), -CONNECTION_CERT);
	zassert_ok(time_server("10.0.0.1:1123"));
	zassert_ok(time_server(""), "the network or a public one (plan 39)");
	zassert_equal(time_server("a b"), -CONNECTION_TIME);
	zassert_equal(time_server("host:0"), -CONNECTION_TIME);
	zassert_equal(time_server("https://host"), -CONNECTION_TIME);
	zassert_equal(time_server(T64 "x"), -CONNECTION_TIME);
	zassert_equal(time_server(T64), -CONNECTION_TIME, "a label of 64");
	zassert_ok(time_server(T8 "." T8 "." T8 "." T8 "." T8 "." T8 "." T8 ".x"));
}

/* The form of the page: login and certificate empty, as the user left them. */
static int keep(const char *address, const char *user, const char *token)
{
	fill(&old);
	zassert_ok(connection_check(&old));
	fill(&c);
	text(c.url, sizeof(c.url), address);
	text(c.user, sizeof(c.user), user);
	text(c.token, sizeof(c.token), token);
	c.cert_len = 0U;
	(void)memset(c.cert, 0, sizeof(c.cert));
	return connection_keep(&c, &old);
}

ZTEST(connection, test_keep_the_token)
{
	zassert_ok(keep("https://CI.example.com:443/job/other/", "robot", ""));
	zassert_str_equal(c.token, "11aa22", "another job on the same server");
	zassert_equal(c.cert_len, 3U);
	zassert_mem_equal(c.cert, old.cert, 3U);
	zassert_ok(connection_check(&c));

	zassert_equal(keep("https://evil.example.com/job/lamp", "robot", ""),
		      -CONNECTION_TOKEN_AGAIN);
	zassert_str_equal(c.token, "");
	zassert_equal(keep("https://ci.example.com:444/job/lamp", "robot", ""),
		      -CONNECTION_TOKEN_AGAIN);
	zassert_equal(keep(GOOD_URL, "Robot", ""), -CONNECTION_TOKEN_AGAIN);
	zassert_equal(keep("ftp://x/y", "robot", ""), -CONNECTION_URL);

	zassert_ok(keep("https://evil.example.com/job/lamp", "robot", "new"));
	zassert_str_equal(c.token, "new");
	zassert_ok(keep(GOOD_URL, "", ""), "no login");
	zassert_str_equal(c.token, "", "the old token is dropped");
	zassert_ok(connection_check(&c));
}

ZTEST(connection, test_keep_with_another_certificate)
{
	fill(&old);
	zassert_ok(connection_check(&old));
	fill(&c);
	c.token[0] = '\0';
	zassert_ok(connection_keep(&c, &old), "the same certificate again");
	zassert_str_equal(c.token, "11aa22");

	c.token[0] = '\0';
	c.cert[2] ^= 1U;
	zassert_equal(connection_keep(&c, &old), -CONNECTION_TOKEN_AGAIN);
	zassert_str_equal(c.token, "");
	c.cert[2] ^= 1U;
	c.cert_len = 2U;
	zassert_equal(connection_keep(&c, &old), -CONNECTION_TOKEN_AGAIN);
	c.cert_len = CONNECTION_CERT_MAX + 1U;
	zassert_equal(connection_keep(&c, &old), -CONNECTION_TOKEN_AGAIN);
}

ZTEST(connection, test_keep_without_an_old_one)
{
	(void)memset(&old, 0, sizeof(old));
	fill(&c);
	c.cert_len = 0U;
	zassert_ok(connection_keep(&c, &old));
	zassert_equal(connection_check(&c), -CONNECTION_CERT);
	fill(&c);
	c.token[0] = '\0';
	zassert_equal(connection_keep(&c, &old), -CONNECTION_TOKEN_AGAIN);
}

/* The input is a copy of its exact size, so that ASan sees a read behind the end. */
static int decode(const uint8_t *from, size_t len)
{
	uint8_t *copy = malloc((len > 0U) ? len : 1U);
	int rc;

	zassert_not_null(copy);
	(void)memcpy(copy, from, len);
	rc = connection_decode(&c, copy, len);
	free(copy);
	if (rc != 0) {
		zassert_equal(rc, -EBADMSG);
		for (size_t i = 0U; i < sizeof(c); i++) {
			zassert_equal(((const uint8_t *)&c)[i], 0U, "a refused record leaves data");
		}
	}
	return rc;
}

ZTEST(connection, test_record)
{
	size_t len;

	fill(&old);
	zassert_ok(connection_check(&old));
	len = connection_encode(&old, record, sizeof(record));
	zassert_equal(len, 7U + 31U + 5U + 6U + 12U + 3U);
	zassert_ok(decode(record, len));
	zassert_mem_equal(&c, &old, sizeof(c));
	for (size_t n = 0U; n < len; n++) {
		zassert_equal(decode(record, n), -EBADMSG, "%zu bytes", n);
		zassert_equal(connection_encode(&old, record, n), 0U);
	}
	zassert_equal(connection_encode(&old, record, len), len);
	record[len] = 0U;
	zassert_equal(decode(record, len + 1U), -EBADMSG, "a byte too many");
	record[0] = 3U;
	zassert_equal(decode(record, len), -EBADMSG, "another version");
	record[0] = 0U;
	zassert_equal(decode(record, len), -EBADMSG, "another version");
}

/* TC-400: the permission is in the version, so a record of an older firmware has it off. */
ZTEST(connection, test_record_with_old_encryption)
{
	size_t len;

	fill(&old);
	zassert_ok(connection_check(&old));
	len = connection_encode(&old, record, sizeof(record));
	zassert_equal(record[0], 1U);
	zassert_ok(decode(record, len));
	zassert_false(c.old);
	old.old = true;
	zassert_equal(connection_encode(&old, record, sizeof(record)), len);
	zassert_equal(record[0], 2U);
	zassert_ok(decode(record, len));
	zassert_true(c.old);
	zassert_mem_equal(&c, &old, sizeof(c));
}

/* TC-400: a new server never starts with the permission. */
static bool permitted(const char *address, bool asked)
{
	fill(&c);
	text(c.url, sizeof(c.url), address);
	c.old = asked;
	zassert_ok(connection_keep(&c, &old));
	return c.old;
}

ZTEST(connection, test_old_encryption_is_for_one_server)
{
	(void)memset(&old, 0, sizeof(old));
	zassert_false(permitted(GOOD_URL, true), "the first connection");
	fill(&old);
	zassert_ok(connection_check(&old));
	zassert_true(permitted(GOOD_URL, true));
	old.old = true;
	zassert_true(permitted("https://CI.example.com:443/job/other/", true), "another job");
	zassert_false(permitted("https://ci2.example.com/job/lamp", true));
	zassert_false(permitted("https://ci.example.com:444/job/lamp", true));
	zassert_false(permitted(GOOD_URL, false), "the user turned it off");
}

ZTEST(connection, test_longest_record)
{
	size_t len;

	fill(&old);
	long_url(old.url, CONNECTION_URL_MAX);
	(void)memset(old.user, 'u', CONNECTION_TEXT_MAX);
	(void)memset(old.token, 't', CONNECTION_TEXT_MAX);
	text(old.time_server, sizeof(old.time_server),
	     T8 "." T8 "." T8 "." T8 "." T8 "." T8 "." T8 ".x");
	(void)memset(old.cert, 0xA5, CONNECTION_CERT_MAX);
	old.cert_len = CONNECTION_CERT_MAX;
	zassert_ok(connection_check(&old));
	len = connection_encode(&old, record, sizeof(record));
	zassert_equal(len, CONNECTION_RECORD_MAX - CONNECTION_TEXT_MAX + strlen(old.time_server));
	zassert_ok(decode(record, len));
	zassert_mem_equal(&c, &old, sizeof(c));
}

/* A field that its own rule refuses, and lengths above the limits. */
ZTEST(connection, test_wrong_records)
{
	size_t len;

	fill(&old);
	zassert_ok(connection_check(&old));
	len = connection_encode(&old, record, sizeof(record));
	record[CONNECTION_HEAD + 4U] = (uint8_t)'x'; /* "httpx" */
	zassert_equal(decode(record, len), -EBADMSG);
	(void)connection_encode(&old, record, sizeof(record));
	record[CONNECTION_HEAD + 31U + 1U] = 0U; /* a zero in the user */
	zassert_equal(decode(record, len), -EBADMSG);
	(void)memset(record, 'a', sizeof(record));
	record[0] = 1U;
	record[1] = CONNECTION_URL_MAX + 1U;
	zassert_equal(decode(record, sizeof(record)), -EBADMSG);
	record[1] = 10U;
	record[2] = CONNECTION_TEXT_MAX + 1U;
	zassert_equal(decode(record, sizeof(record)), -EBADMSG);
	record[2] = 0U;
	record[3] = 0U;
	record[4] = 1U;
	record[5] = 0xC9U; /* 1481 */
	record[6] = 0x05U;
	zassert_equal(decode(record, sizeof(record)), -EBADMSG);
}

ZTEST(connection, test_changed_records)
{
	static uint8_t changed[CONNECTION_RECORD_MAX];
	uint32_t seed = 38U;
	uint32_t accepted = 0U;
	size_t len;

	fill(&old);
	zassert_ok(connection_check(&old));
	len = connection_encode(&old, record, sizeof(record));
	for (uint32_t i = 0U; i < CHANGED; i++) {
		(void)memcpy(changed, record, len);
		for (uint32_t k = 0U; k <= (i % 3U); k++) {
			seed = (seed * 1664525U) + 1013904223U;
			changed[(seed >> 8) % len] = (uint8_t)(seed >> 24);
		}
		if (decode(changed, len) == 0) {
			accepted++;
			zassert_equal(connection_encode(&c, changed, sizeof(changed)), len);
		}
	}
	TC_PRINT("%u of %u changed records are still correct\n", accepted, CHANGED);
	zassert_between_inclusive(accepted, 1U, CHANGED - 1U);
}

ZTEST_SUITE(connection, NULL, NULL, NULL, NULL, NULL);
