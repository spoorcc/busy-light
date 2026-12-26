/* SPDX-License-Identifier: Apache-2.0 */
/* TC-389 (SW-030, SYS-012; plan 39 N3): the name server of the setup network. */
#include <stdlib.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "wifi/captive_dns.h"

#define RANDOM_PACKETS 100000U
#define ADDRESS 0x0104A8C0U /* 192.168.4.1 in memory order */

/* id 1234, recursion wanted, one question: captive.apple.com, A, IN */
static const uint8_t question[] = {0x12, 0x34, 0x01, 0x00, 0,	1,   0,	  0,   0, 0,   0,   0,
				   7,	 'c',  'a',  'p',  't', 'i', 'v', 'e', 5, 'a', 'p', 'p',
				   'l',	 'e',  3,    'c',  'o', 'm', 0,	  0,   1, 0,   1};
#define TYPE_AT (sizeof(question) - 3U)

/* A buffer of the exact size, so that ASan sees each access outside. */
static size_t ask(const uint8_t *from, size_t len, uint8_t *to)
{
	uint8_t *p = malloc(CAPTIVE_DNS_MAX);
	size_t n;

	zassert_not_null(p);
	(void)memcpy(p, from, len);
	n = captive_dns_answer(ADDRESS, p, len);
	zassert_true(n <= CAPTIVE_DNS_MAX);
	(void)memcpy(to, p, n);
	free(p);
	return n;
}

ZTEST(captive_dns, test_an_address)
{
	static const uint8_t record[] = {0xC0, 12, 0, 1, 0, 1, 0, 0, 0, 0, 0, 4, 192, 168, 4, 1};
	uint8_t want[sizeof(question) + sizeof(record)];
	uint8_t got[CAPTIVE_DNS_MAX];

	(void)memcpy(want, question, sizeof(question));
	(void)memcpy(&want[sizeof(question)], record, sizeof(record));
	want[2] = 0x85;
	want[3] = 0x00;
	want[7] = 1;
	zassert_equal(ask(question, sizeof(question), got), sizeof(want));
	zassert_mem_equal(got, want, sizeof(want));
}

/* IPv6 and all other kinds: an answer without data, so that the phone goes on at once. */
ZTEST(captive_dns, test_another_kind)
{
	static const uint8_t kinds[][2] = {{28U, 1U}, {65U, 1U}, {1U, 3U}, {255U, 1U}};
	uint8_t p[sizeof(question) + 11U] = {0};
	uint8_t got[CAPTIVE_DNS_MAX];

	for (size_t i = 0U; i < ARRAY_SIZE(kinds); i++) {
		(void)memcpy(p, question, sizeof(question));
		p[11] = 1U; /* one more record behind the question, as EDNS has */
		p[TYPE_AT] = kinds[i][0];
		p[TYPE_AT + 2U] = kinds[i][1];
		zassert_equal(ask(p, sizeof(p), got), sizeof(question), "%zu", i);
		zassert_equal(got[2], 0x85);
		zassert_equal(got[7], 0U, "no answer in it");
		zassert_equal(got[11], 0U, "the last part is away");
	}
	p[TYPE_AT - 1U] = 1U; /* type 257: the high byte counts */
	p[TYPE_AT] = 1U;
	p[TYPE_AT + 2U] = 1U;
	zassert_equal(ask(p, sizeof(p), got), sizeof(question));
}

static size_t ask_changed(size_t at, uint8_t value)
{
	uint8_t p[sizeof(question)];
	uint8_t got[CAPTIVE_DNS_MAX];

	(void)memcpy(p, question, sizeof(p));
	p[at] = value;
	return ask(p, sizeof(p), got);
}

ZTEST(captive_dns, test_no_answer)
{
	uint8_t got[CAPTIVE_DNS_MAX];

	for (size_t len = 0U; len < sizeof(question); len++) {
		zassert_equal(ask(question, len, got), 0U, "cut at %zu", len);
	}
	zassert_equal(ask_changed(2U, 0x81U), 0U, "an answer");
	zassert_equal(ask_changed(2U, 0x09U), 0U, "another kind of request");
	zassert_equal(ask_changed(5U, 0U), 0U, "no question");
	zassert_equal(ask_changed(5U, 2U), 0U, "two questions");
	zassert_equal(ask_changed(4U, 1U), 0U, "257 questions");
	zassert_equal(ask_changed(12U, 0xC0U), 0U, "a pointer to itself");
	zassert_equal(ask_changed(12U, 64U), 0U, "a long label");
	zassert_equal(ask_changed(12U, 63U), 0U, "a label behind the end");
}

ZTEST(captive_dns, test_the_longest_name)
{
	uint8_t p[CAPTIVE_DNS_MAX] = {0, 0, 0, 0, 0, 1};
	uint8_t got[CAPTIVE_DNS_MAX];

	/* 254 bytes of labels and the end: the most that RFC 1035 permits */
	for (size_t at = 12U; at < (12U + 254U); at += 2U) {
		p[at] = 1U;
		p[at + 1U] = 'a';
	}
	p[12U + 255U + 1U] = 1U;
	p[12U + 255U + 3U] = 1U;
	zassert_equal(ask(p, sizeof(p), got), CAPTIVE_DNS_MAX);
	p[12U + 254U] = 1U; /* one label more */
	p[12U + 255U] = 'a';
	p[12U + 256U] = 0U;
	zassert_equal(ask(p, sizeof(p), got), 0U);
}

/* Any input: no access outside, and an answer is a correct one. */
ZTEST(captive_dns, test_random_packets)
{
	uint32_t seed = 1U;
	uint32_t answers = 0U;

	for (uint32_t i = 0U; i < RANDOM_PACKETS; i++) {
		uint8_t p[64];
		uint8_t got[CAPTIVE_DNS_MAX];
		size_t len = sizeof(question);
		size_t n;

		(void)memset(p, 0, sizeof(p));
		(void)memcpy(p, question, sizeof(question));
		for (uint32_t k = 0U; k < 3U; k++) {
			seed = (seed * 1103515245U) + 12345U;
			p[(seed >> 16U) % sizeof(p)] = (uint8_t)(seed >> 8U);
		}
		if ((seed & 0x30U) == 0U) {
			len = (seed >> 20U) % sizeof(p);
		}
		n = ask(p, len, got);
		if (n > 0U) {
			answers++;
			zassert_true(n >= 17U);
			zassert_equal(got[2] & 0xFEU, 0x84U);
			zassert_equal(got[5], 1U);
			zassert_mem_equal(got, p, 2U);
		}
	}
	zassert_between_inclusive(answers, 1000U, RANDOM_PACKETS - 1000U);
}

ZTEST_SUITE(captive_dns, NULL, NULL, NULL, NULL, NULL);
