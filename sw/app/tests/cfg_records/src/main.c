/* SPDX-License-Identifier: Apache-2.0 */
/* Records in a payload (SW-023; TC-371): plan 33, section 4.1 and rules 13 and 14. */
#include <errno.h>
#include <string.h>
#include <zephyr/ztest.h>

#include "cfg/cfg_records.h"
#include "crc32.h"

#define RANDOM_RUNS 1000000U

static uint8_t p[CFG_PAYLOAD_MAX];
static uint8_t to[CFG_PAYLOAD_MAX];

static void before(void *fixture)
{
	ARG_UNUSED(fixture);
	(void)memset(p, 0xEE, sizeof(p));
	(void)memset(to, 0xEE, sizeof(to));
}

ZTEST(cfg_records, test_golden_bytes)
{
	static const uint8_t want[] = {1, 0, 5, 0, 'h', 'e', 'l', 'l', 'o', 0,
				       0, 0, 2, 1, 4,	0,   'a', 'b', 'c', 'd'};
	int len = cfg_records_set(p, 0U, 1U, "hello", 5U);

	zassert_equal(len, 12);
	len = cfg_records_set(p, (size_t)len, 0x0102U, "abcd", 4U);
	zassert_equal(len, (int)sizeof(want));
	zassert_mem_equal(p, want, sizeof(want));
	zassert_equal(cfg_records_check(p, sizeof(want)), sizeof(want));
}

ZTEST(cfg_records, test_replace_and_delete_keep_the_others)
{
	int len = cfg_records_set(p, 0U, 1U, "one", 3U);

	len = cfg_records_set(p, (size_t)len, 2U, "second", 6U);
	len = cfg_records_set(p, (size_t)len, 3U, "x", 1U);
	len = cfg_records_set(p, (size_t)len, 2U, "a longer value", 14U);
	zassert_equal(len, 8 + 8 + 20);
	zassert_equal(cfg_records_get(p, (size_t)len, 2U, to, sizeof(to)), 14);
	zassert_mem_equal(to, "a longer value", 14U);
	len = cfg_records_set(p, (size_t)len, 1U, NULL, 0U);
	zassert_equal(len, 8 + 20);
	zassert_equal(cfg_records_get(p, (size_t)len, 1U, to, sizeof(to)), -ENOENT);
	zassert_equal(cfg_records_get(p, (size_t)len, 3U, to, sizeof(to)), 1);
	zassert_equal(to[0], 'x');
	/* a record that is not there: nothing changes */
	zassert_equal(cfg_records_set(p, (size_t)len, 9U, NULL, 0U), len);
}

ZTEST(cfg_records, test_get_limits)
{
	int len = cfg_records_set(p, 0U, 7U, "12345", 5U);

	zassert_equal(cfg_records_get(p, 0U, 7U, to, sizeof(to)), -ENOENT);
	zassert_equal(cfg_records_get(p, (size_t)len, 7U, to, 4U), -EMSGSIZE);
	zassert_equal(to[0], 0xEE, "nothing is written");
	zassert_equal(cfg_records_get(p, (size_t)len, 7U, to, 5U), 5);
	zassert_equal(to[5], 0xEE);
}

/* Rule 14: a stored value never looks like an image. */
ZTEST(cfg_records, test_text_of_an_image)
{
	int len = cfg_records_set(p, 0U, 1U, "abc", 3U);
	uint32_t crc = crc32_of(p, sizeof(p));

	zassert_equal(cfg_records_set(p, (size_t)len, 2U, "LMN1", 4U), -EINVAL);
	zassert_equal(cfg_records_set(p, (size_t)len, 2U, "xxxxLMN1y", 9U), -EINVAL);
	zassert_equal(crc32_of(p, sizeof(p)), crc, "no change");
	zassert_equal(cfg_records_set(p, (size_t)len, 2U, "xLMN1", 5U), len + 12);
	zassert_equal(cfg_records_set(p, (size_t)len, 2U, "LMN2LMX1LxN1xMN1", 16U), len + 20);
	zassert_equal(cfg_records_set(p, (size_t)len, 2U, "LMN", 3U), len + 8);
}

ZTEST(cfg_records, test_same)
{
	int len = cfg_records_set(p, 0U, 7U, "12345", 5U);

	zassert_true(cfg_records_same(p, (size_t)len, 7U, "12345", 5U));
	zassert_false(cfg_records_same(p, (size_t)len, 7U, "12346", 5U));
	zassert_false(cfg_records_same(p, (size_t)len, 7U, "1234", 4U));
	zassert_false(cfg_records_same(p, (size_t)len, 7U, NULL, 0U));
	zassert_false(cfg_records_same(p, (size_t)len, 8U, "12345", 5U));
	zassert_true(cfg_records_same(p, (size_t)len, 8U, NULL, 0U));
}

ZTEST(cfg_records, test_full_payload)
{
	static uint8_t big[CFG_PAYLOAD_MAX + 1U];
	uint32_t crc;
	int len;

	(void)memset(big, 0x55, sizeof(big));
	zassert_equal(cfg_records_set(p, 0U, 1U, big, sizeof(big)), -ENOSPC);
	zassert_equal(cfg_records_set(p, 0U, 1U, big, CFG_PAYLOAD_MAX - 3U), -ENOSPC);
	len = cfg_records_set(p, 0U, 1U, big, CFG_PAYLOAD_MAX - 4U);
	zassert_equal(len, (int)CFG_PAYLOAD_MAX);
	crc = crc32_of(p, sizeof(p));
	zassert_equal(cfg_records_set(p, (size_t)len, 2U, "a", 1U), -ENOSPC);
	zassert_equal(crc32_of(p, sizeof(p)), crc, "no change");
	/* the old value of the same record gives its room back */
	zassert_equal(cfg_records_set(p, (size_t)len, 1U, big, CFG_PAYLOAD_MAX - 5U), len);
}

ZTEST(cfg_records, test_check_stops_at_the_first_bad_record)
{
	int len = cfg_records_set(p, 0U, 1U, "abc", 3U);
	size_t good = (size_t)len;

	len = cfg_records_set(p, good, 2U, "defg", 4U);
	zassert_equal(cfg_records_check(p, (size_t)len), (size_t)len);
	p[good + 2U] = 5U; /* longer than the payload */
	zassert_equal(cfg_records_check(p, (size_t)len), good);
	p[good + 2U] = 4U;
	p[good] = 1U; /* a number two times */
	zassert_equal(cfg_records_check(p, (size_t)len), good);
	zassert_equal(cfg_records_check(p, good + 3U), good, "a part of a header");
	zassert_equal(cfg_records_check(p, 0U), 0U);
}

ZTEST(cfg_records, test_random_payloads)
{
	uint32_t seed = 0x1234567U;

	for (uint32_t run = 0U; run < RANDOM_RUNS; run++) {
		size_t len;
		size_t good;
		int n;

		for (size_t i = 0U; i < 64U; i += 4U) {
			seed ^= seed << 13;
			seed ^= seed >> 17;
			seed ^= seed << 5;
			/* small numbers often: lengths that fit */
			p[i] = (uint8_t)(seed & 3U);
			p[i + 1U] = ((seed & 0xF00U) == 0U) ? (uint8_t)(seed >> 24) : 0U;
			p[i + 2U] = (uint8_t)((seed >> 12) & 15U);
			p[i + 3U] = ((seed & 0xF0000U) == 0U) ? 1U : 0U;
		}
		len = seed % 65U;
		good = cfg_records_check(p, len);
		zassert_true(good <= len);
		zassert_equal(good % 4U, 0U);
		zassert_equal(cfg_records_check(p, good), good);
		n = cfg_records_set(p, good, (uint16_t)(seed & 3U), "abcdefgh", (seed >> 4) % 9U);
		zassert_true(n >= 0);
		zassert_equal(cfg_records_check(p, (size_t)n), (size_t)n);
		n = cfg_records_get(p, (size_t)n, (uint16_t)(seed & 3U), to, sizeof(to));
		zassert_equal(n, ((((seed >> 4) % 9U) == 0U) ? -ENOENT : (int)((seed >> 4) % 9U)));
	}
}

ZTEST(cfg_records, test_crc32)
{
	const uint8_t *text = (const uint8_t *)"123456789";

	zassert_equal(crc32_of(text, 9U), 0xCBF43926U);
	zassert_equal(crc32_of(text, 0U), 0U);
	for (size_t i = 0U; i <= 9U; i++) {
		zassert_equal(crc32_add(crc32_add(0U, text, i), &text[i], 9U - i), 0xCBF43926U);
	}
}

/* SW-030: a network and its password are stored together or not at all. */
ZTEST(cfg_records, test_all_or_none)
{
	static uint8_t big[CFG_PAYLOAD_MAX];
	struct cfg_change c[3] = {{2U, "network", 7U}, {3U, "password", 8U}, {1U, NULL, 0U}};
	int len = cfg_records_set(p, 0U, 1U, "flow", 4U);

	len = cfg_records_set(p, (size_t)len, 2U, "old", 3U);
	len = cfg_records_set_all(p, (size_t)len, c, 3U);
	zassert_equal(len, 24);
	zassert_equal(cfg_records_check(p, 24U), 24U);
	zassert_equal(cfg_records_get(p, 24U, 1U, to, sizeof(to)), -ENOENT);
	zassert_equal(cfg_records_get(p, 24U, 2U, to, sizeof(to)), 7);
	zassert_mem_equal(to, "network", 7U);
	zassert_equal(cfg_records_get(p, 24U, 3U, to, sizeof(to)), 8);
	/* an error in the last one: nothing changed */
	(void)memcpy(to, p, sizeof(to));
	c[0].from = "another";
	c[2] = (struct cfg_change){1U, "abcdLMN1", 8U};
	zassert_equal(cfg_records_set_all(p, 24U, c, 3U), -EINVAL);
	zassert_mem_equal(p, to, sizeof(to));
	/* exactly full: the old records give their room first, in each order */
	c[1] = (struct cfg_change){3U, big, CFG_PAYLOAD_MAX - 16U};
	c[2] = (struct cfg_change){1U, NULL, 0U};
	zassert_equal(cfg_records_set_all(p, 24U, c, 3U), (int)CFG_PAYLOAD_MAX);
	c[0] = (struct cfg_change){4U, big, CFG_PAYLOAD_MAX - 16U};
	c[1] = (struct cfg_change){3U, NULL, 0U};
	zassert_equal(cfg_records_set_all(p, CFG_PAYLOAD_MAX, c, 2U), (int)CFG_PAYLOAD_MAX);
	/* one byte more, and a length that would go over the end of size_t */
	(void)memcpy(to, p, sizeof(to));
	c[0].n++;
	zassert_equal(cfg_records_set_all(p, CFG_PAYLOAD_MAX, c, 2U), -ENOSPC);
	c[0].n = SIZE_MAX;
	zassert_equal(cfg_records_set_all(p, CFG_PAYLOAD_MAX, c, 2U), -ENOSPC);
	zassert_mem_equal(p, to, sizeof(to));
	zassert_equal(cfg_records_set_all(p, CFG_PAYLOAD_MAX, c, 0U), (int)CFG_PAYLOAD_MAX);
}

ZTEST_SUITE(cfg_records, NULL, NULL, before, NULL, NULL);
