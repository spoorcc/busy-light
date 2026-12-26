/* SPDX-License-Identifier: Apache-2.0 */
/* See sim_wifi.h. */
#include "sim_wifi.h"

#include <errno.h>
#include <stdio.h>
#include <string.h>

#include <zephyr/data/json.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/util.h>

static K_MUTEX_DEFINE(lock);

/* The markup must stay text on every page (SW-034). No name needs an escape in JSON. */
static struct sim_wifi_net all[SIM_WIFI_NETS] = {
    {{SIM_WIFI_HOME, -48, WS_PERSONAL}, SIM_WIFI_PASSWORD, SIM_WIFI_OK},
    {{"<b>Cafe</b>", -61, WS_OPEN}, "", SIM_WIFI_OK},
    {{"Upstairs", -72, WS_PERSONAL}, "another horse", SIM_WIFI_OK},
    {{"Office", -80, WS_UNSUPPORTED}, "", SIM_WIFI_OK},
};
static const char *const modes[SIM_WIFI_MODES] = {
    [SIM_WIFI_OK] = "ok",
    [SIM_WIFI_REFUSES] = "refuses",
    [SIM_WIFI_NO_ADDRESS] = "no_address",
    [SIM_WIFI_GONE] = "gone",
};

struct request {
	const char *net;
	const char *mode;
};
static const struct json_obj_descr request_descr[] = {
    JSON_OBJ_DESCR_PRIM(struct request, net, JSON_TOK_STRING),
    JSON_OBJ_DESCR_PRIM(struct request, mode, JSON_TOK_STRING),
};

bool sim_wifi_get(size_t index, struct sim_wifi_net *to)
{
	if (index >= SIM_WIFI_NETS) {
		return false;
	}
	(void)k_mutex_lock(&lock, K_FOREVER);
	*to = all[index];
	(void)k_mutex_unlock(&lock);
	return true;
}

bool sim_wifi_find(const char *ssid, struct sim_wifi_net *to)
{
	for (size_t i = 0U; sim_wifi_get(i, to); i++) {
		if (strcmp(to->net.ssid, ssid) == 0) {
			return true;
		}
	}
	return false;
}

enum wifi_event sim_wifi_join(const struct wifi_login *login)
{
	struct sim_wifi_net there;

	if (!sim_wifi_find(login->ssid, &there) || (there.mode == SIM_WIFI_GONE)) {
		return WE_NOT_FOUND;
	}
	if ((there.mode == SIM_WIFI_REFUSES) || (there.net.security != login->security) ||
	    (strcmp(there.password, login->password) != 0)) {
		return WE_REFUSED;
	}
	return WE_JOINED;
}

static int set_mode(const char *ssid, enum sim_wifi_mode mode)
{
	for (size_t i = 0U; i < SIM_WIFI_NETS; i++) {
		if (strcmp(all[i].net.ssid, ssid) == 0) {
			(void)k_mutex_lock(&lock, K_FOREVER);
			all[i].mode = mode;
			(void)k_mutex_unlock(&lock);
			return 0;
		}
	}
	return -EINVAL;
}

int sim_wifi_post(char *json, size_t len)
{
	struct request req = {0};

	if (json_obj_parse(json, len, request_descr, ARRAY_SIZE(request_descr), &req) !=
	    (int64_t)BIT_MASK(ARRAY_SIZE(request_descr))) {
		return -EINVAL;
	}
	for (size_t i = 0U; i < ARRAY_SIZE(modes); i++) {
		if (strcmp(modes[i], req.mode) == 0) {
			return set_mode(req.net, (enum sim_wifi_mode)i);
		}
	}
	return -EINVAL;
}

static const char *const states[] = {
    [W_IDLE] = "idle",	   [W_SETUP] = "setup",
    [W_TRY] = "try",	   [W_SAVE] = "save",
    [W_DONE] = "done",	   [W_JOIN] = "join",
    [W_ONLINE] = "online", [W_LOST] = "lost",
    [W_CHANGE] = "change", [W_CHANGE_SAVE] = "change_save",
};
static const char *const reasons[] = {
    [WR_NONE] = "none",		  [WR_REFUSED] = "refused",
    [WR_NOT_FOUND] = "not_found", [WR_NO_ADDRESS] = "no_address",
    [WR_TIMEOUT] = "timeout",	  [WR_NOT_SAVED] = "not_saved",
};

int sim_wifi_json(char *buf, size_t len, const struct wifi_info *info)
{
	struct sim_wifi_net there;
	size_t used;

	used = (size_t)snprintf(buf, len,
				"{\"state\":\"%s\",\"reason\":\"%s\",\"ssid\":\"%s\",\"nets\":[",
				states[info->state], reasons[info->reason], info->ssid);
	for (size_t i = 0U; (used < len) && sim_wifi_get(i, &there); i++) {
		used +=
		    (size_t)snprintf(&buf[used], len - used, "%s{\"ssid\":\"%s\",\"mode\":\"%s\"}",
				     (i == 0U) ? "" : ",", there.net.ssid, modes[there.mode]);
	}
	if (used < len) {
		used += (size_t)snprintf(&buf[used], len - used, "]}");
	}
	return (used < len) ? (int)used : -ENOMEM;
}
