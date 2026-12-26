/* SPDX-License-Identifier: Apache-2.0 */
/* TC-037 (SYS-037, SYS-012; plan 39 section 6.2): the networks of the simulated radio. */
#include <errno.h>
#include <string.h>

#include <zephyr/ztest.h>

#include "sim/sim_wifi.h"

static int post(const char *text)
{
	char json[128];

	(void)strcpy(json, text);
	return sim_wifi_post(json, strlen(json));
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	zassert_ok(post("{\"net\":\"Home\",\"mode\":\"ok\"}"));
}

ZTEST(sim_wifi, test_join)
{
	struct wifi_login l = {SIM_WIFI_HOME, SIM_WIFI_PASSWORD, WS_PERSONAL};

	zassert_equal(sim_wifi_join(&l), WE_JOINED);
	l.password[0] = 'x';
	zassert_equal(sim_wifi_join(&l), WE_REFUSED);
	l.password[0] = SIM_WIFI_PASSWORD[0];
	l.security = WS_OPEN;
	zassert_equal(sim_wifi_join(&l), WE_REFUSED);
	l.security = WS_PERSONAL;
	zassert_ok(post("{\"net\":\"Home\",\"mode\":\"no_address\"}"));
	zassert_equal(sim_wifi_join(&l), WE_JOINED);
	zassert_ok(post("{\"net\":\"Home\",\"mode\":\"refuses\"}"));
	zassert_equal(sim_wifi_join(&l), WE_REFUSED);
	zassert_ok(post("{\"net\":\"Home\",\"mode\":\"gone\"}"));
	zassert_equal(sim_wifi_join(&l), WE_NOT_FOUND);
	(void)strcpy(l.ssid, "nobody");
	zassert_equal(sim_wifi_join(&l), WE_NOT_FOUND);
}

ZTEST(sim_wifi, test_wrong_requests)
{
	static const char *const bad[] = {
	    "",
	    "{}",
	    "{\"net\":\"Home\"}",
	    "{\"net\":\"Home\",\"mode\":\"off\"}",
	    "{\"net\":\"nobody\",\"mode\":\"ok\"}",
	    "{\"net\":\"Home\",\"mode\":1}",
	};
	struct sim_wifi_net there;

	for (size_t i = 0U; i < ARRAY_SIZE(bad); i++) {
		zassert_equal(post(bad[i]), -EINVAL, "%s", bad[i]);
	}
	zassert_true(sim_wifi_find(SIM_WIFI_HOME, &there));
	zassert_equal(there.mode, SIM_WIFI_OK);
	zassert_false(sim_wifi_get(SIM_WIFI_NETS, &there));
}

ZTEST(sim_wifi, test_the_answer)
{
	static const char want[] =
	    "{\"state\":\"lost\",\"reason\":\"timeout\",\"ssid\":\"Home\",\"nets\":["
	    "{\"ssid\":\"Home\",\"mode\":\"gone\"},{\"ssid\":\"<b>Cafe</b>\",\"mode\":\"ok\"},"
	    "{\"ssid\":\"Upstairs\",\"mode\":\"ok\"},{\"ssid\":\"Office\",\"mode\":\"ok\"}]}";
	struct wifi_info info = {.state = W_LOST, .reason = WR_TIMEOUT, .ssid = "Home"};
	char json[SIM_WIFI_JSON_MAX];

	zassert_ok(post("{\"net\":\"Home\",\"mode\":\"gone\"}"));
	zassert_equal(sim_wifi_json(json, sizeof(json), &info), (int)strlen(want));
	zassert_str_equal(json, want);
	for (size_t n = 1U; n < sizeof(want); n++) {
		zassert_equal(sim_wifi_json(json, n, &info), -ENOMEM, "%zu", n);
	}
	/* the longest: all names of states and reasons have a place */
	for (int s = W_IDLE; s <= W_CHANGE_SAVE; s++) {
		for (int r = WR_NONE; r <= WR_NOT_SAVED; r++) {
			info.state = (enum wifi_state)s;
			info.reason = (enum wifi_reason)r;
			(void)memset(info.ssid, 'x', WIFI_SSID_MAX);
			zassert_true(sim_wifi_json(json, sizeof(json), &info) > 0);
			zassert_is_null(strstr(json, "null"));
		}
	}
}

ZTEST_SUITE(sim_wifi, NULL, NULL, before, NULL, NULL);
