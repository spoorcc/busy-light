/* SPDX-License-Identifier: Apache-2.0 */
/* See poll_clock.h. */
#include "poll_clock.h"

#include <zephyr/kernel.h>
#include <zephyr/net/sntp.h>
#include <zephyr/sys/clock.h>

#include "poll_lookup.h"

#define PORT_NTP 123U
#define QUESTIONS 3U
#define QUESTION_MS 2000
#define OLD_MS (24LL * 3600 * 1000)
#define GAP_MS (10LL * 60 * 1000)
#define YEARS_20_S (20LL * 365 * 24 * 3600)

BUILD_ASSERT(LUMNAL_BUILD_TIME > 1700000000, "the date of the build is not known");

static struct {
	bool set;	  /* the clock has a time */
	int64_t set_ms;	  /* uptime of the last good answer */
	int64_t asked_ms; /* uptime of the last question, when there was a time already */
	bool asked;
} state;

static bool must_ask(bool again, int64_t now)
{
	if (!state.set) {
		return true;
	}
	if (!again && ((now - state.set_ms) < OLD_MS)) {
		return false;
	}
	return !state.asked || ((now - state.asked_ms) >= GAP_MS);
}

/* One question on a new socket: a late or false answer to the last one does not arrive here. */
static bool ask(const struct net_sockaddr_in *to, uint32_t ms)
{
	struct sntp_ctx ctx;
	struct sntp_time t = {0};
	struct timespec now = {0};
	int rc;

	if (sntp_init(&ctx, (const struct net_sockaddr *)to, sizeof(*to)) != 0) {
		return false;
	}
	/* not sntp_simple_addr: a server that sends false answers without end holds it for ever */
	rc = sntp_query(&ctx, ms, &t);
	sntp_close(&ctx);
	if ((rc != 0) || (t.seconds < (uint64_t)LUMNAL_BUILD_TIME) ||
	    (t.seconds > ((uint64_t)LUMNAL_BUILD_TIME + (uint64_t)YEARS_20_S))) {
		return false;
	}
	now.tv_sec = (time_t)t.seconds;
	return sys_clock_settime(SYS_CLOCK_REALTIME, &now) == 0;
}

static bool ask_server(const char *server, int64_t end)
{
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port = 0U;
	struct net_sockaddr_in to;

	if ((flow_host_normalise(server, PORT_NTP, host, sizeof(host), &port) != 0) ||
	    (poll_lookup(host, port, &poll_self, &to) != POLL_OK)) {
		return false;
	}
	for (uint32_t i = 0U; i < QUESTIONS; i++) {
		int64_t left = end - k_uptime_get();

		if (left <= 0) {
			return false;
		}
		if (ask(&to, (uint32_t)MIN(left, QUESTION_MS))) {
			return true;
		}
	}
	return false;
}

void poll_clock_forget(void)
{
	state.set = false;
	state.asked = false;
}

int poll_clock_ready(const char *server, bool again, uint32_t limit_ms)
{
	int64_t now = k_uptime_get();

	if (must_ask(again, now)) {
		state.asked = state.set;
		state.asked_ms = now;
		if (ask_server(server, now + (int64_t)limit_ms)) {
			state.set = true;
			state.set_ms = k_uptime_get();
		}
	}
	return state.set ? 0 : -(int)POLL_TIME;
}
