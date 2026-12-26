/* SPDX-License-Identifier: Apache-2.0 */
/*
 * TC-389, TC-394 (SYS-012, SYS-039, SW-030, SW-034; plan 39 section 4.9): the requests in the setup
 * network, as complete requests through http_request. The Wi-Fi thread is that of the test.
 */
#include <errno.h>
#include <stdio.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/net/net_ip.h>
#include <zephyr/ztest.h>

#include "net/identity.h"
#include "web/web_hash.h"
#include "web/web_page.h"
#include "web/web_setup.h"
#include "wifi/wifi_thread.h"

#define HOST "Host: 192.168.4.1\r\n"
#define ORIGIN "Origin: http://192.168.4.1\r\n"
#define JSON "Content-Type: application/json\r\n"
#define FORM "/api/v1/setup"
#define DONE "/api/v1/setup/done"
#define GOOD "{\"ssid\":\"Home\",\"password\":\"12345678\",\"open\":false,\"web\":\"0123456789\"}"

static const uint8_t page_data[] = {0x1f, 0x8b, 0x00};
const struct web_page web_page_setup = {"Content-Encoding: gzip\r\n", page_data, 3U};

static struct {
	struct wifi_info info;
	struct wifi_net nets[WIFI_NETS_MAX];
	size_t count;
	int setup_rc;
	int done_rc;
	struct wifi_login login;
	char web[WEB_PASSWORD_BYTES_MAX + 1U];
	uint32_t forms;
	uint32_t scans;
	uint32_t dones;
} wifi;

void wifi_thread_info(struct wifi_info *to) { *to = wifi.info; }
size_t wifi_thread_nets(struct wifi_net *to, size_t cap)
{
	zassert_equal(cap, WIFI_NETS_MAX);
	(void)memcpy(to, wifi.nets, wifi.count * sizeof(wifi.nets[0]));
	return wifi.count;
}
int wifi_thread_scan(void)
{
	wifi.scans++;
	return -EBUSY;
}
int wifi_thread_setup(const struct wifi_login *l, const char *web)
{
	wifi.login = *l;
	(void)strcpy(wifi.web, web);
	wifi.forms++;
	return wifi.setup_rc;
}
int wifi_thread_setup_done(void)
{
	wifi.dones++;
	return wifi.done_rc;
}
bool web_password_ok(const char *password)
{
	return strlen(password) >= WEB_PASSWORD_CHARS_MIN; /* the real one has its own suite */
}
const struct identity_public *identity_get(void)
{
	static struct identity_public id = {.ssid = "Lumnal-514D01", .passphrase = "SECRET"};

	for (size_t i = 0U; i < sizeof(id.cert_hash); i++) {
		id.cert_hash[i] = (uint8_t)(0xA0U + i);
	}
	return &id;
}

/* ---- */

static struct http_request request;
static uint8_t body_room[1024];
static char head[768];

static int send_text(const char *text)
{
	size_t used;

	http_request_begin(&request, web_setup_route, body_room, sizeof(body_room));
	(void)http_request_feed(&request, (const uint8_t *)text, strlen(text), &used);
	zassert_not_equal(request.code, 0U, "not complete: %s", text);
	zassert_true(http_answer_head(&request, head, sizeof(head)) > 0U);
	return request.code;
}

static int get(const char *path)
{
	char text[200];

	(void)snprintf(text, sizeof(text), "GET %s HTTP/1.1\r\n" HOST "\r\n", path);
	return send_text(text);
}

static int post(const char *path, const char *headers, const char *body)
{
	static char text[1500];

	(void)snprintf(text, sizeof(text), "POST %s HTTP/1.1\r\n%sContent-Length: %zu\r\n\r\n%s",
		       path, headers, strlen(body), body);
	return send_text(text);
}

static void expect_body(const char *want)
{
	zassert_equal(request.answer.len, strlen(want), "%s", (const char *)request.answer.body);
	zassert_mem_equal(request.answer.body, want, strlen(want), "%s",
			  (const char *)request.answer.body);
	zassert_not_null(strstr(head, "Cache-Control: no-store\r\n"));
	zassert_not_null(strstr(head, "X-Content-Type-Options: nosniff\r\n"));
	zassert_not_null(strstr(head, "Content-Type: application/json\r\n"));
	zassert_true(request.answer.keep);
}

static void before(void *unused)
{
	ARG_UNUSED(unused);
	(void)memset(&wifi, 0, sizeof(wifi));
	wifi.info = (struct wifi_info){.state = W_SETUP, .host = "lumnal-514d01.local"};
}

ZTEST(web_setup, test_the_page)
{
	zassert_equal(get("/"), 200);
	zassert_equal_ptr(request.answer.body, page_data);
	zassert_equal(request.answer.len, 3U);
	zassert_true(request.answer.keep);
	zassert_not_null(strstr(head, "Content-Encoding: gzip\r\n"));
	zassert_not_null(strstr(head, "Content-Type: text/html; charset=utf-8\r\n"));
}

/* The question of a phone, for any name and path, goes to the page. */
ZTEST(web_setup, test_the_way_to_the_page)
{
	static const char *const all[] = {
	    "GET /generate_204 HTTP/1.1\r\nHost: connectivitycheck.gstatic.com\r\n\r\n",
	    "GET / HTTP/1.1\r\nHost: captive.apple.com\r\n\r\n",
	    "GET /api/v1/setup HTTP/1.1\r\nHost: evil.example\r\n\r\n",
	    "GET / HTTP/1.0\r\n\r\n",
	    "GET /other HTTP/1.1\r\n" HOST "\r\n",
	    "GET /a-path-that-is-much-longer-than-the-field-for-it HTTP/1.1\r\n" HOST "\r\n",
	};

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		zassert_equal(send_text(all[i]), 302, "%zu", i);
		zassert_not_null(strstr(head, "Location: http://192.168.4.1/\r\n"));
		zassert_equal(request.answer.len, 0U);
	}
}

ZTEST(web_setup, test_the_state)
{
	static const struct {
		enum wifi_state state;
		const char *text;
	} states[] = {{W_SETUP, "setup"},
		      {W_TRY, "joining"},
		      {W_SAVE, "joining"},
		      {W_DONE, "done"},
		      {W_ONLINE, "done"}};
	static const char *const reasons[] = {"",	    "refused", "not_found",
					      "no_address", "timeout", "not_saved"};
	char want[40];

	zassert_equal(get(FORM), 200);
	expect_body("{\"state\":\"setup\",\"reason\":\"\",\"ssid\":\"\",\"address\":\"\","
		    "\"host\":\"lumnal-514d01.local\",\"name\":\"Lumnal-514D01\",\"fingerprint\":"
		    "\"A0:A1:A2:A3:A4:A5:A6:A7:A8:A9:AA:AB:AC:AD:AE:AF:"
		    "B0:B1:B2:B3:B4:B5:B6:B7:B8:B9:BA:BB:BC:BD:BE:BF\"}");
	for (size_t i = 0U; i < ARRAY_SIZE(states); i++) {
		wifi.info.state = states[i].state;
		(void)get(FORM);
		(void)snprintf(want, sizeof(want), "{\"state\":\"%s\"", states[i].text);
		zassert_mem_equal(request.answer.body, want, strlen(want));
	}
	for (size_t i = 0U; i < ARRAY_SIZE(reasons); i++) {
		wifi.info.reason = (enum wifi_reason)i;
		(void)get(FORM);
		(void)snprintf(want, sizeof(want), "\"reason\":\"%s\"", reasons[i]);
		zassert_not_null(strstr((const char *)request.answer.body, want));
	}
	wifi.info.address = net_htonl(0x0A000017U);
	(void)strcpy(wifi.info.ssid, "a\"b");
	(void)get(FORM);
	zassert_not_null(strstr((const char *)request.answer.body,
				"\"ssid\":\"a\\\"b\",\"address\":\"10.0.0.23\""));
	(void)strcpy(wifi.info.ssid, "\xE9");
	(void)get(FORM);
	zassert_not_null(strstr((const char *)request.answer.body, "\"ssid\":\"\""));
	zassert_is_null(strstr((const char *)request.answer.body, "SECRET"));
}

ZTEST(web_setup, test_the_networks)
{
	static const struct wifi_net nets[] = {{"Home", -40, WS_PERSONAL},
					       {"\xFF", -45, WS_OPEN}, /* no UTF-8 */
					       {"<Cafe>", -128, WS_OPEN},
					       {"Old", 3, WS_UNSUPPORTED}};

	zassert_equal(get("/api/v1/networks"), 200);
	expect_body("{\"scanning\":false,\"networks\":[]}");
	(void)memcpy(wifi.nets, nets, sizeof(nets));
	wifi.count = ARRAY_SIZE(nets);
	wifi.info.scanning = true;
	zassert_equal(get("/api/v1/networks?x"), 200);
	expect_body("{\"scanning\":true,\"networks\":["
		    "{\"ssid\":\"Home\",\"rssi\":-40,\"security\":\"personal\"},"
		    "{\"ssid\":\"<Cafe>\",\"rssi\":-128,\"security\":\"open\"},"
		    "{\"ssid\":\"Old\",\"rssi\":-0,\"security\":\"unsupported\"}]}");
	zassert_equal(wifi.scans, 0U);
	zassert_equal(get("/api/v1/networks?again=1"), 200);
	zassert_equal(wifi.scans, 1U);
}

/* The longest names need more than the room: the weakest go, and the text stays correct. */
ZTEST(web_setup, test_too_many_long_names)
{
	uint32_t n = 0U;
	const char *text;

	wifi.count = WIFI_NETS_MAX;
	for (size_t i = 0U; i < WIFI_NETS_MAX; i++) {
		(void)memset(wifi.nets[i].ssid, 1, WIFI_SSID_MAX);
		wifi.nets[i].rssi = -100;
	}
	zassert_equal(get("/api/v1/networks"), 200);
	text = (const char *)request.answer.body;
	zassert_equal(strlen(text), request.answer.len);
	zassert_str_equal(&text[request.answer.len - 3U], "}]}");
	for (const char *at = text; (at = strstr(at, "\"ssid\"")) != NULL; at++) {
		n++;
	}
	zassert_between_inclusive(n, 7U, WIFI_NETS_MAX - 1U);
}

ZTEST(web_setup, test_a_good_form)
{
	zassert_equal(post(FORM, HOST ORIGIN JSON, GOOD), 202);
	expect_body("{}");
	zassert_str_equal(wifi.login.ssid, "Home");
	zassert_str_equal(wifi.login.password, "12345678");
	zassert_equal(wifi.login.security, WS_PERSONAL);
	zassert_str_equal(wifi.web, "0123456789");
	zassert_equal(
	    post(FORM, HOST ORIGIN "Content-Type: application/json;charset=utf-8\r\n",
		 "{\"web\":\"0123456789\",\"open\":true,\"password\":\"\",\"ssid\":\"C\"}"),
	    202);
	zassert_equal(wifi.login.security, WS_OPEN);
	wifi.setup_rc = -EBUSY;
	zassert_equal(post(FORM, HOST ORIGIN JSON, GOOD), 409);
	wifi.setup_rc = -EIO;
	zassert_equal(post(FORM, HOST ORIGIN JSON, GOOD), 503);
	zassert_equal(wifi.forms, 4U);
}

ZTEST(web_setup, test_a_wrong_form)
{
	static const struct {
		const char *body;
		const char *answer;
	} all[] = {
	    {"", "{\"error\":\"\"}"},
	    {"{\"ssid\":1}", "{\"error\":\"ssid\"}"},
	    {"{\"ssid\":\"\",\"password\":\"12345678\",\"open\":false,\"web\":\"0123456789\"}",
	     "{\"error\":\"ssid\"}"},
	    {"{\"ssid\":\"H\",\"password\":\"1234567\",\"open\":false,\"web\":\"0123456789\"}",
	     "{\"error\":\"password\"}"},
	    {"{\"ssid\":\"H\",\"password\":\"12345678\",\"open\":true,\"web\":\"0123456789\"}",
	     "{\"error\":\"password\"}"},
	    {"{\"ssid\":\"H\",\"password\":\"12345678\",\"open\":false,\"web\":\"012345678\"}",
	     "{\"error\":\"web\"}"},
	};

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		zassert_equal(post(FORM, HOST ORIGIN JSON, all[i].body), 400, "%zu", i);
		expect_body(all[i].answer);
	}
	zassert_equal(wifi.forms, 0U);
}

/* SYS-039: a page of another site cannot send the form. */
ZTEST(web_setup, test_refused_requests)
{
	static const struct {
		const char *headers;
		int code;
	} all[] = {
	    {HOST JSON, 403}, /* no origin */
	    {HOST JSON "Origin: null\r\n", 403},
	    {HOST JSON "Origin: https://192.168.4.1\r\n", 403},
	    {HOST JSON "Origin: http://192.168.4.1.evil.example\r\n", 403},
	    {HOST JSON ORIGIN ORIGIN, 403},
	    {ORIGIN JSON, 403}, /* no name */
	    {ORIGIN JSON "Host: evil.example\r\n", 403},
	    {HOST ORIGIN, 415},
	    {HOST ORIGIN "Content-Type: text/plain\r\n", 415},
	    {HOST ORIGIN "Content-Type: application/jsonx\r\n", 415},
	};
	static char large[WEB_SETUP_BODY_MAX + 2U];

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		zassert_equal(post(FORM, all[i].headers, GOOD), all[i].code, "%zu", i);
		zassert_equal(post(DONE, all[i].headers, "{}"), all[i].code, "%zu", i);
	}
	(void)memset(large, ' ', WEB_SETUP_BODY_MAX + 1U);
	zassert_equal(post(FORM, HOST ORIGIN JSON, large), 413);
	large[WEB_SETUP_BODY_MAX] = '\0';
	zassert_equal(post(FORM, HOST ORIGIN JSON, large), 400);
	zassert_equal(wifi.forms + wifi.dones, 0U);
}

/* Each path with each method that it does not have, and paths that are not here. */
ZTEST(web_setup, test_methods)
{
	static const char *const only_get[] = {"/", "/api/v1/networks"};
	char text[100];

	for (size_t i = 0U; i < ARRAY_SIZE(only_get); i++) {
		zassert_equal(post(only_get[i], HOST ORIGIN JSON, "{}"), 405);
		zassert_not_null(strstr(head, "Allow: GET\r\n"));
	}
	zassert_equal(get(DONE), 405);
	zassert_not_null(strstr(head, "Allow: POST\r\n"));
	(void)snprintf(text, sizeof(text), "PUT " FORM " HTTP/1.1\r\n" HOST "\r\n");
	zassert_equal(send_text(text), 405);
	zassert_equal(post("/api/v1/push", HOST ORIGIN JSON, "{}"), 404);
}

/* "Done" stops the setup network, so the answer must go out before. */
ZTEST(web_setup, test_the_end)
{
	wifi.info.state = W_DONE;
	zassert_equal(post(DONE, HOST ORIGIN JSON, "{}"), 200);
	zassert_mem_equal(request.answer.body, "{}", request.answer.len);
	zassert_equal(wifi.dones, 0U);
	zassert_not_null(strstr(head, "Connection: close\r\n"));
	zassert_not_null(request.answer.then);
	request.answer.then();
	zassert_equal(wifi.dones, 1U);
	wifi.info.state = W_SETUP;
	zassert_equal(post(DONE, HOST ORIGIN JSON, "{}"), 409);
	zassert_is_null(request.answer.then);
	zassert_equal(wifi.dones, 1U);
}

ZTEST_SUITE(web_setup, NULL, NULL, before, NULL, NULL);
