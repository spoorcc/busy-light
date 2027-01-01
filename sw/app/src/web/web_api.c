/* SPDX-License-Identifier: Apache-2.0 */
/* See web_api.h. */
#include "web_api.h"

#include <errno.h>
#include <stdlib.h>
#include <string.h>

#include <mbedtls/platform_util.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "cfg/cfg_service.h"
#include "event_log.h"
#include "flow/flow_presets.h"
#include "flow_thread.h"
#include "jenkins_api.h"
#include "net/push_http.h"
#include "poll/poll_thread.h"
#include "restart_hw.h"
#include "update/update_job.h"
#include "update_api.h"
#include "web_answer.h"
#include "web_json.h"
#include "web_login.h"
#include "web_page.h"

LOG_MODULE_REGISTER(web, LOG_LEVEL_INF);

#define PATH "/api/v1/"
#define ORIGIN "https://"
#define SMALL_BODY 512U
#define NAME_MAX_LEN 32U
#define COOKIE_LINE "; Path=/; Secure; HttpOnly; SameSite=Strict\r\n"
#define LINES_MAX 448U

BUILD_ASSERT(CONFIG_LUMNAL_PUSH_REQUEST_MS >= 2000, "a new password makes two slow hashes");

/* The records that the login of now has. */
struct records {
	bool ok;
	uint8_t password[WEB_HASH_RECORD];
	uint8_t key[WEB_MARK_KEY];
};
static struct records used;
static struct web_login login;
static struct web_session *session; /* of the request that runs */
static struct wifi_login next_net;  /* from the answer to its use */
static char lines[LINES_MAX];
static char typed[WEB_PASSWORD_BYTES_MAX + 1U]; /* the password in the request that runs */

/* ---- the login ---- */

/*
 * The settings have the password and the key of the marks; the setup and a reset change them also.
 * When they differ from those in use, all sessions, marks and counts end.
 */
static void follow_settings(void)
{
	struct records r = {0};
	struct web_password password;

#if defined(CONFIG_LUMNAL_UPDATE)
	web_login_on_end(update_job_session_gone); /* SW-039 */
#endif

	r.ok = (cfg_service_get(CFG_SETTINGS, CFG_ID_WEB_PASSWORD, r.password,
				sizeof(r.password)) == (int)sizeof(r.password)) &&
	       (web_hash_decode(r.password, sizeof(r.password), &password) == 0) &&
	       (cfg_service_get(CFG_SETTINGS, CFG_ID_MARK_KEY, r.key, sizeof(r.key)) ==
		(int)sizeof(r.key));
	if ((r.ok != used.ok) || (memcmp(r.password, used.password, sizeof(r.password)) != 0) ||
	    (memcmp(r.key, used.key, sizeof(r.key)) != 0)) {
		web_login_init(&login, r.ok ? &password : NULL, r.key);
		used = r;
	}
	mbedtls_platform_zeroize(&r, sizeof(r));
	mbedtls_platform_zeroize(&password, sizeof(password));
}

/* 429, 401 or 503, with the time to the next try. */
static int give_no_login(enum login_result r, uint32_t wait_s, struct http_answer *to)
{
	struct text_out t = {.to = lines, .cap = sizeof(lines)};

	if (r == LOGIN_FAULT) {
		return 503;
	}
	if (r == LOGIN_WRONG) {
		event_log_add(EV_LOGIN_WRONG);
		if (wait_s > 0U) {
			event_log_add(EV_LOGIN_WAIT);
		}
	}
	text_put(&t, WEB_ANSWER_COMMON);
	if (wait_s > 0U) {
		text_put(&t, "Retry-After: ");
		text_number(&t, wait_s);
		text_put(&t, "\r\n");
	}
	to->lines = lines;
	to->keep = true;
	return (r == LOGIN_WAIT) ? 429 : 401;
}

static int take_login(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		      struct http_answer *to)
{
	const struct web_field fields[] = {
	    {.name = "password", .text = typed, .cap = sizeof(typed)}};
	const struct web_try try = {typed, h->cookie, k_uptime_get()};
	struct text_out t = {.to = lines, .cap = sizeof(lines)};
	struct web_cookies cookies;
	enum login_result r = LOGIN_WRONG;
	uint32_t wait_s = 0U;
	uint32_t given;
	int code;

	ARG_UNUSED(user);
	if (web_json_read(body, len, fields, ARRAY_SIZE(fields), &given) != NULL) {
		code = web_answer_wrong(to, "password");
	} else {
		r = web_login_try(&login, &try, &cookies, &wait_s);
		code = (r == LOGIN_OK) ? web_answer_done(to, 200) : give_no_login(r, wait_s, to);
	}
	if (r == LOGIN_OK) {
		event_log_add(EV_LOGIN);
		text_put(&t, WEB_ANSWER_COMMON "Set-Cookie: __Host-s=");
		text_put(&t, cookies.session);
		text_put(&t, COOKIE_LINE "Set-Cookie: __Host-m=");
		text_put(&t, cookies.mark);
		text_put(&t, "; Max-Age=34560000" COOKIE_LINE); /* 400 days */
		to->lines = lines;
	}
	mbedtls_platform_zeroize(typed, sizeof(typed));
	return code;
}

static int take_logout(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		       struct http_answer *to)
{
	int code = web_answer_done(to, 200);

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	web_login_end(session);
	to->lines = WEB_ANSWER_COMMON "Set-Cookie: __Host-s=; Max-Age=0" COOKIE_LINE;
	return code;
}

/* ---- the state ---- */

static void put_events(struct text_out *t)
{
	struct event events[EVENT_LOG_MAX];
	size_t n = event_log_read(events, ARRAY_SIZE(events));

	text_put(t, ",\"now\":");
	text_number(t, (uint32_t)(k_uptime_get() / MSEC_PER_SEC));
	text_put(t, ",\"events\":[");
	for (size_t i = 0U; i < n; i++) {
		text_put(t, (i == 0U) ? "[" : ",[");
		text_number(t, events[i].at_s);
		text_put(t, ",");
		text_number(t, events[i].kind);
		text_put(t, ",");
		text_number(t, events[i].count);
		text_put(t, "]");
	}
	text_put(t, "]");
}

static void put_flows(struct text_out *t)
{
	web_answer_member(t, "flow", flow_thread_preset());
	text_put(t, ",\"flows\":[");
	for (size_t i = 0U; i < flow_presets_count; i++) {
		text_put(t, (i == 0U) ? "" : ",");
		text_json(t, flow_presets[i].name);
	}
	text_put(t, "]");
}

/* The last message of a server; null: none since the start. */
static void put_push(struct text_out *t)
{
	const struct push_last *last = push_http_last();

	if (!last->any) {
		text_put(t, ",\"push\":null");
		return;
	}
	text_put(t, ",\"push\":{\"age_s\":");
	text_number(t, (k_uptime_get_32() - last->at_ms) / MSEC_PER_SEC);
	if (last->event.kind == PUSH_STATE) {
		web_answer_member(t, "state", last->event.state);
	} else {
		text_put(t, (last->event.level < 0) ? ",\"level\":-" : ",\"level\":");
		text_number(t, (uint32_t)abs(last->event.level));
	}
	text_put(t, "}");
}

static void put_network(struct text_out *t)
{
	char print[WEB_FINGERPRINT_TEXT];
	char address[16];
	struct wifi_info info;

	wifi_thread_info(&info);
	web_answer_address(info.address, address);
	web_answer_fingerprint(print);
	web_answer_member(t, "ssid", text_is_utf8(info.ssid) ? info.ssid : "");
	web_answer_member(t, "address", address);
	web_answer_member(t, "host", info.host);
	web_answer_member(t, "reason", web_answer_reason(info.reason));
	web_answer_member(t, "fingerprint", print);
	web_answer_member(t, "pin", identity_get()->pin);
}

static void put_name(struct text_out *t)
{
	char name[NAME_MAX_LEN + 1U] = {0};

	if (cfg_service_get(CFG_SETTINGS, CFG_ID_DEVICE_NAME, name, NAME_MAX_LEN) <= 0) {
		(void)strcpy(name, identity_get()->ssid);
	}
	web_answer_member(t, "name", name);
}

static int give_state(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		      struct http_answer *to)
{
	static struct poll_info poll;
	struct text_out t = web_answer_begin();
	char csrf[WEB_ID_TEXT];

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	web_login_csrf(session, csrf);
	text_put(&t, "{\"csrf\":");
	text_json(&t, csrf);
	put_name(&t);
	web_answer_member(&t, "store", jenkins_api_store(cfg_service_state(CFG_SETTINGS)));
	text_put(&t, flow_thread_light_on() ? ",\"on\":true,\"max\":" : ",\"on\":false,\"max\":");
	text_number(&t, flow_thread_max_percent());
	put_flows(&t);
	put_push(&t);
	put_network(&t);
	put_events(&t);
	text_put(&t, ",\"jenkins\":");
	poll_thread_info(&poll);
	jenkins_api_info(&t, &poll, cfg_service_state(CFG_CONNECTION));
	text_put(&t, "}");
	return web_answer_give(&t, to, 200);
}

/* ---- the changes ---- */

static int give_saved(struct http_answer *to, int rc, const char *field)
{
	if (rc == 0) {
		return web_answer_done(to, 200);
	}
	return (rc == -EINVAL) ? web_answer_wrong(to, field) : web_answer_done(to, 503);
}

/* The one text that the body has. */
static bool read_name(const uint8_t *body, size_t len, char to[NAME_MAX_LEN + 1U])
{
	const struct web_field fields[] = {{.name = "name", .text = to, .cap = NAME_MAX_LEN + 1U}};
	uint32_t given;

	return (web_json_read(body, len, fields, ARRAY_SIZE(fields), &given) == NULL) &&
	       (to[0] != '\0');
}

/* The light off or on is not stored; the brightness is (SYS-015). */
static int take_light(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		      struct http_answer *to)
{
	bool on = flow_thread_light_on();
	uint32_t max = flow_thread_max_percent();
	const struct web_field fields[] = {{.name = "on", .flag = &on, .optional = true},
					   {.name = "max", .number = &max, .optional = true}};
	uint32_t given;
	const char *wrong = web_json_read(body, len, fields, ARRAY_SIZE(fields), &given);
	uint8_t stored = (uint8_t)max;
	int rc = 0;

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	if ((wrong == NULL) && ((max < FLOW_MAX_PERCENT_LEAST) || (max > 100U))) {
		wrong = "max";
	}
	if (wrong != NULL) {
		return web_answer_wrong(to, wrong);
	}
	if ((given & BIT(1)) != 0U) {
		rc = cfg_service_set(CFG_SETTINGS, CFG_ID_MAX_BRIGHTNESS, &stored, sizeof(stored));
	}
	if (rc == 0) {
		flow_thread_max(stored);
		flow_thread_light(on);
	}
	return give_saved(to, rc, "max");
}

static int take_flow(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		     struct http_answer *to)
{
	char name[NAME_MAX_LEN + 1U];
	size_t i = 0U;
	int rc;

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	if (!read_name(body, len, name)) {
		return web_answer_wrong(to, "name");
	}
	while ((i < flow_presets_count) && (strcmp(flow_presets[i].name, name) != 0)) {
		i++;
	}
	if (i == flow_presets_count) {
		return web_answer_wrong(to, "name");
	}
	rc = cfg_service_set(CFG_SETTINGS, CFG_ID_FLOW, name, strlen(name));
	if (rc == 0) {
		(void)flow_thread_select(name);
	}
	return give_saved(to, rc, "name");
}

/* Only characters that need no escape in any text of the device. */
static int take_device(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		       struct http_answer *to)
{
	static const char good[] =
	    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 _.-";
	char name[NAME_MAX_LEN + 1U];

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	if (!read_name(body, len, name) || (strspn(name, good) != strlen(name))) {
		return web_answer_wrong(to, "name");
	}
	return give_saved(to, cfg_service_set(CFG_SETTINGS, CFG_ID_DEVICE_NAME, name, strlen(name)),
			  "name");
}

/* The only answer that ever has the token (SYS-012 shows no stored secret). */
static int take_token(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		      struct http_answer *to)
{
	struct text_out t;
	int rc = identity_new_token();

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	if (rc != 0) {
		return web_answer_done(to, 503);
	}
	push_http_token(identity_get()->token);
	event_log_add(EV_TOKEN);
	t = web_answer_begin();
	text_put(&t, "{\"token\":");
	text_json(&t, identity_get()->token);
	text_put(&t, "}");
	return web_answer_give(&t, to, 200);
}

static int give_jenkins_error(struct http_answer *to, int rc)
{
	const char *name = jenkins_api_error(rc);
	int code = web_answer_wrong(to, name);

	/* the store cannot take it before the next start */
	return ((rc == -CONNECTION_FULL) || (rc == -CONNECTION_WIPED) ||
		(rc == -CONNECTION_LOCKED) || (rc == -EROFS))
		   ? 503
		   : code;
}

static void note_jenkins(bool old_before)
{
	bool old_now = poll_thread_old();

	event_log_add(EV_JENKINS);
	if (old_now != old_before) {
		event_log_add(old_now ? EV_OLD_ON : EV_OLD_OFF);
	}
}

static int take_jenkins(void *user, const struct http_head *h, const uint8_t *body, size_t len,
			struct http_answer *to)
{
	static struct connection c;
	bool old = poll_thread_old();
	int rc = jenkins_api_parse(body, len, &c);

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	rc = (rc == 0) ? poll_thread_set(&c) : rc;
	mbedtls_platform_zeroize(&c, sizeof(c));
	if (rc != 0) {
		return give_jenkins_error(to, rc);
	}
	note_jenkins(old);
	return web_answer_done(to, 200);
}

static int take_jenkins_remove(void *user, const struct http_head *h, const uint8_t *body,
			       size_t len, struct http_answer *to)
{
	bool old = poll_thread_old();
	int rc = poll_thread_remove();

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	if (rc != 0) {
		return give_jenkins_error(to, rc);
	}
	note_jenkins(old);
	return web_answer_done(to, 200);
}

/* The password again, for a change that needs it. 0, or the code of the refusal. */
static int typed_again(const char *field, struct http_answer *to)
{
	const struct web_try try = {typed, "", k_uptime_get()};
	uint32_t wait_s;
	enum login_result r = web_login_again(&login, session, &try, &wait_s);
	int code = (r == LOGIN_OK) ? 0 : give_no_login(r, wait_s, to);

	/* 401 would end the session of the page, but it is still good */
	return (code == 401) ? web_answer_wrong(to, field) : code;
}

/* The next request finds the new records, and all sessions end (follow_settings). */
static int store_password(const char *password, struct http_answer *to)
{
	struct records r;
	struct web_password hash;
	const struct cfg_change changes[] = {{CFG_ID_WEB_PASSWORD, r.password, sizeof(r.password)},
					     {CFG_ID_MARK_KEY, r.key, sizeof(r.key)}};
	int rc = web_hash_make(password, &hash);

	rc = (rc == 0) ? web_hash_random(r.key, sizeof(r.key)) : rc;
	if (rc == 0) {
		web_hash_encode(&hash, r.password);
		rc = cfg_service_set_all(CFG_SETTINGS, changes, ARRAY_SIZE(changes));
	}
	if (rc == 0) {
		event_log_add(EV_PASSWORD);
	}
	mbedtls_platform_zeroize(&r, sizeof(r));
	mbedtls_platform_zeroize(&hash, sizeof(hash));
	return web_answer_done(to, (rc == 0) ? 200 : 503);
}

static int take_password(void *user, const struct http_head *h, const uint8_t *body, size_t len,
			 struct http_answer *to)
{
	static char new[WEB_PASSWORD_BYTES_MAX + 1U];
	const struct web_field fields[] = {{.name = "old", .text = typed, .cap = sizeof(typed)},
					   {.name = "new", .text = new, .cap = sizeof(new)}};
	uint32_t given;
	const char *wrong = web_json_read(body, len, fields, ARRAY_SIZE(fields), &given);
	int code;

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	if (wrong != NULL) {
		code = web_answer_wrong(to, wrong);
	} else if (!web_password_ok(new)) {
		code = web_answer_wrong(to, "new");
	} else {
		code = typed_again("old", to);
		code = (code == 0) ? store_password(new, to) : code;
	}
	mbedtls_platform_zeroize(typed, sizeof(typed));
	mbedtls_platform_zeroize(new, sizeof(new));
	return code;
}

/* The answer is sent. The next start does the reset (plan 39 section 4.7). */
static void begin_reset(void)
{
	LOG_WRN("factory reset by the web interface");
	restart_hw_set_reset(RESET_FACTORY);
	restart_hw_now();
}

static int take_reset(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		      struct http_answer *to)
{
	const struct web_field fields[] = {
	    {.name = "password", .text = typed, .cap = sizeof(typed)}};
	uint32_t given;
	int code;

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	if (update_job_busy()) {
		return web_answer_done(to, 409); /* SW-042: no way back in the middle of a reset */
	}
	if (web_json_read(body, len, fields, ARRAY_SIZE(fields), &given) != NULL) {
		code = web_answer_wrong(to, "password");
	} else {
		code = typed_again("password", to);
	}
	if (code == 0) {
		code = web_answer_done(to, 202);
		to->keep = false;
		to->then = begin_reset;
	}
	mbedtls_platform_zeroize(typed, sizeof(typed));
	return code;
}

/* ---- a firmware update (SYS-029; plan 40 section 4.3) ---- */

#if defined(CONFIG_LUMNAL_UPDATE)

/* update_job works between two connections, so an answer that waits for it ends the connection. */
static int give_update(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		       struct http_answer *to)
{
	struct text_out t = web_answer_begin();
	struct update_info info;
	int code;

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	update_api_info(&t);
	code = web_answer_give(&t, to, 200);
	update_job_info(&info);
	to->keep = (info.state != UPDATE_WAIT_LIGHT) && (info.state != UPDATE_CHECK);
	return code;
}

/* SW-039: only a person who knows the password begins an update. */
static int take_update(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		       struct http_answer *to)
{
	uint32_t size;
	const struct web_field fields[] = {
	    {.name = "password", .text = typed, .cap = sizeof(typed)},
	    {.name = "size", .number = &size}};
	uint32_t given;
	const char *wrong;
	int code;

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	if (update_job_busy()) {
		return web_answer_done(to, 409);
	}
	wrong = web_json_read(body, len, fields, ARRAY_SIZE(fields), &given);
	code = (wrong != NULL) ? web_answer_wrong(to, wrong) : typed_again("password", to);
	if (code == 0) {
		code = update_api_answer(to, update_job_begin(session->id, size), 202);
		to->keep = false;
	}
	mbedtls_platform_zeroize(typed, sizeof(typed));
	return code;
}

static int take_update_data(void *user, const struct http_head *h, const uint8_t *body, size_t len,
			    struct http_answer *to)
{
	uint32_t at;

	ARG_UNUSED(user);
	if (!update_api_at(h->query, &at)) {
		return web_answer_wrong(to, "at");
	}
	return update_api_answer(to, update_job_piece(session->id, at, body, len), 200);
}

static int take_update_end(void *user, const struct http_head *h, const uint8_t *body, size_t len,
			   struct http_answer *to)
{
	int code = update_api_answer(to, update_job_end(session->id), 202);

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	to->keep = false;
	return code;
}

static int take_update_cancel(void *user, const struct http_head *h, const uint8_t *body,
			      size_t len, struct http_answer *to)
{
	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	return update_api_answer(to, update_job_cancel(session->id), 200);
}

#endif

/* The answer is sent: now the device can leave the network. */
static void change_network(void)
{
	int rc = wifi_thread_change(&next_net);

	mbedtls_platform_zeroize(&next_net, sizeof(next_net));
	if (rc != 0) {
		LOG_ERR("no change of the network: %d", rc);
		return;
	}
	event_log_add(EV_NETWORK);
}

static int take_wifi(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		     struct http_answer *to)
{
	bool open = false;
	const struct web_field fields[] = {
	    {.name = "ssid", .text = next_net.ssid, .cap = sizeof(next_net.ssid)},
	    {.name = "password", .text = next_net.password, .cap = sizeof(next_net.password)},
	    {.name = "open", .flag = &open}};
	struct wifi_info info;
	const char *wrong;
	uint32_t given;
	int code;

	ARG_UNUSED(user);
	ARG_UNUSED(h);
	mbedtls_platform_zeroize(&next_net, sizeof(next_net));
	wrong = web_json_read(body, len, fields, ARRAY_SIZE(fields), &given);
	next_net.security = (uint8_t)(open ? WS_OPEN : WS_PERSONAL);
	wrong = (wrong == NULL) ? web_answer_check_network(&next_net) : wrong;
	wifi_thread_info(&info);
	if ((wrong == NULL) && (info.state == W_ONLINE)) {
		code = web_answer_done(to, 202);
		to->keep = false;
		to->then = change_network;
		return code;
	}
	mbedtls_platform_zeroize(&next_net, sizeof(next_net));
	return (wrong != NULL) ? web_answer_wrong(to, wrong) : web_answer_done(to, 409);
}

/* The page has no value of the device, so it needs no login. */
static int give_page(void *user, const struct http_head *h, const uint8_t *body, size_t len,
		     struct http_answer *to)
{
	ARG_UNUSED(user);
	ARG_UNUSED(h);
	ARG_UNUSED(body);
	ARG_UNUSED(len);
	return web_answer_page(&web_page_web, to);
}

/* ---- the rights ---- */

static int check_page(void *user, const struct http_head *h, struct http_answer *to)
{
	ARG_UNUSED(user);
	if (h->way != HTTP_WAY_GET) {
		to->lines = "Allow: GET\r\n";
		return 405;
	}
	return 0;
}

/* 0, or the code of the refusal. */
static int need_session(const struct http_head *h)
{
	session = web_login_find(&login, h->cookie, h->automatic[0] == '1', k_uptime_get());
	return (session != NULL) ? 0 : 401;
}

/* A page of another site can send a request, but not with this origin (SW-031). */
static int need_origin(const struct http_head *h)
{
	const size_t scheme = strlen(ORIGIN);

	return ((h->host[0] != '\0') && (strncmp(h->origin, ORIGIN, scheme) == 0) &&
		(strcmp(&h->origin[scheme], h->host) == 0))
		   ? 0
		   : 403;
}

static int check_get(void *user, const struct http_head *h, struct http_answer *to)
{
	int code = need_session(h);

	ARG_UNUSED(user);
	to->lines = WEB_ANSWER_COMMON;
	if ((code == 0) && (h->way != HTTP_WAY_GET)) {
		to->lines = "Allow: GET\r\n";
		code = 405;
	}
	return code;
}

/* A POST from our page, before its type. */
static int check_way(const struct http_head *h, struct http_answer *to)
{
	if (h->way != HTTP_WAY_POST) {
		to->lines = "Allow: POST\r\n";
		return 405;
	}
	return need_origin(h);
}

static int check_login(void *user, const struct http_head *h, struct http_answer *to)
{
	int code = check_way(h, to);

	ARG_UNUSED(user);
	return ((code == 0) && !web_answer_is_json(h)) ? 415 : code;
}

/* A change: the session, the origin and the token of the session, and then the type. */
static int check_change(const struct http_head *h, struct http_answer *to, bool good_type)
{
	int code = need_session(h);

	if (code != 0) {
		to->lines = WEB_ANSWER_COMMON;
		return code;
	}
	code = check_way(h, to);
	if ((code == 0) && !web_login_csrf_ok(session, h->csrf)) {
		code = 403;
	}
	return ((code == 0) && !good_type) ? 415 : code;
}

static int check_post(void *user, const struct http_head *h, struct http_answer *to)
{
	ARG_UNUSED(user);
	return check_change(h, to, web_answer_is_json(h));
}

#if defined(CONFIG_LUMNAL_UPDATE)
static int check_piece(void *user, const struct http_head *h, struct http_answer *to)
{
	ARG_UNUSED(user);
	return check_change(h, to, strcmp(h->type, "application/octet-stream") == 0);
}
#endif

const struct http_handler *web_api_route(const struct http_head *h)
{
	static const struct {
		const char *path;
		struct http_handler handler;
	} all[] = {{"/", {check_page, give_page, 0U, NULL}},
		   {PATH "state", {check_get, give_state, 0U, NULL}},
		   {PATH "networks", {check_get, web_answer_networks, 0U, NULL}},
		   {PATH "login", {check_login, take_login, SMALL_BODY, NULL}},
		   {PATH "logout", {check_post, take_logout, SMALL_BODY, NULL}},
		   {PATH "flow", {check_post, take_flow, SMALL_BODY, NULL}},
		   {PATH "light", {check_post, take_light, SMALL_BODY, NULL}},
		   {PATH "reset", {check_post, take_reset, SMALL_BODY, NULL}},
		   {PATH "device", {check_post, take_device, SMALL_BODY, NULL}},
		   {PATH "token", {check_post, take_token, SMALL_BODY, NULL}},
		   {PATH "jenkins", {check_post, take_jenkins, WEB_API_BODY_MAX, NULL}},
		   {PATH "jenkins/remove", {check_post, take_jenkins_remove, SMALL_BODY, NULL}},
		   {PATH "password", {check_post, take_password, SMALL_BODY, NULL}},
#if defined(CONFIG_LUMNAL_UPDATE)
		   {PATH "update", {check_get, give_update, 0U, NULL}},
		   {PATH "update/begin", {check_post, take_update, SMALL_BODY, NULL}},
		   {PATH "update/data", {check_piece, take_update_data, UPDATE_PIECE_MAX, NULL}},
		   {PATH "update/end", {check_post, take_update_end, SMALL_BODY, NULL}},
		   {PATH "update/cancel", {check_post, take_update_cancel, SMALL_BODY, NULL}},
#endif
		   {PATH "wifi", {check_post, take_wifi, SMALL_BODY, NULL}}};

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		if (strcmp(h->path, all[i].path) == 0) {
			follow_settings();
			return &all[i].handler;
		}
	}
	return push_http_route(h);
}
