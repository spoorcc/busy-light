/* SPDX-License-Identifier: Apache-2.0 */
/* TC-389 (SW-030, SYS-012; plan 39 N2): the record of the network and the check of the form. */
#include <errno.h>
#include <stdlib.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "wifi/wifi_record.h"

#define MUTANTS 10000U

static uint8_t raw[WIFI_RECORD_MAX];

static struct wifi_login login(size_t ssid, size_t password, uint8_t security)
{
	struct wifi_login l;

	(void)memset(&l, 0, sizeof(l));
	(void)memset(l.ssid, 's', ssid);
	(void)memset(l.password, 'p', password);
	l.security = security;
	return l;
}

/* An exact copy, so that ASan sees a read behind the end. */
static int decode(const uint8_t *from, size_t len, struct wifi_login *to)
{
	uint8_t *copy = malloc(len + 1U);
	int rc;

	zassert_not_null(copy);
	(void)memcpy(&copy[1], from, len);
	rc = wifi_record_decode(&copy[1], len, to);
	free(copy);
	return rc;
}

ZTEST(wifi_record, test_the_form)
{
	static const struct {
		size_t ssid;
		size_t password;
		uint8_t security;
		enum wifi_form want;
	} all[] = {
	    {0U, 8U, WS_PERSONAL, WF_SSID},	 {1U, 8U, WS_PERSONAL, WF_GOOD},
	    {32U, 63U, WS_PERSONAL, WF_GOOD},	 {33U, 8U, WS_PERSONAL, WF_SSID}, /* no end */
	    {5U, 0U, WS_PERSONAL, WF_PASSWORD},	 {5U, 7U, WS_PERSONAL, WF_PASSWORD},
	    {5U, 64U, WS_PERSONAL, WF_PASSWORD}, {5U, 0U, WS_OPEN, WF_GOOD},
	    {5U, 8U, WS_OPEN, WF_PASSWORD},	 {5U, 8U, WS_UNSUPPORTED, WF_SECURITY},
	    {5U, 0U, 255U, WF_SECURITY},
	};

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		struct wifi_login l = login(all[i].ssid, all[i].password, all[i].security);
		struct wifi_login back;
		size_t len;

		zassert_equal(wifi_record_check(&l), all[i].want, "row %zu", i);
		len = wifi_record_encode(&l, raw, sizeof(raw));
		if (all[i].want != WF_GOOD) {
			zassert_equal(len, 0U);
			continue;
		}
		zassert_equal(len, 4U + all[i].ssid + all[i].password);
		zassert_equal(wifi_record_encode(&l, raw, len), len);
		zassert_equal(wifi_record_encode(&l, raw, len - 1U), 0U);
		zassert_ok(decode(raw, len, &back));
		zassert_mem_equal(&back, &l, sizeof(l));
	}
}

ZTEST(wifi_record, test_the_bytes_of_the_record)
{
	static const uint8_t want[] = {1,   1,	 2,   'a', 'b', 8,   '1',
				       '2', '3', '4', '5', '6', '7', '8'};
	struct wifi_login l = {.ssid = "ab", .password = "12345678", .security = WS_PERSONAL};

	zassert_equal(wifi_record_encode(&l, raw, sizeof(raw)), sizeof(want));
	zassert_mem_equal(raw, want, sizeof(want));
}

/* An SSID is bytes, not a text. Only a zero byte does not go into our fields. */
ZTEST(wifi_record, test_each_byte_in_a_name)
{
	for (uint32_t c = 1U; c < 256U; c++) {
		struct wifi_login l = login(3U, 8U, WS_PERSONAL);
		struct wifi_login back;

		l.ssid[1] = (char)c;
		zassert_ok(decode(raw, wifi_record_encode(&l, raw, sizeof(raw)), &back));
		zassert_mem_equal(&back, &l, sizeof(l));
	}
}

static void bad(size_t len)
{
	static const struct wifi_login empty;
	struct wifi_login back;

	(void)memset(&back, 0xA5, sizeof(back));
	zassert_equal(decode(raw, len, &back), -EINVAL);
	zassert_mem_equal(&back, &empty, sizeof(back));
}

ZTEST(wifi_record, test_a_wrong_record)
{
	struct wifi_login l = login(3U, 8U, WS_PERSONAL);
	size_t len = wifi_record_encode(&l, raw, sizeof(raw));
	static const struct {
		size_t at;
		uint8_t value;
	} all[] = {{0U, 0U},  {0U, 2U}, {1U, 0U}, {1U, 2U}, {2U, 0U},  {2U, 2U},  {2U, 33U},
		   {2U, 14U}, {4U, 0U}, {6U, 7U}, {6U, 9U}, {6U, 64U}, {10U, 0U}, {2U, 255U}};

	for (size_t cut = 0U; cut < len; cut++) {
		bad(cut);
	}
	raw[len] = 'x';
	bad(len + 1U);
	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		uint8_t old = raw[all[i].at];

		raw[all[i].at] = all[i].value;
		bad(len);
		raw[all[i].at] = old;
	}
	/* lengths that agree with each other, but are not permitted */
	(void)memset(raw, 'x', sizeof(raw));
	raw[0] = 1U;
	raw[1] = WS_PERSONAL;
	raw[2] = 1U;
	raw[4] = 7U;
	bad(12U);
	raw[4] = 64U;
	bad(69U);
}

ZTEST(wifi_record, test_changed_records)
{
	uint32_t seed = 392U;
	uint32_t good = 0U;

	for (uint32_t i = 0U; i < MUTANTS; i++) {
		struct wifi_login l = login(1U + (i % 32U), 8U + (i % 56U), WS_PERSONAL);
		struct wifi_login back;
		size_t len = wifi_record_encode(&l, raw, sizeof(raw));

		for (uint32_t k = 0U; k <= (i % 3U); k++) {
			seed = (seed * 1664525U) + 1013904223U;
			raw[(seed >> 8) % len] = (uint8_t)(seed >> 24);
		}
		if (decode(raw, len, &back) == 0) {
			good++;
			zassert_equal(wifi_record_check(&back), WF_GOOD);
		}
	}
	zassert_true((good > 0U) && (good < MUTANTS));
}

ZTEST_SUITE(wifi_record, NULL, NULL, NULL, NULL, NULL);
