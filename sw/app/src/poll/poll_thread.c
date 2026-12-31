/* SPDX-License-Identifier: Apache-2.0 */
/* See poll_thread.h. Order of locks: this one, then that of the settings or of the flow. */
#include "poll_thread.h"

#include <errno.h>
#include <string.h>

#include <mbedtls/platform_util.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/net/socket.h>

#include "cfg/cfg_service.h"
#include "flow_thread.h"
#include "net/net_limit.h"
#include "poll_client.h"
#include "poll_clock.h"
#include "poll_plan.h"
#include "update/update_job.h"

LOG_MODULE_REGISTER(poll, LOG_LEVEL_INF);

#define LOOK_MS 200U		   /* the thread looks for another flow this often */
#define POST_TRY_MS 20		   /* a load of a flow runs: try again */
#define POST_LIMIT_MS 1000	   /* and stop then */
#define TIME_SERVER "pool.ntp.org" /* when neither the user nor the network gives one */

BUILD_ASSERT((4U + CONNECTION_RECORD_MAX) <= CFG_PAYLOAD_MAX,
	     "the largest connection fits in the store");
BUILD_ASSERT(CONFIG_LUMNAL_POLL_PRIORITY > CONFIG_LUMNAL_PUSH_PRIORITY,
	     "SW-028: a poll does not hold a message of the push receiver");

static K_MUTEX_DEFINE(lock);
static K_SEM_DEFINE(changed, 0, 1);
static K_SEM_DEFINE(loaded, 0, 1);
static K_THREAD_STACK_DEFINE(stack, CONFIG_LUMNAL_POLL_STACK);
static struct k_thread thread;

/* Under the lock. */
static struct {
	struct connection c; /* an empty url: there is none */
	struct poll_cert_info cert;
	uint32_t generation; /* goes up at each change */
	enum poll_reason reason;
	uint16_t http;
	const char *state;
	int64_t done_ms; /* the end of the last poll */
	uint8_t refused;
	bool online;
	uint32_t losses;      /* goes up when the network goes */
	uint32_t time_server; /* from DHCP; 0: none */
} now = {.online = !IS_ENABLED(CONFIG_LUMNAL_WIFI)};
static uint8_t record[CONNECTION_RECORD_MAX];

/* Only the poll thread. */
static struct connection used;	    /* a copy for one poll; zero between two polls */
static uint32_t used_generation;    /* the one of the running poll */
static uint32_t used_losses;	    /* the same */
static uint32_t planned_generation; /* the last one that the plan knows */
static uint32_t planned_load;
static struct poll_plan plan;
static bool date_refused;
static bool error_due; /* the polls are stopped, and the flow does not show it yet */

static void take(void) { (void)k_mutex_lock(&lock, K_FOREVER); }
static void give(void) { (void)k_mutex_unlock(&lock); }

/* ---- any thread ---- */

/* Under the lock: c is the connection from now on. The caller erases its copy. */
static void replace(const struct connection *c, const struct poll_cert_info *cert)
{
	mbedtls_platform_zeroize(&now.c, sizeof(now.c));
	now.c = *c;
	now.cert = *cert;
	now.generation++;
	now.reason = POLL_NEVER;
	now.http = 0U;
	now.state = NULL;
	now.refused = 0U;
	/* No error matters: a load of a flow starts with "unknown" too. */
	(void)flow_thread_poll_result("unknown", k_uptime_get_32());
	k_sem_give(&changed);
}

static int store_error(int rc)
{
	switch (rc) {
	case 0:
		return 0;
	case -EINVAL:
		return -CONNECTION_CERT_TEXT;
	case -ESHUTDOWN:
		return -CONNECTION_WIPED;
	case -EROFS:
		return -CONNECTION_LOCKED;
	default: /* -EAGAIN; -ENOSPC cannot happen (BUILD_ASSERT) */
		return -CONNECTION_FULL;
	}
}

static int set_locked(struct connection *c)
{
	struct poll_cert_info cert;
	size_t len;
	int rc = connection_keep(c, &now.c);

	rc = (rc == 0) ? connection_check(c) : rc;
	if (rc != 0) {
		return rc;
	}
	if (poll_cert_check(c->cert, c->cert_len, &cert) != 0) {
		return -CONNECTION_CERT;
	}
	len = connection_encode(c, record, sizeof(record));
	rc = store_error(cfg_service_set(CFG_CONNECTION, CFG_ID_CONNECTION, record, len));
	mbedtls_platform_zeroize(record, sizeof(record));
	if (rc == 0) {
		replace(c, &cert);
		LOG_INF("a new connection to %s", c->host);
	}
	return rc;
}

int poll_thread_set(struct connection *c)
{
	int rc;

	take();
	rc = set_locked(c);
	give();
	mbedtls_platform_zeroize(c, sizeof(*c));
	return rc;
}

int poll_thread_remove(void)
{
	static const struct connection none;
	static const struct poll_cert_info no_cert;
	int rc;

	take();
	rc = cfg_service_wipe(CFG_CONNECTION);
	if (rc == 0) {
		replace(&none, &no_cert);
		LOG_INF("the connection is removed");
	}
	give();
	return rc;
}

void poll_thread_online(bool online, uint32_t dhcp_time_server)
{
	take();
	now.losses += (now.online && !online) ? 1U : 0U;
	now.online = online;
	now.time_server = dhcp_time_server;
	give();
	k_sem_give(&changed);
}

bool poll_thread_old(void)
{
	bool old;

	take();
	old = now.c.old;
	give();
	return old;
}

void poll_thread_info(struct poll_info *to)
{
	(void)memset(to, 0, sizeof(*to));
	take();
	(void)memcpy(to->url, now.c.url, sizeof(to->url));
	(void)memcpy(to->user, now.c.user, sizeof(to->user));
	(void)memcpy(to->time_server, now.c.time_server, sizeof(to->time_server));
	to->token = now.c.token[0] != '\0';
	to->old = now.c.old;
	to->cert = now.cert;
	to->reason = now.reason;
	to->http = now.http;
	if (now.state != NULL) {
		(void)strncpy(to->state, now.state, FLOW_TEXT_MAX);
	}
	if (now.reason != POLL_NEVER) {
		to->age_ms = (uint32_t)MIN(k_uptime_get() - now.done_ms, (int64_t)UINT32_MAX);
	}
	to->tries_left = (uint8_t)(POLL_LOGINS_MAX - now.refused);
	give();
}

/* ---- the poll thread ---- */

/* Under the lock: the connection and the network are those of the running poll. */
static bool still(void)
{
	return (now.generation == used_generation) && (now.losses == used_losses);
}

/* Asked just before the login goes out. */
static bool same(void)
{
	bool is;

	take();
	is = still();
	give();
	return is;
}

/* Gives the result to the flow and to the page. false: the connection or the network changed, so
 * the result does not count. One section of the lock for the check and the post. */
static bool give_result(uint32_t start_ms, enum poll_reason reason,
			const struct poll_answer *answer)
{
	int64_t end = k_uptime_get() + POST_LIMIT_MS;
	bool valid;
	int rc;

	for (;;) {
		take();
		valid = (reason != POLL_ABANDONED) && still();
		rc = valid ? flow_thread_poll_result(answer->state, start_ms) : 0;
		if ((rc != -EAGAIN) || (k_uptime_get() >= end)) {
			break; /* with the lock */
		}
		give();
		k_msleep(POST_TRY_MS);
	}
	if (valid) {
		if (now.reason != reason) {
			LOG_INF("poll of %s: reason %d, code %u", now.c.host, (int)reason,
				(unsigned int)answer->http);
		}
		now.reason = reason;
		now.http = answer->http;
		now.state = answer->state;
		now.done_ms = k_uptime_get();
	}
	give();
	return valid;
}

/* The one of the user, else the one of the network, else a public one (plan 39 section 4.10). Under
 * the lock. */
static void choose_time_server(void)
{
	const struct net_in_addr dhcp = {.s_addr = now.time_server};

	if (used.time_server[0] != '\0') {
		return;
	}
	if (now.time_server != 0U) {
		(void)zsock_inet_ntop(NET_AF_INET, &dhcp, used.time_server,
				      sizeof(used.time_server));
	} else {
		(void)strcpy(used.time_server, TIME_SERVER);
	}
}

static void poll_once(uint32_t interval_ms)
{
	uint32_t start_ms = k_uptime_get_32();
	struct poll_answer answer = {0};
	enum poll_reason reason = poll_client_run(&used, date_refused, same, &answer);

	if (!give_result(start_ms, reason, &answer)) {
		reason = POLL_ABANDONED;
	}
	mbedtls_platform_zeroize(&used, sizeof(used));
	date_refused = reason == POLL_CERT_DATE;
	poll_plan_done(&plan, start_ms, interval_ms, reason, answer.login);
	take();
	if (now.generation == used_generation) {
		now.refused = plan.refused;
	}
	give();
	error_due = plan.refused >= POLL_LOGINS_MAX;
}

/* Looks for another connection and another flow, and polls when it is time. The time to wait for
 * the next call. */
static uint32_t step(void)
{
	uint32_t load = 0U;
	uint32_t interval_ms = flow_thread_poll(&load);
	uint32_t wait_ms;
	bool there;

	take();
	used_generation = now.generation;
	there = (now.c.url[0] != '\0') && now.online && !update_job_busy();
	give();
	if (planned_generation != used_generation) {
		planned_generation = used_generation;
		poll_plan_connection(&plan);
		date_refused = false;
		error_due = false;
		poll_clock_forget(); /* the time server can be another one */
	}
	if (planned_load != load) {
		planned_load = load;
		poll_plan_flow(&plan);
		error_due = plan.refused >= POLL_LOGINS_MAX;
	}
	if (error_due) {
		take(); /* one section for the check and the post */
		error_due =
		    (now.generation == used_generation) && (flow_thread_poll_failed() == -EAGAIN);
		give();
	}
	wait_ms = poll_plan_wait(&plan, k_uptime_get_32());
	if (!there || (interval_ms == 0U) || (wait_ms > 0U)) {
		return (there && (interval_ms > 0U)) ? MIN(wait_ms, LOOK_MS) : LOOK_MS;
	}
	take();
	there = (now.generation == used_generation) && now.online;
	if (there) {
		used = now.c;
		used_losses = now.losses;
		choose_time_server();
	}
	give();
	if (there) { /* else the plan must know the change first */
		poll_once(interval_ms);
	}
	return 0U;
}

/* The stored connection. A damaged one is as none (plan 38 section 4.7). */
static void load_stored(void)
{
	int len;

	take();
	len = cfg_service_get(CFG_CONNECTION, CFG_ID_CONNECTION, record, sizeof(record));
	if (len > 0) {
		if ((connection_decode(&now.c, record, (size_t)len) != 0) ||
		    (poll_cert_check(now.c.cert, now.c.cert_len, &now.cert) != 0)) {
			mbedtls_platform_zeroize(&now.c, sizeof(now.c));
			LOG_WRN("the stored connection is damaged");
		} else {
			LOG_INF("connection to %s", now.c.host);
		}
	}
	mbedtls_platform_zeroize(record, sizeof(record));
	give();
}

static void run(void *a, void *b, void *c)
{
	ARG_UNUSED(a);
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	load_stored(); /* a certificate needs more stack than the main thread has */
	k_sem_give(&loaded);
	net_limit_join(NET_LIMIT_POLL);
	for (;;) {
		uint32_t wait_ms = step(); /* K_MSEC can use its argument more than once */

		(void)k_sem_take(&changed, K_MSEC(wait_ms));
	}
}

void poll_thread_start(void)
{
	(void)k_thread_create(&thread, stack, K_THREAD_STACK_SIZEOF(stack), run, NULL, NULL, NULL,
			      CONFIG_LUMNAL_POLL_PRIORITY, 0U, K_NO_WAIT);
	(void)k_thread_name_set(&thread, "poll");
	(void)k_sem_take(&loaded, K_FOREVER); /* nobody can change the connection before */
}
