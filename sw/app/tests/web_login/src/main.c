/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-039, TC-390 (SYS-016, SYS-039, SW-031; ADR-0048; plan 39 N5): sessions, marks and the count of
 * wrong passwords, with the real hash. The time is a number.
 */
#include <stdio.h>
#include <string.h>

#include <psa/crypto.h>
#include <zephyr/ztest.h>

#include "web/web_login.h"

#define GOOD "correct horse"
#define SECOND 1000
#define MINUTE (60 * SECOND)
#define HOUR (60LL * MINUTE)

static struct web_login login;
static struct web_password password;
static uint8_t key[WEB_MARK_KEY];
static int64_t now;
static uint32_t wait_s;
static int random_left; /* calls until the generator fails; below 0: never */

psa_status_t __real_mbedtls_psa_external_get_random(void *context, uint8_t *p, size_t len,
						    size_t *got);
psa_status_t __wrap_mbedtls_psa_external_get_random(void *context, uint8_t *p, size_t len,
						    size_t *got)
{
	if (random_left == 0) {
		return PSA_ERROR_HARDWARE_FAILURE;
	}
	random_left--;
	return __real_mbedtls_psa_external_get_random(context, p, len, got);
}

static bool no_mac;
psa_status_t __real_psa_mac_compute(psa_key_id_t with, psa_algorithm_t alg, const uint8_t *in,
				    size_t in_len, uint8_t *mac, size_t cap, size_t *len);
psa_status_t __wrap_psa_mac_compute(psa_key_id_t with, psa_algorithm_t alg, const uint8_t *in,
				    size_t in_len, uint8_t *mac, size_t cap, size_t *len)
{
	return no_mac ? PSA_ERROR_INSUFFICIENT_MEMORY
		      : __real_psa_mac_compute(with, alg, in, in_len, mac, cap, len);
}

static void *setup(void)
{
	zassert_equal(psa_crypto_init(), PSA_SUCCESS);
	random_left = -1;
	zassert_ok(web_hash_make(GOOD, &password));
	return NULL;
}

static uint32_t ends;
static uint8_t ended[WEB_ID_LEN];
static void on_end(const uint8_t id[WEB_ID_LEN])
{
	ends++;
	(void)memcpy(ended, id, sizeof(ended));
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	random_left = -1;
	now = 5 * HOUR;
	(void)memset(key, 7, sizeof(key));
	web_login_init(&login, &password, key);
}

static enum login_result try(const char *with, const char *cookies, struct web_cookies *to)
{
	const struct web_try t = {with, cookies, now};

	(void)memset(to, 0, sizeof(*to));
	return web_login_try(&login, &t, to, &wait_s);
}

/* The cookies as a browser sends them. */
static const char *header(const struct web_cookies *c)
{
	static char text[160];

	(void)snprintf(text, sizeof(text), "__Host-s=%s; __Host-m=%s", c->session, c->mark);
	return text;
}
static const char *mark_only(const struct web_cookies *c)
{
	static char text[160];

	(void)snprintf(text, sizeof(text), "__Host-m=%s", c->mark);
	return text;
}

static struct web_cookies enter(void)
{
	struct web_cookies c;

	zassert_equal(try(GOOD, "", &c), LOGIN_OK);
	return c;
}

static struct web_session *find(const struct web_cookies *c)
{
	return web_login_find(&login, header(c), false, now);
}

ZTEST(web_login, test_a_session)
{
	struct web_cookies c = enter();
	struct web_cookies d = enter();
	struct web_session *s = find(&c);
	char csrf[WEB_ID_TEXT];

	zassert_equal(strlen(c.session), 32U, "128 bits");
	zassert_equal(strlen(c.mark), 48U);
	zassert_not_null(s);
	zassert_not_equal(s, find(&d));
	zassert_true(strcmp(c.session, d.session) != 0);
	web_login_csrf(s, csrf);
	zassert_equal(strlen(csrf), 32U);
	zassert_true(strcmp(csrf, c.session) != 0);
	zassert_true(web_login_csrf_ok(s, csrf));
	zassert_false(web_login_csrf_ok(find(&d), csrf), "the token of another session");
	zassert_false(web_login_csrf_ok(s, ""));
	csrf[31] ^= 1;
	zassert_false(web_login_csrf_ok(s, csrf));
	web_login_end(s);
	zassert_is_null(find(&c));
	zassert_not_null(find(&d));
	web_login_init(&login, &password, key);
	zassert_is_null(find(&d));
}

ZTEST(web_login, test_wrong_cookies)
{
	struct web_cookies c = enter();
	char text[200];
	static const char *const forms[] = {
	    "%s",	    "__Host-s=%s0", "__Host-s=%.31s", "__Host-s=%.31sg", "__Host-s=%.30sG0",
	    "Host-s=%s",    "__Host-t=%s",  "__Host-s%s",     "x__Host-s=%s",	 "__Host-s=;%s",
	    "__Host-s= %s", "__host-s=%s"};
	static const char *const good[] = {"__Host-s=%s", "a=b; __Host-s=%s",
					   "a;;  __Host-s=%s;c=d", "__Host-s=%s;"};

	for (size_t i = 0U; i < ARRAY_SIZE(forms); i++) {
		(void)snprintf(text, sizeof(text), forms[i], c.session);
		zassert_is_null(web_login_find(&login, text, false, now), "%s", text);
	}
	for (size_t i = 0U; i < ARRAY_SIZE(good); i++) {
		(void)snprintf(text, sizeof(text), good[i], c.session);
		zassert_not_null(web_login_find(&login, text, false, now), "%s", text);
	}
	zassert_is_null(web_login_find(&login, "", false, now));
	/* a free place has an id of zeros */
	(void)snprintf(text, sizeof(text), "__Host-s=%032d", 0);
	zassert_is_null(web_login_find(&login, text, false, now));
	for (size_t i = 0U; i < 32U; i++) {
		struct web_cookies d = c;

		d.session[i] = (d.session[i] == '0') ? '1' : '0';
		zassert_is_null(find(&d));
	}
}

ZTEST(web_login, test_the_ends_of_a_session)
{
	struct web_cookies c = enter();
	int64_t start = now;

	now += (15 * MINUTE) - 1;
	zassert_not_null(find(&c), "a request of the user");
	now += (15 * MINUTE) - 1;
	zassert_not_null(web_login_find(&login, header(&c), true, now), "a request of the page");
	now += 1;
	zassert_is_null(find(&c), "it did not extend the session");
	/* a busy user for eight hours */
	c = enter();
	start = now;
	while ((now + (10 * MINUTE)) < (start + (8 * HOUR))) {
		now += 10 * MINUTE;
		zassert_not_null(find(&c));
	}
	now = start + (8 * HOUR) - 1;
	zassert_not_null(find(&c));
	now += 1;
	zassert_is_null(find(&c));
	/* the time of 32 bits starts again after 49.7 days */
	c = enter();
	now += 1LL << 32U;
	zassert_is_null(find(&c));
}

ZTEST(web_login, test_a_third_login)
{
	struct web_cookies a = enter();
	struct web_cookies b;
	struct web_cookies c;

	now += SECOND;
	b = enter();
	now += SECOND;
	zassert_not_null(find(&a));
	c = enter();
	zassert_is_null(find(&a), "the oldest login ends");
	zassert_not_null(find(&b));
	zassert_not_null(find(&c));
	now += SECOND;
	a = enter();
	zassert_is_null(find(&b));
	zassert_not_null(find(&c));
	/* a session that is over gives its place first */
	now += 10 * MINUTE;
	zassert_not_null(find(&c));
	now += 10 * MINUTE;
	b = enter();
	zassert_not_null(find(&c));
	zassert_is_null(find(&a));
	zassert_not_null(find(&b));
}

/* SW-039: an update ends with its session, so each way to end one gives its number. */
ZTEST(web_login, test_each_end_is_reported)
{
	uint8_t first[WEB_ID_LEN];
	struct web_cookies c = enter();

	web_login_on_end(on_end);
	ends = 0U;
	(void)memcpy(first, find(&c)->id, sizeof(first));
	(void)enter();
	zassert_equal(ends, 0U, "there was a free place");
	/* a third login; the first two are of the same time */
	(void)enter();
	zassert_equal(ends, 1U);
	zassert_mem_equal(ended, first, sizeof(first));
	/* logout, and again */
	web_login_end(&login.sessions[0]);
	zassert_equal(ends, 2U);
	web_login_end(&login.sessions[0]);
	zassert_equal(ends, 2U, "one time only");
	/* the time, seen by a request */
	c = enter();
	(void)memcpy(first, find(&c)->id, sizeof(first));
	now += 15 * MINUTE;
	zassert_is_null(find(&c));
	zassert_equal(ends, 4U, "both");
	/* the time, seen by a login */
	c = enter();
	(void)memcpy(first, find(&c)->id, sizeof(first));
	now += 15 * MINUTE;
	(void)enter();
	zassert_equal(ends, 5U);
	zassert_mem_equal(ended, first, sizeof(first));
	/* a new password */
	web_login_init(&login, &password, key);
	zassert_equal(ends, 6U);
	web_login_on_end(NULL);
	(void)enter();
	web_login_init(&login, &password, key);
	zassert_equal(ends, 6U);
}

/* SYS-039: five wrong ones, and then also the right one is refused for a minute. */
static void lock(const char *cookies)
{
	struct web_cookies c;

	for (uint32_t i = 1U; i <= 5U; i++) {
		zassert_equal(wait_s, 0U);
		zassert_equal(try("wrong horse", cookies, &c), LOGIN_WRONG);
	}
	zassert_equal(wait_s, 60U);
	zassert_equal(try(GOOD, cookies, &c), LOGIN_WAIT);
	zassert_equal(c.session[0], '\0');
}

ZTEST(web_login, test_five_wrong_passwords)
{
	struct web_cookies c;

	lock("");
	now += MINUTE - 1;
	zassert_equal(try(GOOD, "", &c), LOGIN_WAIT);
	zassert_equal(wait_s, 1U);
	now += 1;
	zassert_equal(try(GOOD, "", &c), LOGIN_OK);
	/* four, a right one, four: no wait */
	for (uint32_t i = 0U; i < 9U; i++) {
		zassert_equal(try((i == 4U) ? GOOD : "x", "", &c),
			      (i == 4U) ? LOGIN_OK : LOGIN_WRONG);
		zassert_equal(wait_s, 0U);
	}
	zassert_equal(try("x", "", &c), LOGIN_WRONG);
	zassert_equal(wait_s, 60U);
	now += MINUTE;
	wait_s = 0U;
	lock("");
}

ZTEST(web_login, test_a_mark_has_its_own_count)
{
	struct web_cookies one = enter();
	struct web_cookies two = enter();
	struct web_cookies c;
	char text[80];

	lock("");
	/* the browser of the owner can go on */
	zassert_equal(try(GOOD, mark_only(&one), &c), LOGIN_OK);
	zassert_str_equal(c.mark, one.mark, "it keeps its mark");
	zassert_is_null(web_login_find(&login, mark_only(&one), false, now),
			"a mark is no session");
	wait_s = 0U;
	(void)strcpy(text, mark_only(&one));
	lock(text);
	zassert_equal(try(GOOD, mark_only(&two), &c), LOGIN_OK);
	/* a wrong mark is no mark */
	for (size_t i = 0U; i < 48U; i++) {
		struct web_cookies bad = two;

		bad.mark[i] = (bad.mark[i] == '0') ? '1' : '0';
		zassert_equal(try(GOOD, mark_only(&bad), &c), LOGIN_WAIT, "%zu", i);
	}
	/* a new key makes all marks invalid; a restart with the same key does not */
	web_login_init(&login, &password, key);
	wait_s = 0U;
	lock("");
	zassert_equal(try(GOOD, mark_only(&two), &c), LOGIN_OK);
	key[31]++;
	web_login_init(&login, &password, key);
	wait_s = 0U;
	lock("");
	zassert_equal(try(GOOD, mark_only(&two), &c), LOGIN_WAIT);
}

ZTEST(web_login, test_the_oldest_mark_goes)
{
	struct web_cookies marks[WEB_MARKS + 1U];
	struct web_cookies c;
	char text[80];

	for (size_t i = 0U; i < WEB_MARKS; i++) {
		now += SECOND;
		marks[i] = enter();
	}
	wait_s = 0U;
	(void)strcpy(text, mark_only(&marks[1]));
	lock(text);
	now += SECOND;
	zassert_equal(try(GOOD, mark_only(&marks[0]), &c), LOGIN_OK); /* now 2 is the oldest */
	marks[WEB_MARKS] = enter();
	zassert_equal(try(GOOD, text, &c), LOGIN_WAIT, "it is still in the table");
	zassert_equal(try("x", mark_only(&marks[2]), &c), LOGIN_WRONG);
	zassert_equal(try(GOOD, mark_only(&marks[2]), &c), LOGIN_OK, "also outside the table");
}

ZTEST(web_login, test_the_password_again)
{
	struct web_cookies c = enter();
	struct web_cookies other = enter();
	struct web_try t = {"wrong", "", now};
	struct web_cookies got;

	for (uint32_t i = 0U; i < 5U; i++) {
		zassert_equal(web_login_again(&login, find(&c), &t, &wait_s), LOGIN_WRONG);
	}
	zassert_equal(wait_s, 60U);
	t.password = GOOD;
	zassert_equal(web_login_again(&login, find(&c), &t, &wait_s), LOGIN_WAIT);
	zassert_equal(web_login_again(&login, find(&other), &t, &wait_s), LOGIN_OK);
	zassert_equal(try(GOOD, mark_only(&c), &got), LOGIN_WAIT, "one count for both");
	zassert_equal(try(GOOD, "", &got), LOGIN_OK);
}

ZTEST(web_login, test_no_password_and_no_random_numbers)
{
	struct web_cookies c;
	struct web_cookies d;

	for (int i = 0; i < 3; i++) {
		random_left = i;
		zassert_equal(try(GOOD, "", &c), LOGIN_FAULT, "%d", i);
		zassert_equal(c.session[0], '\0');
	}
	random_left = -1;
	c = enter();
	no_mac = true;
	zassert_equal(try(GOOD, "", &d), LOGIN_FAULT);
	wait_s = 0U;
	lock(mark_only(&c));
	no_mac = false;
	zassert_equal(try(GOOD, mark_only(&c), &d), LOGIN_OK, "they counted without a mark");
	now += MINUTE;
	random_left = 3;
	zassert_equal(try(GOOD, "", &c), LOGIN_OK);
	web_login_init(&login, NULL, key);
	zassert_equal(try(GOOD, "", &c), LOGIN_WRONG);
	zassert_equal(try("", mark_only(&c), &c), LOGIN_WRONG);
}

ZTEST_SUITE(web_login, NULL, setup, before, NULL, NULL);
