/* SPDX-License-Identifier: Apache-2.0 */
/* See web_setup.h. */
#include "web_setup.h"

#include <errno.h>
#include <string.h>

#include <mbedtls/platform_util.h>
#include <zephyr/kernel.h>
#include <zephyr/net/net_ip.h>
#include <zephyr/net/socket.h>

#include "net/identity.h"
#include "net/text_out.h"
#include "web_hash.h"
#include "web_json.h"
#include "web_page.h"
#include "wifi/wifi_thread.h"

#if CONFIG_LUMNAL_SETUP_PORT == 80
#define HOST CONFIG_LUMNAL_SETUP_ADDRESS
#else
#define HOST CONFIG_LUMNAL_SETUP_ADDRESS ":" STRINGIFY(CONFIG_LUMNAL_SETUP_PORT)
#endif
#define ORIGIN "http://" HOST
#define COMMON "X-Content-Type-Options: nosniff\r\nCache-Control: no-store\r\n"
#define JSON_TYPE "application/json"
#define ANSWER_MAX 2048U
#define NET_ROOM 48U /* the end of the list, and the last member */

BUILD_ASSERT(CONFIG_LUMNAL_PUSH_REQUEST_MS >= 2000, "the form makes a slow hash");

static char answer[ANSWER_MAX];

/* ---- answers ---- */

static int give_json(const struct text_out *t, struct http_answer *to, int code)
{
	if (!text_fits(t)) {
		return 500;
	}
	*to = (struct http_answer){.lines = COMMON,
				   .type = JSON_TYPE,
				   .body = (const uint8_t *)t->to,
				   .len = t->len,
				   .keep = true};
	return code;
}

static struct text_out begin(void)
{
	return (struct text_out){.to = answer, .cap = sizeof(answer), .len = 0U};
}

static int give_done(struct http_answer *to, int code)
{
	struct text_out t = begin();

	text_put(&t, "{}");
	return give_json(&t, to, code);
}

static int give_wrong(struct http_answer *to, const char *field)
{
	struct text_out t = begin();

	text_put(&t, "{\"error\":");
	text_json(&t, field);
	text_put(&t, "}");
	return give_json(&t, to, 400);
}

static void member(struct text_out *t, const char *name, const char *value)
{
	text_put(t, ",\"");
	text_put(t, name);
	text_put(t, "\":");
	text_json(t, value);
}

/* ---- the state ---- */

static const char *state_name(enum wifi_state state)
{
	switch (state) {
	case W_SETUP:
		return "setup";
	case W_TRY:
	case W_SAVE:
		return "joining";
	default: /* W_DONE; after it the setup network stops */
		return "done";
	}
}

static const char *reason_name(enum wifi_reason reason)
{
	static const char *const names[] = {[WR_NONE] = "",
					    [WR_REFUSED] = "refused",
					    [WR_NOT_FOUND] = "not_found",
					    [WR_NO_ADDRESS] = "no_address",
					    [WR_TIMEOUT] = "timeout",
					    [WR_NOT_SAVED] = "not_saved"};

	return names[reason];
}

/* As a browser shows it: AB:CD:... */
static void fingerprint(struct text_out *t, const uint8_t hash[IDENTITY_HASH_LEN])
{
	static const char hex[] = "0123456789ABCDEF";
	char text[(IDENTITY_HASH_LEN * 3U)];

	for (size_t i = 0U; i < IDENTITY_HASH_LEN; i++) {
		text[i * 3U] = hex[hash[i] >> 4U];
		text[(i * 3U) + 1U] = hex[hash[i] & 15U];
		text[(i * 3U) + 2U] = ':';
	}
	text[sizeof(text) - 1U] = '\0';
	member(t, "fingerprint", text);
}

static int give_state(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		      struct http_answer *to)
{
	const struct identity_public *id = identity_get();
	char address[NET_IPV4_ADDR_LEN] = "";
	struct text_out t = begin();
	struct wifi_info info;

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	wifi_thread_info(&info);
	if (info.address != 0U) {
		(void)zsock_inet_ntop(NET_AF_INET, &info.address, address, sizeof(address));
	}
	text_put(&t, "{\"state\":");
	text_json(&t, state_name(info.state));
	member(&t, "reason", reason_name(info.reason));
	member(&t, "ssid", text_is_utf8(info.ssid) ? info.ssid : "");
	member(&t, "address", address);
	member(&t, "host", info.host);
	member(&t, "name", id->ssid);
	fingerprint(&t, id->cert_hash);
	text_put(&t, "}");
	return give_json(&t, to, 200);
}

/* ---- the networks ---- */

static const char *security_name(uint8_t security)
{
	return (security == (uint8_t)WS_OPEN)	    ? "open"
	       : (security == (uint8_t)WS_PERSONAL) ? "personal"
						    : "unsupported";
}

/* The strongest come first, so the weakest go when the list is too long. A name that is no UTF-8
 * does not fit in a page. */
static int give_networks(void *user, const struct http_head *h, const uint8_t *body, size_t len,
			 struct http_answer *to)
{
	static struct wifi_net nets[WIFI_NETS_MAX];
	struct text_out t = begin();
	struct wifi_info info;
	const char *between = "";
	size_t n;

	ARG_UNUSED(user);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	if (strcmp(h->query, "again=1") == 0) {
		(void)wifi_thread_scan(); /* -EBUSY: one runs */
	}
	n = wifi_thread_nets(nets, ARRAY_SIZE(nets));
	wifi_thread_info(&info);
	text_put(&t, info.scanning ? "{\"scanning\":true,\"networks\":["
				   : "{\"scanning\":false,\"networks\":[");
	for (size_t i = 0U; i < n; i++) {
		size_t good = t.len;

		if (!text_is_utf8(nets[i].ssid)) {
			continue;
		}
		text_put(&t, between);
		text_put(&t, "{\"ssid\":");
		text_json(&t, nets[i].ssid);
		text_put(&t, ",\"rssi\":-");
		text_number(&t, (uint32_t)MAX(0, -(int)nets[i].rssi));
		member(&t, "security", security_name(nets[i].security));
		text_put(&t, "}");
		if ((t.len + NET_ROOM) >= t.cap) {
			t.len = good;
			t.to[good] = '\0';
			break;
		}
		between = ",";
	}
	text_put(&t, "]}");
	return give_json(&t, to, 200);
}

/* ---- the form ---- */

static int join(const struct wifi_login *login, const char *web, struct http_answer *to)
{
	static const char *const fields[] = {
	    [WF_SSID] = "ssid", [WF_PASSWORD] = "password", [WF_SECURITY] = "open"};
	enum wifi_form wrong = wifi_record_check(login);
	int rc;

	if (wrong != WF_GOOD) {
		return give_wrong(to, fields[wrong]);
	}
	if (!web_password_ok(web)) {
		return give_wrong(to, "web");
	}
	rc = wifi_thread_setup(login, web);
	if (rc == 0) {
		return give_done(to, 202);
	}
	return give_done(to, (rc == -EBUSY) ? 409 : 503);
}

static int take_form(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		     struct http_answer *to)
{
	static struct wifi_login login;
	static char web[WEB_PASSWORD_BYTES_MAX + 1U];
	bool open = false;
	const struct web_field fields[] = {
	    {.name = "ssid", .text = login.ssid, .cap = sizeof(login.ssid)},
	    {.name = "password", .text = login.password, .cap = sizeof(login.password)},
	    {.name = "open", .flag = &open},
	    {.name = "web", .text = web, .cap = sizeof(web)}};
	uint32_t given;
	const char *wrong;
	int code;

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	wrong = web_json_read(body, len, fields, ARRAY_SIZE(fields), &given);
	login.security = (uint8_t)(open ? WS_OPEN : WS_PERSONAL);
	code = (wrong != NULL) ? give_wrong(to, wrong) : join(&login, web, to);
	mbedtls_platform_zeroize(&login, sizeof(login));
	mbedtls_platform_zeroize(web, sizeof(web));
	return code;
}

static int take_done(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		     struct http_answer *to)
{
	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	return give_done(to, (wifi_thread_setup_done() == 0) ? 200 : 409);
}

/* ---- the page and the ways to it ---- */

static int give_page(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		     struct http_answer *to)
{
	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	*to = (struct http_answer){.lines = web_page_setup.lines,
				   .type = "text/html; charset=utf-8",
				   .body = web_page_setup.data,
				   .len = web_page_setup.len,
				   .keep = true};
	return 200;
}

static int check_get(void *user, const struct http_head *h, struct http_answer *to)
{
	ARG_UNUSED(user);
	if (h->way != HTTP_WAY_GET) {
		to->lines = "Allow: GET\r\n";
		return 405;
	}
	return 0;
}

/* A page of another site can send a request to the device, but not with our Origin (SYS-039). */
static int check_post(void *user, const struct http_head *h, struct http_answer *to)
{
	const size_t type_len = strlen(JSON_TYPE);

	ARG_UNUSED(user);
	if (h->way != HTTP_WAY_POST) {
		to->lines = "Allow: POST\r\n";
		return 405;
	}
	if ((strcmp(h->host, HOST) != 0) || (strcmp(h->origin, ORIGIN) != 0)) {
		return 403;
	}
	if ((strncmp(h->type, JSON_TYPE, type_len) != 0) ||
	    ((h->type[type_len] != '\0') && (h->type[type_len] != ';'))) {
		return 415;
	}
	return 0;
}

static int to_page(void *user, const struct http_head *h, struct http_answer *to)
{
	ARG_UNUSED(user);
	ARG_UNUSED(h);
	to->lines = "Location: " ORIGIN "/\r\n" COMMON;
	return 302;
}

const struct http_handler *web_setup_route(const struct http_head *h)
{
	static const struct http_handler elsewhere = {to_page, NULL, 0U, NULL};
	static const struct {
		const char *path;
		enum http_way way;
		struct http_handler handler;
	} all[] = {
	    {"/", HTTP_WAY_GET, {check_get, give_page, 0U, NULL}},
	    {"/api/v1/networks", HTTP_WAY_GET, {check_get, give_networks, 0U, NULL}},
	    {"/api/v1/setup", HTTP_WAY_GET, {check_get, give_state, 0U, NULL}},
	    {"/api/v1/setup", HTTP_WAY_POST, {check_post, take_form, WEB_SETUP_BODY_MAX, NULL}},
	    {"/api/v1/setup/done", HTTP_WAY_POST, {check_post, take_done, 16U, NULL}}};
	const struct http_handler *other_way = NULL;

	if ((h->way == HTTP_WAY_GET) && (strcmp(h->host, HOST) != 0)) {
		return &elsewhere;
	}
	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		if (strcmp(h->path, all[i].path) == 0) {
			if (h->way == all[i].way) {
				return &all[i].handler;
			}
			other_way = &all[i].handler;
		}
	}
	if (other_way != NULL) {
		return other_way; /* 405 */
	}
	return (h->way == HTTP_WAY_GET) ? &elsewhere : NULL;
}
