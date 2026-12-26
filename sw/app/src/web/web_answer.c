/* SPDX-License-Identifier: Apache-2.0 */
/* See web_answer.h. */
#include "web_answer.h"

#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/net/net_ip.h>
#include <zephyr/net/socket.h>

#define JSON_TYPE "application/json"
#define ANSWER_MAX 3584U /* the state of the web interface with the longest texts */
#define NET_ROOM 48U	 /* the end of the list, and the last member */

static char answer[ANSWER_MAX];

struct text_out web_answer_begin(void)
{
	return (struct text_out){.to = answer, .cap = sizeof(answer), .len = 0U};
}

int web_answer_give(const struct text_out *t, struct http_answer *to, int code)
{
	if (!text_fits(t)) {
		return 500;
	}
	*to = (struct http_answer){.lines = WEB_ANSWER_COMMON,
				   .type = JSON_TYPE,
				   .body = (const uint8_t *)t->to,
				   .len = t->len,
				   .keep = true};
	return code;
}

int web_answer_page(const struct web_page *page, struct http_answer *to)
{
	*to = (struct http_answer){.lines = page->lines,
				   .type = "text/html; charset=utf-8",
				   .body = page->data,
				   .len = page->len,
				   .keep = true};
	return 200;
}

int web_answer_done(struct http_answer *to, int code)
{
	struct text_out t = web_answer_begin();

	text_put(&t, "{}");
	return web_answer_give(&t, to, code);
}

int web_answer_wrong(struct http_answer *to, const char *field)
{
	struct text_out t = web_answer_begin();

	text_put(&t, "{\"error\":");
	text_json(&t, field);
	text_put(&t, "}");
	return web_answer_give(&t, to, 400);
}

void web_answer_member(struct text_out *t, const char *name, const char *value)
{
	text_put(t, ",\"");
	text_put(t, name);
	text_put(t, "\":");
	text_json(t, value);
}

const char *web_answer_reason(enum wifi_reason reason)
{
	static const char *const names[] = {[WR_NONE] = "",
					    [WR_REFUSED] = "refused",
					    [WR_NOT_FOUND] = "not_found",
					    [WR_NO_ADDRESS] = "no_address",
					    [WR_TIMEOUT] = "timeout",
					    [WR_NOT_SAVED] = "not_saved"};

	return names[reason];
}

void web_answer_fingerprint(char to[WEB_FINGERPRINT_TEXT])
{
	static const char hex[] = "0123456789ABCDEF";
	const uint8_t *hash = identity_get()->cert_hash;

	for (size_t i = 0U; i < IDENTITY_HASH_LEN; i++) {
		to[i * 3U] = hex[hash[i] >> 4U];
		to[(i * 3U) + 1U] = hex[hash[i] & 15U];
		to[(i * 3U) + 2U] = ':';
	}
	to[WEB_FINGERPRINT_TEXT - 1U] = '\0';
}

void web_answer_address(uint32_t address, char to[16])
{
	to[0] = '\0';
	if (address != 0U) {
		(void)zsock_inet_ntop(NET_AF_INET, &address, to, 16U);
	}
}

const char *web_answer_check_network(const struct wifi_login *login)
{
	static const char *const fields[] = {[WF_GOOD] = NULL,
					     [WF_SSID] = "ssid",
					     [WF_PASSWORD] = "password",
					     [WF_SECURITY] = "open"};

	return fields[wifi_record_check(login)];
}

bool web_answer_is_json(const struct http_head *h)
{
	const size_t len = strlen(JSON_TYPE);

	return (strncmp(h->type, JSON_TYPE, len) == 0) &&
	       ((h->type[len] == '\0') || (h->type[len] == ';'));
}

static const char *security_name(uint8_t security)
{
	return (security == (uint8_t)WS_OPEN)	    ? "open"
	       : (security == (uint8_t)WS_PERSONAL) ? "personal"
						    : "unsupported";
}

/* The strongest come first, so the weakest go when the list is too long. A name that is no UTF-8
 * does not fit in a page. */
int web_answer_networks(void *user, const struct http_head *h, const uint8_t *body, size_t len,
			struct http_answer *to)
{
	static struct wifi_net nets[WIFI_NETS_MAX];
	struct text_out t = web_answer_begin();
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
		web_answer_member(&t, "security", security_name(nets[i].security));
		text_put(&t, "}");
		if ((t.len + NET_ROOM) >= t.cap) {
			t.len = good;
			t.to[good] = '\0';
			break;
		}
		between = ",";
	}
	text_put(&t, "]}");
	return web_answer_give(&t, to, 200);
}
