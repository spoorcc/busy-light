/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The poll thread with a false client, false flows and a false flash (TC-387, TC-388, TC-006,
 * TC-010; SYS-006, SYS-010, SW-028, SW-029; plan 38 M7a). Time is the simulated clock.
 */
#include <errno.h>
#include <stdio.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/net/net_ip.h>
#include <zephyr/ztest.h>

#include "certs.h"
#include "cfg/cfg_service.h"
#include "fake_flash.h"
#include "flow_thread.h"
#include "net/net_limit.h"
#include "poll/poll_client.h"
#include "poll/poll_clock.h"
#include "poll/poll_plan.h"
#include "poll/poll_thread.h"
#include "update/update_job.h"

#define TOKEN "s3cret"
#define CALLS_MAX 64U

static struct fake_flash flash;

static struct {
	/* what the next polls do */
	enum poll_reason reason;
	const char *state;
	uint32_t before_ms; /* the login goes out after this time */
	uint32_t after_ms;
	/* what happened */
	const struct connection *c;
	uint32_t calls;
	uint32_t logins;
	uint32_t forgets; /* of the time */
	bool again;
	char url[CONNECTION_URL_MAX + 1U];
	char time_server[CONNECTION_TEXT_MAX + 1U];
	uint32_t start_ms[CALLS_MAX];
	size_t place;
} client;

static struct {
	uint32_t interval_ms;
	uint32_t looks;
	uint32_t load;
	int rc; /* of the two calls below */
	uint32_t results;
	uint32_t failures;
	uint32_t failed_now;
	uint32_t start_ms;
	char state[FLOW_TEXT_MAX + 1U];
} flow;

static bool updating;
bool update_job_busy(void) { return updating; }

void net_limit_join(size_t index) { client.place = index; }
void poll_clock_forget(void) { client.forgets++; }

enum poll_reason poll_client_run(const struct connection *c, bool again, bool (*same)(void),
				 struct poll_answer *to)
{
	client.c = c;
	client.again = again;
	client.start_ms[client.calls % CALLS_MAX] = k_uptime_get_32();
	client.calls++;
	(void)strcpy(client.url, c->url);
	(void)strcpy(client.time_server, c->time_server);
	*to = (struct poll_answer){0};
	k_msleep((int32_t)client.before_ms);
	if (!same()) {
		return POLL_ABANDONED;
	}
	client.logins++;
	zassert_str_equal(c->token, TOKEN, "the copy does not change during a poll");
	k_msleep((int32_t)client.after_ms);
	*to = (struct poll_answer){(client.reason == POLL_OK) ? client.state : NULL,
				   (client.reason == POLL_LOGIN) ? 401U : 200U, true};
	return client.reason;
}

uint32_t flow_thread_poll(uint32_t *load)
{
	flow.looks++;
	*load = flow.load;
	return flow.interval_ms;
}

int flow_thread_poll_result(const char *state, uint32_t start_ms)
{
	if (flow.rc != 0) {
		return flow.rc;
	}
	if (state == NULL) {
		flow.failures++;
		return 0;
	}
	flow.results++;
	flow.start_ms = start_ms;
	(void)strcpy(flow.state, state);
	return 0;
}

int flow_thread_poll_failed(void)
{
	flow.failed_now += (flow.rc == 0) ? 1U : 0U;
	return flow.rc;
}

/* The main loop, which saves. */
static void loop(uint32_t ms)
{
	int64_t end = k_uptime_get() + ms;

	while (k_uptime_get() < end) {
		cfg_service_step(k_uptime_get_32());
		k_msleep(10);
	}
}

static void fill(struct connection *c, const char *url)
{
	(void)memset(c, 0, sizeof(*c));
	(void)strcpy(c->url, url);
	(void)strcpy(c->user, "robot");
	(void)strcpy(c->token, TOKEN);
	(void)strcpy(c->time_server, "time.example.com");
	(void)memcpy(c->cert, authority, sizeof(authority));
	c->cert_len = sizeof(authority);
}

static bool is_zero(const void *data, size_t n)
{
	const uint8_t *p = data;

	for (size_t i = 0U; i < n; i++) {
		if (p[i] != 0U) {
			return false;
		}
	}
	return true;
}

static int set(const char *url)
{
	static struct connection c;
	int rc;

	fill(&c, url);
	rc = poll_thread_set(&c);
	zassert_true(is_zero(&c, sizeof(c)), "the caller has no token left");
	return rc;
}

static struct poll_info info(void)
{
	struct poll_info now;

	poll_thread_info(&now);
	return now;
}

static void find_poll(const struct k_thread *thread, void *to)
{
	if (strcmp(k_thread_name_get((k_tid_t)thread), "poll") == 0) {
		*(k_tid_t *)to = (k_tid_t)thread;
	}
}

/* A new start of the device with the flash as it is. The poll thread sleeps, so it has no lock. */
static char cert_thread[CONFIG_THREAD_MAX_NAME_LEN];
int __real_poll_cert_check(const uint8_t *der, size_t len, struct poll_cert_info *to);
int __wrap_poll_cert_check(const uint8_t *der, size_t len, struct poll_cert_info *to)
{
	if (cert_thread[0] == '\0') { /* the first one */
		(void)k_thread_name_copy(k_current_get(), cert_thread, sizeof(cert_thread));
	}
	return __real_poll_cert_check(der, len, to);
}

static void restart(void)
{
	k_tid_t poll = NULL;

	(void)poll_thread_remove(); /* a new device has no connection in RAM */
	k_thread_foreach(find_poll, &poll);
	if (poll != NULL) {
		k_thread_abort(poll);
	}
	fake_power_on(&flash);
	(void)cfg_service_init(CFG_CONNECTION, &flash.api);
	poll_thread_start();
}

/* One time, before the first poll_thread_online: a device that starts without a network. */
static void *first_start(void)
{
	static const char *const url = "https://ci.example.com/job/a";

	fake_init(&flash, 1U);
	client.state = "success";
	flow.interval_ms = 30000U;
	(void)cfg_service_init(CFG_CONNECTION, &flash.api);
	poll_thread_start();
	zassert_ok(set(url));
	loop(65000U);
	zassert_equal(client.calls, 0U, "no poll before there is a network");
	poll_thread_online(true, 0U);
	loop(100U);
	zassert_equal(client.calls, 1U, "at once");
	return NULL;
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	loop(30000U); /* no poll of the last test runs */
	fake_init(&flash, 1U);
	(void)memset(&flow, 0, sizeof(flow));
	flow.interval_ms = 30000U;
	poll_thread_online(true, 0U);
	restart();
	loop(1000U);
	(void)memset(&client, 0, sizeof(client));
	client.reason = POLL_OK;
	client.state = "success";
	flow.results = 0U;
}

ZTEST(poll_thread, test_polls_at_the_interval)
{
	uint32_t start = k_uptime_get_32();
	struct poll_info now = info();

	zassert_str_equal(now.url, "");
	zassert_equal(now.reason, POLL_NEVER);
	loop(60000U);
	zassert_equal(client.calls, 0U, "no connection");
	zassert_ok(set("https://a.example/job/x/"));
	now = info();
	zassert_equal(now.reason, POLL_NEVER);
	zassert_equal(now.age_ms, 0U);
	client.after_ms = 700U;
	loop(100000U);
	zassert_equal(client.calls, 4U);
	zassert_equal(client.forgets, 1U, "once for each change");
	zassert_true((client.start_ms[0] - start) < 60300U, "at once");
	for (uint32_t i = 1U; i < 4U; i++) {
		uint32_t gap = client.start_ms[i] - client.start_ms[i - 1U];

		zassert_within(gap, 30000U, 50U, "from start to start: %u", gap);
	}
	zassert_equal(flow.results, 1U + 4U, "unknown at the change, and four states");
	zassert_str_equal(flow.state, "success");
	zassert_equal(flow.start_ms, client.start_ms[3], "SYS-009: the start of the request");
	now = info();
	zassert_str_equal(now.url, "https://a.example/job/x");
	zassert_str_equal(now.user, "robot");
	zassert_str_equal(now.time_server, "time.example.com");
	zassert_str_equal(now.cert.name, "Example CA");
	zassert_str_equal(now.state, "success");
	zassert_equal(now.reason, POLL_OK);
	zassert_equal(now.http, 200U);
	zassert_equal(now.tries_left, POLL_LOGINS_MAX);
	zassert_true(now.token);
	zassert_within(now.age_ms, k_uptime_get_32() - client.start_ms[3] - 700U, 20U);
	zassert_true(is_zero(client.c, sizeof(*client.c)), "no token between two polls");
	flow.interval_ms = 0U;
	loop(100000U);
	zassert_equal(client.calls, 4U, "a flow without Jenkins");
}

/* It looks each 200 ms, not at each tick of the clock (RV-052). */
ZTEST(poll_thread, test_the_thread_rests)
{
	loop(10000U);
	zassert_between_inclusive(flow.looks, 40U, 60U, "no connection: %u", flow.looks);
	zassert_ok(set("https://a.example/a"));
	loop(1000U);
	flow.looks = 0U;
	loop(10000U);
	zassert_between_inclusive(flow.looks, 40U, 60U, "between two polls: %u", flow.looks);
	flow.interval_ms = 0U;
	loop(60000U);
	flow.looks = 0U;
	loop(10000U);
	zassert_between_inclusive(flow.looks, 40U, 60U, "no Jenkins: %u", flow.looks);
}

ZTEST(poll_thread, test_a_change_before_the_login)
{
	client.before_ms = 3000U;
	zassert_ok(set("https://a.example/a"));
	loop(1000U);
	zassert_equal(client.calls, 1U);
	zassert_ok(set("https://a.example/b"));
	loop(2500U);
	zassert_equal(client.logins, 0U, "no login after the change");
	zassert_equal(info().reason, POLL_NEVER);
	loop(3500U);
	zassert_equal(client.calls, 2U);
	zassert_str_equal(client.url, "https://a.example/b");
	zassert_equal(client.logins, 1U);
	zassert_equal(info().reason, POLL_OK);
}

/* Results that come after a change or a removal do not count. */
ZTEST(poll_thread, test_late_results)
{
	static const enum poll_reason late[] = {POLL_OK, POLL_LOGIN, POLL_CERT_DATE};

	for (size_t i = 0U; i < ARRAY_SIZE(late); i++) {
		uint32_t calls = client.calls;

		client.reason = late[i];
		client.after_ms = 3000U;
		zassert_ok(set("https://a.example/a"));
		loop(2500U); /* at least 2 s after the start of the last poll */
		zassert_equal(client.calls, calls + 1U);
		zassert_ok(set("https://a.example/b"));
		flow.results = 0U;
		flow.failures = 0U;
		client.after_ms = 0U;
		client.reason = POLL_OK;
		loop(3500U);
		zassert_equal(client.calls, calls + 2U);
		zassert_false(client.again);
		zassert_equal(flow.results, 1U, "only that of the new connection");
		zassert_equal(flow.failures, 0U);
		zassert_equal(info().tries_left, POLL_LOGINS_MAX);
	}
}

ZTEST(poll_thread, test_late_results_after_a_removal)
{
	static const enum poll_reason late[] = {POLL_OK, POLL_LOGIN, POLL_CERT_DATE};

	for (size_t i = 0U; i < ARRAY_SIZE(late); i++) {
		uint32_t calls = client.calls;

		client.reason = late[i];
		client.after_ms = 3000U;
		zassert_ok(set("https://a.example/a"));
		loop(2500U);
		zassert_equal(client.calls, calls + 1U);
		zassert_ok(poll_thread_remove());
		zassert_str_equal(flow.state, "unknown");
		flow.results = 0U;
		flow.failures = 0U;
		loop(60000U);
		zassert_equal(client.calls, calls + 1U);
		zassert_equal(flow.results, 0U);
		zassert_equal(flow.failures, 0U);
		zassert_equal(info().reason, POLL_NEVER);
		zassert_equal(info().tries_left, POLL_LOGINS_MAX);
		zassert_str_equal(info().url, "");
		zassert_false(info().token);
		zassert_equal(cfg_service_state(CFG_CONNECTION), CFG_WIPED);
		restart();
	}
}

/* The stop of the polls does not show on the ring after a removal (RV-052). */
ZTEST(poll_thread, test_a_removal_after_the_stop)
{
	client.reason = POLL_LOGIN;
	zassert_ok(set("https://a.example/a"));
	loop(482000U);
	zassert_equal(info().tries_left, 0U);
	zassert_equal(flow.failed_now, 1U);
	flow.rc = -EAGAIN;
	flow.load++; /* the error is due again, but the load runs */
	loop(500U);
	zassert_ok(poll_thread_remove());
	flow.rc = 0;
	loop(5000U);
	zassert_equal(flow.failed_now, 1U);
}

ZTEST(poll_thread, test_three_refused_logins)
{
	client.reason = POLL_LOGIN;
	zassert_ok(set("https://a.example/a"));
	loop(1000U);
	zassert_equal(info().tries_left, 2U);
	zassert_equal(info().http, 401U);
	flow.load++; /* another flow does not shorten the wait or start the count again */
	loop(238000U);
	zassert_equal(client.calls, 1U);
	loop(2000U);
	zassert_equal(client.calls, 2U);
	zassert_equal(flow.failed_now, 0U);
	loop(240000U);
	zassert_equal(client.calls, 3U);
	zassert_equal(info().tries_left, 0U);
	zassert_equal(flow.failures, 3U);
	zassert_equal(flow.failed_now, 1U, "at the stop");
	loop(3600000U);
	zassert_equal(client.calls, 3U, "no fourth login");
	zassert_equal(flow.failed_now, 1U);
	flow.rc = -EAGAIN;
	flow.load++;
	loop(1000U);
	zassert_equal(flow.failed_now, 1U);
	flow.rc = 0;
	loop(300U);
	zassert_equal(flow.failed_now, 2U, "after each load of a flow");
	loop(1000U);
	zassert_equal(flow.failed_now, 2U);
	zassert_equal(client.calls, 3U);
	/* the same connection again: the user permits three more */
	zassert_ok(set("https://a.example/a"));
	loop(300U);
	zassert_equal(client.calls, 4U);
	zassert_equal(info().tries_left, 2U);
	client.reason = POLL_OK;
	loop(241000U);
	zassert_equal(info().tries_left, 3U, "a good poll clears the count");
}

ZTEST(poll_thread, test_a_login_refused_after_a_load_counts)
{
	client.reason = POLL_LOGIN;
	client.after_ms = 1000U;
	zassert_ok(set("https://a.example/a"));
	loop(500U);
	flow.load++;
	loop(1000U);
	zassert_equal(info().tries_left, 2U);
	zassert_equal(flow.failures, 1U);
	loop(200000U);
	zassert_equal(client.calls, 1U);
}

ZTEST(poll_thread, test_another_flow_gets_a_poll_soon)
{
	flow.interval_ms = 3600000U;
	zassert_ok(set("https://a.example/a"));
	loop(1000U);
	zassert_equal(client.calls, 1U);
	flow.load++;
	loop(800U);
	zassert_equal(client.calls, 1U, "2 s from start to start");
	loop(500U);
	zassert_equal(client.calls, 2U);
	loop(60000U);
	zassert_equal(client.calls, 2U);
	client.reason = POLL_TIMEOUT;
	flow.load++;
	loop(500U);
	zassert_equal(client.calls, 3U);
	loop(298000U);
	zassert_equal(client.calls, 3U);
	loop(3000U);
	zassert_equal(client.calls, 4U, "SYS-006: 300 s after a failure");
}

ZTEST(poll_thread, test_a_load_during_the_post)
{
	zassert_ok(set("https://a.example/a"));
	flow.rc = -EAGAIN;
	loop(500U);
	zassert_equal(client.calls, 1U);
	zassert_equal(info().reason, POLL_NEVER, "it tries again");
	flow.rc = 0;
	loop(100U);
	zassert_str_equal(flow.state, "success");
	zassert_equal(info().reason, POLL_OK);
	flow.rc = -EAGAIN;
	client.reason = POLL_NOT_FOUND;
	loop(29000U);
	zassert_equal(client.calls, 1U);
	loop(3000U);
	zassert_equal(client.calls, 2U);
	zassert_equal(info().reason, POLL_NOT_FOUND, "after 1 s the page has it");
	zassert_equal(flow.failures, 0U);
	flow.rc = -ENOENT;
	client.reason = POLL_OK;
	loop(30000U);
	zassert_equal(info().reason, POLL_OK, "a flow without the node now");
}

ZTEST(poll_thread, test_a_change_during_the_post)
{
	zassert_ok(set("https://a.example/a"));
	flow.rc = -EAGAIN;
	loop(300U);
	zassert_equal(client.calls, 1U);
	zassert_ok(set("https://a.example/b"));
	flow.rc = 0;
	flow.results = 0U;
	loop(1000U);
	zassert_equal(flow.results, 0U);
	zassert_equal(info().reason, POLL_NEVER);
}

ZTEST(poll_thread, test_the_time_server_after_a_wrong_date)
{
	client.reason = POLL_CERT_DATE;
	zassert_ok(set("https://a.example/a"));
	loop(1000U);
	zassert_false(client.again);
	loop(30000U);
	zassert_equal(client.calls, 2U);
	zassert_true(client.again);
	client.reason = POLL_OK;
	loop(60000U);
	zassert_equal(client.calls, 4U);
	zassert_false(client.again);
	client.reason = POLL_CERT_DATE;
	loop(30000U);
	zassert_ok(set("https://a.example/a"));
	loop(2500U);
	zassert_false(client.again, "another connection");
}

/* A refused change changes nothing: the old connection is polled at its own times. */
static void expect_unchanged(uint32_t generation_calls)
{
	zassert_str_equal(info().url, "https://a.example/a");
	zassert_equal(info().reason, POLL_OK);
	zassert_equal(flow.results, 0U);
	loop(1000U);
	zassert_equal(client.calls, generation_calls);
}

ZTEST(poll_thread, test_refused_connections)
{
	static struct connection c;
	uint32_t refused = 0U;

	flow.interval_ms = 3600000U;
	zassert_ok(set("https://a.example/a"));
	loop(3000U);
	flow.results = 0U;
	zassert_equal(set("http://a.example/a"), -CONNECTION_URL);
	expect_unchanged(1U);
	fill(&c, "https://b.example/a");
	c.token[0] = '\0';
	zassert_equal(poll_thread_set(&c), -CONNECTION_TOKEN_AGAIN);
	expect_unchanged(1U);
	fill(&c, "https://a.example/a");
	(void)strcpy(c.time_server, "a b");
	zassert_equal(poll_thread_set(&c), -CONNECTION_TIME);
	fill(&c, "https://a.example/a");
	(void)memcpy(c.cert, leaf, sizeof(leaf));
	c.cert_len = sizeof(leaf);
	zassert_equal(poll_thread_set(&c), -CONNECTION_CERT, "not an authority");
	zassert_true(is_zero(&c, sizeof(c)));
	expect_unchanged(1U);
	/* the mark of the store, at one of four places */
	for (uint32_t i = 0U; i < 4U; i++) {
		fill(&c, "https://a.example/a");
		(void)snprintf(c.token, sizeof(c.token), "%.*sLMN1", (int)i, "xxx");
		refused += (connection_check(&c) == 0) ? 0U : 100U;
		if (poll_thread_set(&c) == -CONNECTION_CERT_TEXT) {
			refused++;
		}
		zassert_ok(set("https://a.example/a"));
	}
	zassert_equal(refused, 1U, "%u", refused);
}

ZTEST(poll_thread, test_a_store_that_is_full)
{
	char url[] = "https://a.example/a";
	uint32_t saved = 0U;
	int rc = 0;

	flow.interval_ms = 0U;
	for (; (saved < 100U) && (rc == 0); saved++) {
		url[18] = (char)('a' + (saved % 26U));
		rc = set(url);
		loop(3000U);
	}
	zassert_equal(rc, -CONNECTION_FULL);
	zassert_true(saved > 8U, "%u", saved);
	url[18] = (char)('a' + ((saved - 2U) % 26U));
	zassert_str_equal(info().url, url, "the last one that was stored");
	flow.interval_ms = 30000U;
	loop(3000U);
	zassert_str_equal(client.url, url, "and it is still polled");
	flow.interval_ms = 0U;
	zassert_ok(poll_thread_remove(), "a wipe has a place");
	loop(3000U);
	zassert_equal(cfg_service_state(CFG_CONNECTION), CFG_WIPED);
	zassert_equal(set(url), -CONNECTION_WIPED);
	restart();
	zassert_str_equal(info().url, "");
	zassert_ok(set(url));
}

ZTEST(poll_thread, test_a_store_that_is_locked)
{
	zassert_equal(cfg_service_init(CFG_CONNECTION, NULL), -EIO);
	zassert_equal(set("https://a.example/a"), -CONNECTION_LOCKED);
	zassert_equal(poll_thread_remove(), -EROFS);
	zassert_str_equal(info().url, "");
	loop(1000U);
	zassert_equal(client.calls, 0U);
}

static void store(const uint8_t *data, size_t n)
{
	zassert_ok(cfg_service_set(CFG_CONNECTION, CFG_ID_CONNECTION, data, n));
	loop(3000U);
	zassert_equal(cfg_service_state(CFG_CONNECTION), CFG_SAVED);
}

ZTEST(poll_thread, test_the_start_with_a_stored_connection)
{
	static struct fake_flash copy;
	static struct connection c;
	static uint8_t data[CONNECTION_RECORD_MAX];
	size_t n;

	flow.interval_ms = 0U;
	zassert_ok(set("https://a.example/a"));
	loop(3000U);
	copy = flash; /* restart() wipes */
	flow.interval_ms = 30000U;
	client.place = 0U;
	for (int damage = 0; damage < 3; damage++) {
		k_tid_t poll = NULL;

		restart();
		k_thread_foreach(find_poll, &poll);
		k_thread_abort(poll);
		(void)memcpy(flash.mem, copy.mem, sizeof(flash.mem));
		fake_power_on(&flash);
		zassert_ok(cfg_service_init(CFG_CONNECTION, &flash.api));
		if (damage > 0) {
			fill(&c, "https://a.example/a");
			(void)memcpy(c.cert, leaf, sizeof(leaf)); /* not an authority */
			c.cert_len = sizeof(leaf);
			zassert_ok(connection_check(&c));
			n = connection_encode(&c, data, sizeof(data));
			data[0] += (damage == 1) ? 2U : 0U; /* a version that we do not know */
			store(data, n);
			fake_power_on(&flash);
			zassert_ok(cfg_service_init(CFG_CONNECTION, &flash.api));
		}
		client.calls = 0U;
		cert_thread[0] = '\0';
		poll_thread_start();
		loop(3000U);
		/* it needs more stack than the main thread has */
		zassert_true((damage == 1) || (strcmp(cert_thread, "poll") == 0), "%s",
			     cert_thread);
		zassert_equal(client.calls, (damage == 0) ? 1U : 0U);
		zassert_str_equal(info().url, (damage == 0) ? "https://a.example/a" : "");
		zassert_equal(info().token, damage == 0);
	}
	zassert_equal(client.place, NET_LIMIT_POLL);
	zassert_ok(set("https://a.example/a"), "a damaged one can be replaced");
}

/* TC-400: a restart keeps the permission, and another server ends it. */
ZTEST(poll_thread, test_old_encryption)
{
	static struct fake_flash copy;
	static struct connection c;
	k_tid_t poll = NULL;

	fill(&c, "https://a.example/a");
	c.old = true;
	zassert_ok(poll_thread_set(&c));
	zassert_false(poll_thread_old(), "the first save of a server");
	fill(&c, "https://a.example/a");
	c.old = true;
	zassert_ok(poll_thread_set(&c));
	zassert_true(poll_thread_old());
	zassert_true(info().old);
	loop(3000U);
	copy = flash; /* restart() wipes */
	restart();
	k_thread_foreach(find_poll, &poll);
	k_thread_abort(poll);
	(void)memcpy(flash.mem, copy.mem, sizeof(flash.mem));
	fake_power_on(&flash);
	zassert_ok(cfg_service_init(CFG_CONNECTION, &flash.api));
	poll_thread_start();
	loop(3000U);
	zassert_true(poll_thread_old());
	fill(&c, "https://b.example/a");
	c.old = true;
	zassert_ok(poll_thread_set(&c));
	zassert_false(poll_thread_old());
}

/* N14 */
/* Plan 40 section 4.3: no poll starts during an update; after it there is one at once. */
ZTEST(poll_thread, test_a_firmware_update)
{
	zassert_ok(set("https://a.example/a"));
	loop(1000U);
	zassert_equal(client.calls, 1U);
	updating = true;
	loop(200000U);
	zassert_equal(client.calls, 1U);
	updating = false;
	loop(1000U);
	zassert_equal(client.calls, 2U);
	zassert_equal(info().reason, POLL_OK);
	/* a poll that runs goes on */
	client.after_ms = 5000U;
	loop(30000U);
	zassert_equal(client.calls, 3U);
	updating = true;
	flow.results = 0U;
	loop(6000U);
	zassert_equal(flow.results, 1U);
	updating = false;
}

ZTEST(poll_thread, test_a_loss_of_the_network)
{
	uint32_t calls;

	zassert_ok(set("https://ci.example.com/job/a"));
	loop(1000U);
	zassert_equal(flow.results, 2U); /* "unknown" of the change, and the poll */
	/* the network goes before the login: no login, and the result does not count */
	client.before_ms = 500U;
	loop(29300U);
	zassert_equal(client.calls, 2U);
	poll_thread_online(false, 0U);
	loop(1000U);
	zassert_equal(client.logins, 1U);
	zassert_equal(info().reason, POLL_OK, "the last result stays");
	zassert_equal(flow.results, 2U);
	zassert_equal(flow.failures, 0U);
	loop(300000U);
	zassert_equal(client.calls, 2U);
	poll_thread_online(true, 0U);
	loop(1000U);
	zassert_equal(client.calls, 3U, "at once after the return");
	zassert_equal(flow.results, 3U);
	/* the network goes after the login, and is back before the answer */
	client.before_ms = 0U;
	client.after_ms = 1000U;
	loop(29300U);
	calls = client.calls;
	zassert_equal(calls, 4U);
	poll_thread_online(false, 0U);
	poll_thread_online(true, 0U);
	loop(1000U);
	zassert_equal(flow.results, 3U, "a result over the old network");
	/* online again without a loss changes nothing */
	loop(40000U);
	calls = flow.results;
	poll_thread_online(true, 0U);
	loop(100U);
	zassert_equal(flow.results, calls);
}

ZTEST(poll_thread, test_the_three_time_servers)
{
	static struct connection c;

	fill(&c, "https://ci.example.com/job/a");
	(void)poll_thread_set(&c);
	poll_thread_online(true, net_htonl(0x0A000109U));
	loop(1000U);
	zassert_str_equal(client.time_server, "time.example.com", "that of the user");
	fill(&c, "https://ci.example.com/job/a");
	c.time_server[0] = '\0';
	zassert_ok(poll_thread_set(&c));
	loop(11000U);
	zassert_str_equal(client.time_server, "10.0.1.9", "that of the network");
	zassert_str_equal(info().time_server, "", "the user sees that it is automatic");
	poll_thread_online(true, 0U);
	loop(31000U);
	zassert_str_equal(client.time_server, "pool.ntp.org");
	restart();
	loop(1000U);
	zassert_str_equal(info().time_server, "", "saved");
}

ZTEST_SUITE(poll_thread, NULL, first_start, before, NULL, NULL);
