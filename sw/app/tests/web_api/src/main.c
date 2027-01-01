/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-016, TC-039, TC-390, TC-396 (SYS-004, SYS-015, SYS-016, SW-018, SW-031, SW-036; ADR-0048; plan
 * 39 N7): each request of the web interface, as a complete request through http_request. The login,
 * the hash and the JSON are real; the settings, the network, the poll and the flows are those of
 * the test.
 */
#include <errno.h>
#include <stdio.h>
#include <string.h>

#include <psa/crypto.h>
#include <zephyr/kernel.h>
#include <zephyr/net/net_ip.h>
#include <zephyr/sys/util.h>
#include <zephyr/ztest.h>

#include "cfg/cfg_service.h"
#include "event_log.h"
#include "fake_restart.h"
#include "flow/flow_presets.h"
#include "flow_thread.h"
#include "net/identity.h"
#include "net/push_http.h"
#include "poll/poll_thread.h"
#include "update/update_job.h"
#include "web/web_api.h"
#include "web/web_login.h"
#include "web/web_page.h"
#include "wifi/wifi_thread.h"

#define HOST "Host: lumnal-514d01.local\r\n"
#define ORIGIN "Origin: https://lumnal-514d01.local\r\n"
#define JSON "Content-Type: application/json\r\n"
#define API "/api/v1/"
#define GOOD "correct horse"
#define TOKEN "00112233445566778899aabbccddeeff"
#define NEW_TOKEN "ffeeddccbbaa99887766554433221100"

const struct flow_preset flow_presets[] = {{"default-status", "", 0U}, {"level-gauge", "", 0U}};
const size_t flow_presets_count = ARRAY_SIZE(flow_presets);

const struct web_page web_page_web = {"X-Page: web\r\n", (const uint8_t *)"html", 4U};

/* ---- the settings ---- */

#define RECORDS 10U
static struct {
	uint8_t data[RECORDS][64];
	size_t len[RECORDS];
	int rc; /* of the next changes */
	enum cfg_service_state state;
	uint32_t sets;
} cfg;

int cfg_service_get(enum cfg_area area, uint16_t id, void *to, size_t cap)
{
	zassert_equal(area, CFG_SETTINGS);
	if (cfg.len[id] == 0U) {
		return -ENOENT;
	}
	zassert_true(cfg.len[id] <= cap);
	(void)memcpy(to, cfg.data[id], cfg.len[id]);
	return (int)cfg.len[id];
}
int cfg_service_set(enum cfg_area area, uint16_t id, const void *from, size_t n)
{
	zassert_equal(area, CFG_SETTINGS);
	if (cfg.rc != 0) {
		return cfg.rc;
	}
	(void)memcpy(cfg.data[id], from, n);
	cfg.len[id] = n;
	cfg.sets++;
	return 0;
}
int cfg_service_set_all(enum cfg_area area, const struct cfg_change *c, size_t count)
{
	int rc = 0;

	for (size_t i = 0U; (rc == 0) && (i < count); i++) {
		rc = cfg_service_set(area, c[i].id, c[i].from, c[i].n);
	}
	return rc;
}
enum cfg_service_state cfg_service_state(enum cfg_area area)
{
	return (area == CFG_SETTINGS) ? cfg.state : CFG_LOCKED;
}

/* ---- the other parts ---- */

static struct {
	struct wifi_info info;
	struct wifi_login login;
	uint32_t changes;
	int change_rc;
	struct poll_info poll;
	struct connection connection;
	int poll_rc;
	uint32_t removed;
	const char *flow;
	struct identity_public id;
	int token_rc;
	uint32_t pushes;
	bool light;
	uint8_t max;
} part;
static bool no_random;

void wifi_thread_info(struct wifi_info *to) { *to = part.info; }
size_t wifi_thread_nets(struct wifi_net *to, size_t cap)
{
	ARG_UNUSED(cap);
	to[0] = (struct wifi_net){"Home", -40, WS_PERSONAL};
	return 1U;
}
int wifi_thread_scan(void) { return 0; }
int wifi_thread_change(const struct wifi_login *l)
{
	part.login = *l;
	part.changes++;
	return part.change_rc;
}
void poll_thread_info(struct poll_info *to) { *to = part.poll; }
bool poll_thread_old(void) { return part.poll.old; }
int poll_thread_set(struct connection *c)
{
	part.connection = *c;
	part.poll.old = (part.poll_rc == 0) ? c->old : part.poll.old;
	return part.poll_rc;
}
int poll_thread_remove(void)
{
	part.removed++;
	part.poll.old = (part.poll_rc == 0) ? false : part.poll.old;
	return part.poll_rc;
}
void flow_thread_light(bool on) { part.light = on; }
bool flow_thread_light_on(void) { return part.light; }
void flow_thread_max(uint8_t percent) { part.max = percent; }
uint8_t flow_thread_max_percent(void) { return part.max; }
static bool updating;
static struct {
	struct update_info info;
	struct update_record last;
	bool trial;
	int rc; /* of the next request */
	uint8_t session[UPDATE_SESSION_LEN];
	char call; /* the last one */
	uint32_t number;
	size_t len;
	uint8_t first; /* byte of the piece */
	uint32_t gone;
} up;
bool update_job_busy(void) { return updating; }
bool update_job_on_trial(void) { return up.trial; }
void update_job_info(struct update_info *to) { *to = up.info; }
void update_job_last(struct update_record *to) { *to = up.last; }
void update_job_hash(uint8_t to[UPDATE_HASH_PART])
{
	(void)memcpy(to, "\x1a\x2b\x3c\x4d\x5e\x6f\x70\x81", UPDATE_HASH_PART);
}
static int called(char call, const uint8_t *session, uint32_t number)
{
	(void)memcpy(up.session, session, sizeof(up.session));
	up.call = call;
	up.number = number;
	return up.rc;
}
int update_job_begin(const uint8_t session[UPDATE_SESSION_LEN], uint32_t size)
{
	return called('b', session, size);
}
int update_job_piece(const uint8_t session[UPDATE_SESSION_LEN], uint32_t at, const uint8_t *data,
		     size_t len)
{
	up.len = len;
	up.first = data[0];
	return called('p', session, at);
}
int update_job_end(const uint8_t session[UPDATE_SESSION_LEN]) { return called('e', session, 0U); }
int update_job_cancel(const uint8_t session[UPDATE_SESSION_LEN])
{
	return called('c', session, 0U);
}
void update_job_session_gone(const uint8_t session[UPDATE_SESSION_LEN])
{
	(void)memcpy(up.session, session, sizeof(up.session));
	up.gone++;
}
const char *flow_thread_preset(void) { return part.flow; }
int flow_thread_select(const char *preset)
{
	for (size_t i = 0U; i < flow_presets_count; i++) {
		if (strcmp(flow_presets[i].name, preset) == 0) {
			part.flow = flow_presets[i].name;
		}
	}
	return 0;
}
const struct identity_public *identity_get(void) { return &part.id; }
int identity_new_token(void)
{
	if (part.token_rc == 0) {
		(void)strcpy(part.id.token, NEW_TOKEN);
	}
	return part.token_rc;
}
static uint32_t port_now(void *user)
{
	ARG_UNUSED(user);
	return k_uptime_get_32();
}
static int port_push(void *user, const struct push_event *event)
{
	ARG_UNUSED(user);
	ARG_UNUSED(event);
	part.pushes++;
	return 0;
}

psa_status_t __real_mbedtls_psa_external_get_random(void *context, uint8_t *p, size_t len,
						    size_t *got);
psa_status_t __wrap_mbedtls_psa_external_get_random(void *context, uint8_t *p, size_t len,
						    size_t *got)
{
	return no_random ? PSA_ERROR_HARDWARE_FAILURE
			 : __real_mbedtls_psa_external_get_random(context, p, len, got);
}

/* ---- requests ---- */

static struct http_request request;
static uint8_t body_room[WEB_API_BODY_MAX];
static char head[768];
static char answer[4096];
static char session_id[WEB_ID_TEXT];
static char mark[WEB_MARK_TEXT];
static char csrf[WEB_ID_TEXT];

static int send_text(const char *text)
{
	size_t used;

	http_request_begin(&request, web_api_route, body_room, sizeof(body_room));
	(void)http_request_feed(&request, (const uint8_t *)text, strlen(text), &used);
	zassert_not_equal(request.code, 0U, "not complete: %s", text);
	zassert_true(http_answer_head(&request, head, sizeof(head)) > 0U);
	answer[0] = '\0';
	if (request.answer.type != NULL) {
		zassert_true(request.answer.len < sizeof(answer));
		(void)memcpy(answer, request.answer.body, request.answer.len);
		answer[request.answer.len] = '\0';
	}
	return request.code;
}

static int send_with(const char *way, const char *path, const char *headers, const char *body)
{
	static char text[6000];

	(void)snprintf(text, sizeof(text), "%s %s HTTP/1.1\r\n%sContent-Length: %zu\r\n\r\n%s", way,
		       path, headers, strlen(body), body);
	return send_text(text);
}

/* As the page does it. */
static const char *headers(void)
{
	static char text[400];

	(void)snprintf(text, sizeof(text),
		       HOST ORIGIN JSON "Cookie: __Host-s=%s; __Host-m=%s\r\nX-Lumnal-Csrf: %s\r\n",
		       session_id, mark, csrf);
	return text;
}
static int get(const char *path) { return send_with("GET", path, headers(), ""); }
static int post(const char *path, const char *body)
{
	return send_with("POST", path, headers(), body);
}

static void take_after(const char *text, const char *key, char *to, size_t len)
{
	const char *at = strstr(text, key);

	zassert_not_null(at, "%s in %s", key, text);
	(void)memcpy(to, at + strlen(key), len);
	to[len] = '\0';
}

static int log_in(const char *password)
{
	char body[120];
	int code;

	(void)snprintf(body, sizeof(body), "{\"password\":\"%s\"}", password);
	code = send_with("POST", API "login", HOST ORIGIN JSON, body);
	if (code == 200) {
		take_after(head, "__Host-s=", session_id, 32U);
		take_after(head, "__Host-m=", mark, 48U);
		zassert_equal(get(API "state"), 200);
		take_after(answer, "\"csrf\":\"", csrf, 32U);
	}
	return code;
}

static uint8_t newest(void)
{
	struct event e = {0};

	zassert_equal(event_log_read(&e, 1U), 1U);
	return e.kind;
}

static void store_password(const char *password)
{
	struct web_password p;

	zassert_ok(web_hash_make(password, &p));
	web_hash_encode(&p, cfg.data[CFG_ID_WEB_PASSWORD]);
	cfg.len[CFG_ID_WEB_PASSWORD] = WEB_HASH_RECORD;
	cfg.data[CFG_ID_MARK_KEY][0]++;
	cfg.len[CFG_ID_MARK_KEY] = WEB_MARK_KEY;
}

static void before(void *unused)
{
	static const struct push_http_port port = {port_now, port_push, NULL};

	ARG_UNUSED(unused);
	zassert_equal(psa_crypto_init(), PSA_SUCCESS);
	no_random = false;
	(void)memset(&cfg, 0, sizeof(cfg));
	(void)memset(&part, 0, sizeof(part));
	updating = false;
	store_password(GOOD);
	part.flow = "default-status";
	part.light = true;
	part.max = 100U;
	(void)memset(&fake_restart, 0, sizeof(fake_restart));
	part.info = (struct wifi_info){.state = W_ONLINE,
				       .ssid = "Home",
				       .host = "lumnal-514d01.local",
				       .address = net_htonl(0x0A000017U)};
	part.id = (struct identity_public){
	    .token = TOKEN, .pin = "pin=", .ssid = "Lumnal-514D01", .passphrase = "SECRETSECRET"};
	push_http_init(TOKEN, &port);
	zassert_equal(log_in(GOOD), 200);
	(void)memset(&up, 0, sizeof(up));
}

/* ---- the login ---- */

ZTEST(web_api, test_the_login)
{
	zassert_not_null(strstr(head, "Content-Type: application/json\r\n"));
	zassert_equal(log_in(GOOD), 200);
	zassert_equal(newest(), EV_LOGIN);
	(void)send_with("POST", API "login", HOST ORIGIN JSON, "{\"password\":\"" GOOD "\"}");
	zassert_not_null(strstr(head, "; Path=/; Secure; HttpOnly; SameSite=Strict\r\nSet-Cookie"));
	zassert_not_null(strstr(
	    head, "; Max-Age=34560000; Path=/; Secure; HttpOnly; SameSite=Strict\r\nContent"));
	zassert_not_null(strstr(head, "Cache-Control: no-store\r\n"));
	zassert_str_equal(answer, "{}");
	zassert_equal(send_with("POST", API "login", HOST ORIGIN JSON, "{}"), 400);
	zassert_str_equal(answer, "{\"error\":\"password\"}");
	/* another site cannot even try a password */
	zassert_equal(send_with("POST", API "login", HOST JSON, "{\"password\":\"x\"}"), 403);
	zassert_equal(send_with("POST", API "login", HOST JSON "Origin: https://evil.example\r\n",
				"{\"password\":\"x\"}"),
		      403);
	zassert_equal(send_with("POST", API "login", HOST ORIGIN, "{\"password\":\"x\"}"), 415);
	zassert_equal(send_with("GET", API "login", HOST, ""), 405);
	zassert_equal(newest(), EV_LOGIN);
	for (uint32_t i = 1U; i <= 5U; i++) {
		zassert_equal(log_in("wrong horse"), 401);
		zassert_equal(newest(), (i < 5U) ? EV_LOGIN_WRONG : EV_LOGIN_WAIT);
	}
	zassert_not_null(strstr(head, "Retry-After: 60\r\n"));
	zassert_is_null(strstr(head, "Set-Cookie"));
	zassert_equal(log_in(GOOD), 429);
	zassert_not_null(strstr(head, "Retry-After: 60\r\n"));
	/* with the mark */
	zassert_equal(send_with("POST", API "login", headers(), "{\"password\":\"" GOOD "\"}"),
		      200);
	k_msleep(60000);
	no_random = true;
	zassert_equal(log_in(GOOD), 503);
}

ZTEST(web_api, test_the_logout)
{
	zassert_equal(post(API "logout", "{}"), 200);
	zassert_not_null(strstr(head, "Set-Cookie: __Host-s=; Max-Age=0; Path=/; Secure"));
	zassert_equal(get(API "state"), 401);
	zassert_equal(post(API "logout", "{}"), 401);
}

/* ---- the rights: each path of the table ---- */

static const struct {
	const char *path;
	const char *body; /* NULL: a GET */
} paths[] = {{API "state", NULL},
	     {API "networks", NULL},
	     {API "logout", "{}"},
	     {API "flow", "{\"name\":\"level-gauge\"}"},
	     {API "device", "{\"name\":\"Desk\"}"},
	     {API "token", "{}"},
	     {API "jenkins", "{\"url\":\"https://a.example/job/b\"}"},
	     {API "jenkins/remove", "{}"},
	     {API "password", "{\"old\":\"" GOOD "\",\"new\":\"another horse\"}"},
	     {API "update", NULL},
	     {API "update/begin", "{\"password\":\"" GOOD "\",\"size\":100}"},
	     {API "update/end", "{}"},
	     {API "update/cancel", "{}"},
	     {API "wifi", "{\"ssid\":\"New\",\"password\":\"12345678\",\"open\":false}"}};

static void expect_nothing(void)
{
	zassert_equal(cfg.sets + part.removed + part.changes, 0U);
	zassert_equal(up.call, 0);
	zassert_equal(part.connection.url[0], '\0');
	zassert_str_equal(part.id.token, TOKEN);
	zassert_str_equal(part.flow, "default-status");
	zassert_is_null(request.answer.then);
}

ZTEST(web_api, test_no_right_without_a_session)
{
	for (size_t i = 0U; i < ARRAY_SIZE(paths); i++) {
		const char *way = (paths[i].body == NULL) ? "GET" : "POST";
		const char *body = (paths[i].body == NULL) ? "" : paths[i].body;
		char with_mark[400];

		(void)snprintf(with_mark, sizeof(with_mark),
			       HOST ORIGIN JSON "Cookie: __Host-m=%s\r\nX-Lumnal-Csrf: %s\r\n",
			       mark, csrf);
		zassert_equal(send_with(way, paths[i].path, HOST ORIGIN JSON, body), 401, "%zu", i);
		zassert_equal(send_with(way, paths[i].path, with_mark, body), 401, "%zu", i);
		zassert_equal(request.answer.len, 0U);
		zassert_equal(send_with("PUT", paths[i].path, HOST, ""), 401);
		expect_nothing();
	}
}

ZTEST(web_api, test_no_change_from_another_page)
{
	char text[500];

	for (size_t i = 0U; i < ARRAY_SIZE(paths); i++) {
		static const struct {
			const char *headers;
			int code;
		} all[] = {{HOST JSON, 403},
			   {HOST JSON "Origin: null\r\n", 403},
			   {HOST JSON "Origin: http://lumnal-514d01.local\r\n", 403},
			   {HOST JSON "Origin: https://lumnal-514d01.local.evil.example\r\n", 403},
			   {JSON "Host: \r\nOrigin: https://\r\n", 403},
			   {HOST ORIGIN, 415},
			   {HOST ORIGIN "Content-Type: text/plain\r\n", 415}};

		if (paths[i].body == NULL) {
			(void)snprintf(text, sizeof(text), "%s", headers());
			zassert_equal(send_with("POST", paths[i].path, text, "{}"), 405);
			zassert_not_null(strstr(head, "Allow: GET\r\n"));
			continue;
		}
		zassert_equal(send_with("GET", paths[i].path, headers(), ""), 405);
		zassert_not_null(strstr(head, "Allow: POST\r\n"));
		for (size_t k = 0U; k < ARRAY_SIZE(all); k++) {
			(void)snprintf(text, sizeof(text),
				       "%sCookie: __Host-s=%s\r\nX-Lumnal-Csrf: %s\r\n",
				       all[k].headers, session_id, csrf);
			zassert_equal(send_with("POST", paths[i].path, text, paths[i].body),
				      all[k].code, "%zu %zu", i, k);
		}
		(void)snprintf(text, sizeof(text), HOST ORIGIN JSON "Cookie: __Host-s=%s\r\n",
			       session_id);
		zassert_equal(send_with("POST", paths[i].path, text, paths[i].body), 403);
		(void)snprintf(&text[strlen(text)], 100, "X-Lumnal-Csrf: %s\r\n", session_id);
		zassert_equal(send_with("POST", paths[i].path, text, paths[i].body), 403);
		expect_nothing();
	}
}

ZTEST(web_api, test_the_page)
{
	zassert_equal(send_with("GET", "/", HOST, ""), 200);
	zassert_not_null(strstr(head, "X-Page: web\r\n"));
	zassert_not_null(strstr(head, "Content-Type: text/html; charset=utf-8\r\n"));
	zassert_str_equal(answer, "html");
	zassert_equal(send_with("POST", "/", headers(), "{}"), 405);
	zassert_not_null(strstr(head, "Allow: GET\r\n"));
}

ZTEST(web_api, test_other_paths)
{
	zassert_equal(get(API "setup"), 404);
	zassert_equal(get(API), 404);
	zassert_equal(send_with("POST", PUSH_PATH, "Authorization: Bearer " TOKEN "\r\n",
				"{\"state\":\"success\"}"),
		      200);
	zassert_equal(part.pushes, 1U);
	zassert_equal(send_with("POST", PUSH_PATH, headers(), "{\"state\":\"success\"}"), 401,
		      "a session is no token");
}

ZTEST(web_api, test_an_automatic_request)
{
	char text[500];

	(void)snprintf(text, sizeof(text), "%sX-Lumnal-Auto: 1\r\n", headers());
	k_sleep(K_MINUTES(10));
	zassert_equal(send_with("GET", API "state", text, ""), 200);
	k_sleep(K_MINUTES(6));
	zassert_equal(send_with("GET", API "state", text, ""), 401);
}

/* ---- the state ---- */

ZTEST(web_api, test_the_state)
{
	static const char want[] =
	    ",\"name\":\"Lumnal-514D01\",\"store\":\"saved\",\"on\":true,\"max\":100,"
	    "\"flow\":\"default-status\",\"flows\":[\"default-status\",\"level-gauge\"],\"push\":"
	    "null,\"ssid\":\"Home\","
	    "\"address\":\"10.0.0.23\",\"host\":\"lumnal-514d01.local\",\"reason\":\"\","
	    "\"fingerprint\":\"00:";

	zassert_equal(get(API "state"), 200);
	zassert_not_null(strstr(answer, want), "%s", answer);
	zassert_not_null(strstr(answer, ",\"pin\":\"pin=\",\"now\":"));
	zassert_not_null(strstr(answer, ",\"jenkins\":{\"url\":\"\","));
	zassert_is_null(strstr(answer, TOKEN), "no secret");
	zassert_is_null(strstr(answer, "SECRET"));
	zassert_not_null(strstr(head, "Cache-Control: no-store\r\n"));
	(void)send_with("POST", PUSH_PATH, "Authorization: Bearer " TOKEN "\r\n",
			"{\"state\":\"failure\"}");
	(void)send_with("POST", PUSH_PATH, "Authorization: Bearer " TOKEN "\r\n",
			"{\"heartbeat\":true}");
	k_msleep(4500);
	(void)get(API "state");
	zassert_not_null(strstr(answer, ",\"push\":{\"age_s\":4,\"state\":\"failure\"}"));
	(void)send_with("POST", PUSH_PATH, "Authorization: Bearer " TOKEN "\r\n", "{\"level\":-7}");
	(void)strcpy(part.info.ssid, "\xE9");
	(void)get(API "state");
	zassert_not_null(strstr(answer, ",\"push\":{\"age_s\":0,\"level\":-7},\"ssid\":\"\""));
	(void)send_with("POST", PUSH_PATH, "Authorization: Bearer " TOKEN "\r\n", "{\"level\":60}");
	(void)get(API "state");
	zassert_not_null(strstr(answer, "\"level\":60}"));
}

/* The longest texts that each part can have fit in the buffer. */
ZTEST(web_api, test_the_longest_state)
{
	k_sleep(K_SECONDS(1000)); /* a time of 4 digits; the largest has 10 */
	store_password(GOOD);
	zassert_equal(log_in(GOOD), 200);
	(void)memset(cfg.data[CFG_ID_DEVICE_NAME], 'n', 32U);
	cfg.len[CFG_ID_DEVICE_NAME] = 32U;
	cfg.state = CFG_PENDING;
	(void)memset(part.info.ssid, 1, WIFI_SSID_MAX);
	part.info.reason = WR_NO_ADDRESS;
	part.info.address = UINT32_MAX;
	(void)memset(part.id.pin, 'p', IDENTITY_PIN_LEN);
	(void)memset(part.poll.url, 'u', CONNECTION_URL_MAX);
	(void)memset(part.poll.user, 'u', CONNECTION_TEXT_MAX);
	(void)memset(part.poll.time_server, 't', CONNECTION_TEXT_MAX);
	(void)memset(part.poll.cert.name, 'n', POLL_CERT_NAME_MAX);
	(void)memset(part.poll.state, 's', FLOW_TEXT_MAX);
	part.poll.age_ms = UINT32_MAX;
	part.poll.reason = POLL_PERMISSION;
	part.poll.http = 500U;
	for (uint32_t i = 0U; i < (EVENT_LOG_MAX * 100U); i++) {
		event_log_add(((i / 100U) % 2U) == 0U ? EV_LOGIN : EV_LOGIN_WRONG);
	}
	zassert_equal(get(API "state"), 200);
	zassert_equal(answer[request.answer.len - 1U], '}');
	zassert_true(request.answer.len < (3584U - (6U * (EVENT_LOG_MAX + 1U))), "%zu",
		     request.answer.len);
}

ZTEST(web_api, test_the_networks)
{
	zassert_equal(get(API "networks?again=1"), 200);
	zassert_str_equal(answer,
			  "{\"scanning\":false,\"networks\":[{\"ssid\":\"Home\",\"rssi\":-40,"
			  "\"security\":\"personal\"}]}");
}

/* ---- the changes ---- */

ZTEST(web_api, test_the_flow_and_the_name)
{
	static const char *const wrong[] = {"{\"name\":\"other\"}", "{\"name\":\"\"}", "{}",
					    "{\"name\":\"123456789012345678901234567890123\"}"};
	static const char *const wrong_names[] = {"{\"name\":\"\"}", "{\"name\":\"a<b\"}",
						  "{\"name\":\"\\u00e9\"}"};

	zassert_equal(post(API "flow", "{\"name\":\"level-gauge\"}"), 200);
	zassert_str_equal(part.flow, "level-gauge");
	zassert_mem_equal(cfg.data[CFG_ID_FLOW], "level-gauge", 11U);
	for (size_t i = 0U; i < ARRAY_SIZE(wrong); i++) {
		zassert_equal(post(API "flow", wrong[i]), 400);
		zassert_str_equal(answer, "{\"error\":\"name\"}");
	}
	for (size_t i = 0U; i < ARRAY_SIZE(wrong_names); i++) {
		zassert_equal(post(API "device", wrong_names[i]), 400);
	}
	zassert_equal(post(API "device", "{\"name\":\"Desk 2_a.b-c\"}"), 200);
	(void)get(API "state");
	zassert_not_null(strstr(answer, "\"name\":\"Desk 2_a.b-c\""));
	cfg.rc = -EAGAIN;
	zassert_equal(post(API "flow", "{\"name\":\"default-status\"}"), 503);
	zassert_str_equal(part.flow, "level-gauge", "not used when it cannot be saved");
	zassert_equal(post(API "device", "{\"name\":\"Desk\"}"), 503);
	cfg.rc = -EINVAL; /* the mark of the store */
	zassert_equal(post(API "device", "{\"name\":\"LMN1\"}"), 400);
}

ZTEST(web_api, test_a_new_token)
{
	part.token_rc = -EROFS;
	zassert_equal(post(API "token", "{}"), 503);
	zassert_equal(send_with("POST", PUSH_PATH, "Authorization: Bearer " TOKEN "\r\n",
				"{\"heartbeat\":true}"),
		      200);
	part.token_rc = 0;
	zassert_equal(post(API "token", "{}"), 200);
	zassert_str_equal(answer, "{\"token\":\"" NEW_TOKEN "\"}");
	zassert_equal(newest(), EV_TOKEN);
	zassert_equal(send_with("POST", PUSH_PATH, "Authorization: Bearer " TOKEN "\r\n",
				"{\"heartbeat\":true}"),
		      401, "the old one ends at once");
	zassert_equal(send_with("POST", PUSH_PATH, "Authorization: Bearer " NEW_TOKEN "\r\n",
				"{\"heartbeat\":true}"),
		      200);
}

ZTEST(web_api, test_jenkins)
{
	static const struct {
		int rc;
		int code;
	} all[] = {{-CONNECTION_URL, 400},    {-CONNECTION_TOKEN_AGAIN, 400},
		   {-CONNECTION_FULL, 503},   {-CONNECTION_WIPED, 503},
		   {-CONNECTION_LOCKED, 503}, {-EROFS, 503}};

	zassert_equal(post(API "jenkins", paths[6].body), 200);
	zassert_str_equal(part.connection.url, "https://a.example/job/b");
	zassert_equal(newest(), EV_JENKINS);
	zassert_equal(post(API "jenkins", "{\"url\":5}"), 400);
	zassert_str_equal(answer, "{\"error\":\"url\"}");
	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		part.poll_rc = all[i].rc;
		zassert_equal(post(API "jenkins", paths[6].body), all[i].code, "%zu", i);
		zassert_not_null(strstr(answer, "{\"error\":\""));
	}
	zassert_equal(post(API "jenkins/remove", "{}"), 503);
	part.poll_rc = 0;
	zassert_equal(post(API "jenkins/remove", "{}"), 200);
	zassert_equal(part.removed, 2U);
}

/* TC-400: each change of the permission is an event, and nothing else is. */
ZTEST(web_api, test_old_encryption_is_an_event)
{
	const char *const on = "{\"url\":\"https://a.example/job/b\",\"old\":true}";

	zassert_equal(post(API "jenkins", on), 200);
	zassert_equal(newest(), EV_OLD_ON);
	zassert_equal(post(API "jenkins", on), 200);
	zassert_equal(newest(), EV_JENKINS);
	part.poll_rc = -CONNECTION_FULL;
	zassert_equal(post(API "jenkins", paths[6].body), 503);
	zassert_equal(newest(), EV_JENKINS, "nothing changed");
	part.poll_rc = 0;
	zassert_equal(post(API "jenkins", paths[6].body), 200);
	zassert_equal(newest(), EV_OLD_OFF);
	zassert_equal(post(API "jenkins", on), 200);
	zassert_equal(post(API "jenkins/remove", "{}"), 200);
	zassert_equal(newest(), EV_OLD_OFF);
}

ZTEST(web_api, test_a_new_password)
{
	const char *const good = "{\"old\":\"" GOOD "\",\"new\":\"another horse\"}";

	zassert_equal(post(API "password", "{\"old\":\"" GOOD "\"}"), 400);
	zassert_str_equal(answer, "{\"error\":\"new\"}");
	zassert_equal(post(API "password", "{\"old\":\"" GOOD "\",\"new\":\"123456789\"}"), 400);
	zassert_equal(post(API "password", "{\"old\":\"wrong\",\"new\":\"another horse\"}"), 400);
	zassert_str_equal(answer, "{\"error\":\"old\"}");
	cfg.rc = -EAGAIN;
	zassert_equal(post(API "password", good), 503);
	cfg.rc = 0;
	no_random = true;
	zassert_equal(post(API "password", good), 503);
	no_random = false;
	zassert_equal(get(API "state"), 200, "nothing changed");
	zassert_equal(post(API "password", good), 200);
	zassert_equal(newest(), EV_PASSWORD);
	zassert_equal(get(API "state"), 401, "all sessions end");
	zassert_equal(log_in(GOOD), 401);
	zassert_equal(log_in("another horse"), 200);
	for (uint32_t i = 0U; i < 5U; i++) {
		zassert_equal(post(API "password", "{\"old\":\"x\",\"new\":\"another horse\"}"),
			      400);
	}
	zassert_equal(post(API "password", good), 429);
	zassert_not_null(strstr(head, "Retry-After: 60\r\n"));
}

/* A setup or a reset, and a damaged record. */
ZTEST(web_api, test_the_settings_change)
{
	zassert_equal(get(API "state"), 200);
	cfg.data[CFG_ID_MARK_KEY][5]++;
	zassert_equal(get(API "state"), 401);
	zassert_equal(log_in(GOOD), 200);
	cfg.data[CFG_ID_WEB_PASSWORD][0] = 9U;
	zassert_equal(get(API "state"), 401);
	zassert_equal(log_in(GOOD), 401, "no password, no login");
	cfg.len[CFG_ID_WEB_PASSWORD] = 0U;
	zassert_equal(log_in(""), 401);
	store_password(GOOD);
	cfg.len[CFG_ID_MARK_KEY] = 0U;
	zassert_equal(log_in(GOOD), 401);
}

ZTEST(web_api, test_another_network)
{
	const char *const good = "{\"ssid\":\"New\",\"password\":\"12345678\",\"open\":false}";

	zassert_equal(post(API "wifi", good), 202);
	zassert_equal(part.changes, 0U, "not before the answer");
	zassert_false(request.answer.keep);
	zassert_not_null(request.answer.then);
	request.answer.then();
	zassert_equal(part.changes, 1U);
	zassert_str_equal(part.login.ssid, "New");
	zassert_equal(part.login.security, WS_PERSONAL);
	zassert_equal(newest(), EV_NETWORK);
	part.change_rc = -EBUSY; /* the network went away before it */
	zassert_equal(post(API "wifi", "{\"ssid\":\"C\",\"password\":\"\",\"open\":true}"), 202);
	event_log_add(EV_LOST);
	request.answer.then();
	zassert_equal(part.login.security, WS_OPEN);
	zassert_equal(newest(), EV_LOST);
	zassert_equal(post(API "wifi", "{\"ssid\":\"New\",\"password\":\"1\",\"open\":false}"),
		      400);
	zassert_str_equal(answer, "{\"error\":\"password\"}");
	zassert_equal(post(API "wifi", "{\"ssid\":\"New\"}"), 400);
	part.info.state = W_CHANGE;
	zassert_equal(post(API "wifi", good), 409);
	zassert_is_null(request.answer.then);
}

/* SYS-015: the brightness is stored, on and off is not. */
ZTEST(web_api, test_the_light)
{
	static const char *const bad[] = {"{\"max\":9}", "{\"max\":101}", "{\"max\":300}",
					  "{\"on\":1}", "{\"max\":50,\"x\":1}"};
	uint32_t sets = cfg.sets;

	zassert_equal(post(API "light", "{\"on\":false}"), 200);
	zassert_false(part.light);
	zassert_equal(part.max, 100U);
	zassert_equal(cfg.sets, sets);
	zassert_equal(get(API "state"), 200);
	zassert_not_null(strstr(answer, "\"on\":false,\"max\":100"), "%s", answer);
	zassert_equal(post(API "light", "{\"max\":10}"), 200);
	zassert_equal(part.max, 10U);
	zassert_false(part.light);
	zassert_equal(cfg.len[CFG_ID_MAX_BRIGHTNESS], 1U);
	zassert_equal(cfg.data[CFG_ID_MAX_BRIGHTNESS][0], 10U);
	zassert_equal(post(API "light", "{\"on\":true,\"max\":100}"), 200);
	zassert_true(part.light);
	zassert_equal(part.max, 100U);
	for (size_t i = 0U; i < ARRAY_SIZE(bad); i++) {
		zassert_equal(post(API "light", bad[i]), 400, "%s", bad[i]);
	}
	cfg.rc = -ENOSPC;
	zassert_not_equal(post(API "light", "{\"on\":false,\"max\":50}"), 200);
	zassert_true(part.light, "all or nothing");
	zassert_equal(part.max, 100U);
	zassert_equal(send_with("POST", API "light", HOST ORIGIN JSON, "{\"on\":false}"), 401);
	zassert_true(part.light);
}

/* SYS-041: with the password again; the device restarts after the answer. */
ZTEST(web_api, test_the_factory_reset)
{
	zassert_equal(
	    send_with("POST", API "reset", HOST ORIGIN JSON, "{\"password\":\"" GOOD "\"}"), 401);
	zassert_equal(post(API "reset", "{}"), 400);
	zassert_equal(post(API "reset", "{\"password\":\"wrong horse\"}"), 400);
	zassert_str_equal(answer, "{\"error\":\"password\"}");
	zassert_is_null(request.answer.then);
	zassert_equal(newest(), EV_LOGIN_WRONG);
	zassert_equal(get(API "state"), 200, "the session is still there");
	updating = true; /* SW-042: also a firmware on trial */
	zassert_equal(post(API "reset", "{\"password\":\"" GOOD "\"}"), 409);
	zassert_is_null(request.answer.then);
	updating = false;
	zassert_equal(post(API "reset", "{\"password\":\"" GOOD "\"}"), 202);
	zassert_false(request.answer.keep);
	zassert_equal(fake_restart.restarts, 0U);
	request.answer.then();
	zassert_equal(fake_restart.restarts, 1U);
	zassert_equal(fake_restart.reset, RESET_FACTORY);
	/* this door has the same limit as the login */
	for (uint32_t i = 0U; i < 5U; i++) {
		(void)post(API "reset", "{\"password\":\"wrong horse\"}");
	}
	zassert_equal(post(API "reset", "{\"password\":\"" GOOD "\"}"), 429);
	zassert_is_null(request.answer.then);
}

/* ---- a firmware update (plan 40 section 4.3) ---- */

static bool is_mine(void)
{
	char text[WEB_ID_TEXT];

	(void)bin2hex(up.session, sizeof(up.session), text, sizeof(text));
	return strcmp(text, session_id) == 0;
}

/* headers() with the type of a piece. */
static const char *piece_headers(const char *type)
{
	static char text[400];

	(void)snprintf(text, sizeof(text),
		       HOST ORIGIN "%sCookie: __Host-s=%s\r\nX-Lumnal-Csrf: %s\r\n", type,
		       session_id, csrf);
	return text;
}
#define BYTES "Content-Type: application/octet-stream\r\n"

/* SW-039: the password again, with the limit of the login. */
ZTEST(web_api, test_the_begin_of_an_update)
{
	zassert_equal(post(API "update/begin", "{\"password\":\"" GOOD "\"}"), 400);
	zassert_str_equal(answer, "{\"error\":\"size\"}");
	zassert_equal(post(API "update/begin", "{\"password\":\"bad horse\",\"size\":9}"), 400);
	zassert_str_equal(answer, "{\"error\":\"password\"}");
	zassert_equal(newest(), EV_LOGIN_WRONG);
	zassert_equal(up.call, 0);
	zassert_equal(post(API "update/begin", "{\"password\":\"" GOOD "\",\"size\":1376256}"),
		      202);
	zassert_equal(up.call, 'b');
	zassert_equal(up.number, 1376256U);
	zassert_true(is_mine());
	zassert_false(request.answer.keep, "the server works between two connections");
	up.rc = -EFBIG;
	zassert_equal(post(API "update/begin", "{\"password\":\"" GOOD "\",\"size\":9999999}"),
		      413);
	zassert_not_null(strstr(answer, "\"error\":\"size\""));
	up.rc = -EBUSY; /* a reset is open */
	zassert_equal(post(API "update/begin", "{\"password\":\"" GOOD "\",\"size\":99}"), 409);
	/* an update runs, or this firmware is on trial: no look at the password */
	up.call = '\0';
	updating = true;
	zassert_equal(post(API "update/begin", "{\"password\":\"bad\",\"size\":99}"), 409);
	zassert_equal(up.call, 0);
	updating = false;
	for (uint32_t i = 0U; i < 5U; i++) {
		(void)post(API "update/begin", "{\"password\":\"wrong horse\",\"size\":99}");
	}
	zassert_equal(post(API "update/begin", "{\"password\":\"" GOOD "\",\"size\":99}"), 429);
	zassert_equal(up.call, 0);
}

ZTEST(web_api, test_the_pieces_of_an_update)
{
	static const char *const bad[] = {"",	    "?at",	    "?at=",  "?at=-1",
					  "?at=1x", "?at=12345678", "?to=1", "?at=1&b=2"};
	static const struct {
		int rc, code;
		const char *answer;
	} all[] = {{0, 200, "{\"next\":8192}"},
		   {-EINVAL, 409, "{\"next\":8192}"},
		   {-EBUSY, 409, "{\"next\":8192}"},
		   {-EPERM, 403, "{\"next\":8192}"},
		   {-ENOEXEC, 400, "{\"next\":8192,\"error\":\"file\"}"},
		   {-EIO, 500, "{\"next\":8192,\"error\":\"flash\"}"}};
	static char most[UPDATE_PIECE_MAX + 2U];
	const char *path = API "update/data?at=4096";

	for (size_t i = 0U; i < ARRAY_SIZE(bad); i++) {
		char text[60];

		(void)snprintf(text, sizeof(text), API "update/data%s", bad[i]);
		zassert_equal(send_with("POST", text, piece_headers(BYTES), "abc"), 400, "%s",
			      bad[i]);
		zassert_str_equal(answer, "{\"error\":\"at\"}");
	}
	zassert_equal(up.call, 0);
	up.info.next = 8192U;
	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		up.rc = all[i].rc;
		zassert_equal(send_with("POST", path, piece_headers(BYTES), "xyz"), all[i].code);
		zassert_str_equal(answer, all[i].answer);
		zassert_true(is_mine());
		zassert_equal(up.call, 'p');
		zassert_equal(up.number, 4096U);
		zassert_equal(up.len, 3U);
		zassert_equal(up.first, 'x');
	}
	up.rc = 0;
	(void)memset(most, 'm', UPDATE_PIECE_MAX);
	zassert_equal(send_with("POST", path, piece_headers(BYTES), most), 200);
	zassert_equal(up.len, UPDATE_PIECE_MAX);
	zassert_true(request.answer.keep, "the next piece comes in this connection");
	most[UPDATE_PIECE_MAX] = 'm';
	zassert_equal(send_with("POST", path, piece_headers(BYTES), most), 413);
	/* the rights */
	up.call = '\0';
	zassert_equal(send_with("POST", path, HOST ORIGIN BYTES, "x"), 401);
	zassert_equal(send_with("POST", path, headers(), "x"), 415, "JSON");
	zassert_equal(send_with("POST", path, piece_headers(""), "x"), 415);
	zassert_equal(send_with("GET", path, piece_headers(BYTES), ""), 405);
	csrf[0] ^= 1;
	zassert_equal(send_with("POST", path, piece_headers(BYTES), "x"), 403);
	zassert_equal(up.call, 0);
}

ZTEST(web_api, test_the_end_and_the_cancel_of_an_update)
{
	zassert_equal(post(API "update/end", "{}"), 202);
	zassert_equal(up.call, 'e');
	zassert_true(is_mine());
	zassert_false(request.answer.keep);
	up.rc = -EINVAL;
	zassert_equal(post(API "update/end", "{}"), 409);
	up.rc = 0;
	zassert_equal(post(API "update/cancel", "{}"), 200);
	zassert_equal(up.call, 'c');
	up.rc = -EPERM;
	zassert_equal(post(API "update/cancel", "{}"), 403);
	/* each end of the session ends its upload */
	zassert_equal(up.gone, 0U);
	zassert_equal(post(API "logout", "{}"), 200);
	zassert_equal(up.gone, 1U);
	zassert_true(is_mine());
	zassert_equal(log_in(GOOD), 200);
	zassert_equal(up.gone, 1U);
	store_password("another horse");
	zassert_equal(get(API "state"), 401);
	zassert_equal(up.gone, 2U);
}

ZTEST(web_api, test_the_state_of_an_update)
{
	static const struct {
		enum update_state state;
		const char *name;
		bool keep;
	} states[] = {{UPDATE_NONE, "none", true},
		      {UPDATE_WAIT_LIGHT, "light", false},
		      {UPDATE_RECEIVE, "receive", true},
		      {UPDATE_CHECK, "check", false},
		      {UPDATE_RESTART, "restart", true}};
	static const struct {
		int error;
		const char *name;
	} errors[] = {{-EFBIG, "size"},		{-ENOEXEC, "file"},	   {-ENODEV, "product"},
		      {-ENXIO, "hardware"},	{-EPROTO, "older"},	   {-EALREADY, "same"},
		      {-EBADMSG, "damaged"},	{-EACCES, "signature"},	   {-EIO, "flash"},
		      {-ENOSPC, "store"},	{-ETIME, "light"},	   {-ETIMEDOUT, "time"},
		      {-ECONNRESET, "session"}, {-ECANCELED, "cancelled"}, {-EFAULT, "flash"}};
	static const char *const results[] = {"none", "tried", "ok", "back", "none"};
	char want[40];

	up.info = (struct update_info){.next = 8192U, .size = 967516U};
	zassert_equal(get(API "update"), 200);
	zassert_not_null(strstr(answer, "{\"next\":8192,\"size\":967516,\"state\":\"none\","
					"\"error\":\"\",\"confirmed\":true,\"test\":true,"
					"\"running\":{\"version\":\""));
	zassert_not_null(strstr(answer, "\"hash\":\"1a2b3c4d\"},\"last\":{\"reason\":\"\","
					"\"result\":\"none\",\"hash\":\"00000000\"}}"));
	for (size_t i = 0U; i < ARRAY_SIZE(states); i++) {
		up.info.state = states[i].state;
		zassert_equal(get(API "update"), 200);
		(void)snprintf(want, sizeof(want), "\"state\":\"%s\"", states[i].name);
		zassert_not_null(strstr(answer, want), "%s", answer);
		zassert_equal(request.answer.keep, states[i].keep);
	}
	for (size_t i = 0U; i < ARRAY_SIZE(errors); i++) {
		up.info.error = errors[i].error;
		zassert_equal(get(API "update"), 200);
		(void)snprintf(want, sizeof(want), "\"error\":\"%s\"", errors[i].name);
		zassert_not_null(strstr(answer, want), "%s", answer);
	}
	up.trial = true;
	up.last = (struct update_record){.reason = REASON_NOT_HEALTHY, .to = {0xAB, 1, 2, 3, 4}};
	for (size_t i = 0U; i < ARRAY_SIZE(results); i++) {
		up.last.result = (uint8_t)i;
		zassert_equal(get(API "update"), 200);
		(void)snprintf(want, sizeof(want), "\"result\":\"%s\"", results[i]);
		zassert_not_null(strstr(answer, want), "%s", answer);
	}
	zassert_not_null(strstr(answer, "\"confirmed\":false"));
	zassert_not_null(strstr(answer, "\"reason\":\"health\""));
	zassert_not_null(strstr(answer, "\"hash\":\"ab010203\"}}"));
}

ZTEST_SUITE(web_api, NULL, NULL, before, NULL, NULL);
