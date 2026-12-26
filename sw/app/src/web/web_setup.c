/* SPDX-License-Identifier: Apache-2.0 */
/* See web_setup.h. */
#include "web_setup.h"

#include <errno.h>
#include <string.h>

#include <mbedtls/platform_util.h>
#include <zephyr/kernel.h>

#include "web_answer.h"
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

BUILD_ASSERT(CONFIG_LUMNAL_PUSH_REQUEST_MS >= 2000, "the form makes a slow hash");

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

static int give_state(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		      struct http_answer *to)
{
	const struct identity_public *id = identity_get();
	char print[WEB_FINGERPRINT_TEXT];
	char address[16];
	struct text_out t = web_answer_begin();
	struct wifi_info info;

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	wifi_thread_info(&info);
	web_answer_address(info.address, address);
	web_answer_fingerprint(print);
	text_put(&t, "{\"state\":");
	text_json(&t, state_name(info.state));
	web_answer_member(&t, "reason", web_answer_reason(info.reason));
	web_answer_member(&t, "ssid", text_is_utf8(info.ssid) ? info.ssid : "");
	web_answer_member(&t, "address", address);
	web_answer_member(&t, "host", info.host);
	web_answer_member(&t, "name", id->ssid);
	web_answer_member(&t, "fingerprint", print);
	text_put(&t, "}");
	return web_answer_give(&t, to, 200);
}

/* ---- the form ---- */

static int join(const struct wifi_login *login, const char *web, struct http_answer *to)
{
	const char *wrong = web_answer_check_network(login);
	int rc;

	if (wrong != NULL) {
		return web_answer_wrong(to, wrong);
	}
	if (!web_password_ok(web)) {
		return web_answer_wrong(to, "web");
	}
	rc = wifi_thread_setup(login, web);
	if (rc == 0) {
		return web_answer_done(to, 202);
	}
	return web_answer_done(to, (rc == -EBUSY) ? 409 : 503);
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
	code = (wrong != NULL) ? web_answer_wrong(to, wrong) : join(&login, web, to);
	mbedtls_platform_zeroize(&login, sizeof(login));
	mbedtls_platform_zeroize(web, sizeof(web));
	return code;
}

static void finish(void) { (void)wifi_thread_setup_done(); }

static int take_done(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		     struct http_answer *to)
{
	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(body);
	struct wifi_info info;
	int code;

	ARG_UNUSED(len);
	wifi_thread_info(&info);
	if (info.state != W_DONE) {
		return web_answer_done(to, 409);
	}
	code = web_answer_done(to, 200);
	to->keep = false;
	to->then = finish; /* it stops this network: the phone must get the answer before */
	return code;
}

/* ---- the page and the ways to it ---- */

static int give_page(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		     struct http_answer *to)
{
	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	return web_answer_page(&web_page_setup, to);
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
	ARG_UNUSED(user);
	if (h->way != HTTP_WAY_POST) {
		to->lines = "Allow: POST\r\n";
		return 405;
	}
	if ((strcmp(h->host, HOST) != 0) || (strcmp(h->origin, ORIGIN) != 0)) {
		return 403;
	}
	if (!web_answer_is_json(h)) {
		return 415;
	}
	return 0;
}

static int to_page(void *user, const struct http_head *h, struct http_answer *to)
{
	ARG_UNUSED(user);
	ARG_UNUSED(h);
	to->lines = "Location: " ORIGIN "/\r\n" WEB_ANSWER_COMMON;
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
	    {"/api/v1/networks", HTTP_WAY_GET, {check_get, web_answer_networks, 0U, NULL}},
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
