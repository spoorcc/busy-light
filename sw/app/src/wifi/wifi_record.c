/* SPDX-License-Identifier: Apache-2.0 */
/* See wifi_record.h. The record: version, security, length and SSID, length and password. */
#include "wifi_record.h"

#include <errno.h>
#include <stdbool.h>

#include "flow/flow_types.h"

#define VERSION 1U
#define HEAD 3U /* bytes before the SSID */

/* The length of a text in a field; cap: it has no end. */
static size_t text_len(const char *text, size_t cap)
{
	size_t n = 0U;

	while ((n < cap) && (text[n] != '\0')) {
		n++;
	}
	return n;
}

static bool has_zero(const uint8_t *from, size_t len)
{
	for (size_t i = 0U; i < len; i++) {
		if (from[i] == 0U) {
			return true;
		}
	}
	return false;
}

enum wifi_form wifi_record_check(const struct wifi_login *l)
{
	size_t ssid = text_len(l->ssid, sizeof(l->ssid));
	size_t password = text_len(l->password, sizeof(l->password));

	if ((ssid == 0U) || (ssid > WIFI_SSID_MAX)) {
		return WF_SSID;
	}
	if (l->security == (uint8_t)WS_OPEN) {
		return (password == 0U) ? WF_GOOD : WF_PASSWORD;
	}
	if (l->security != (uint8_t)WS_PERSONAL) {
		return WF_SECURITY;
	}
	return ((password >= WIFI_PASSWORD_MIN) && (password <= WIFI_PASSWORD_MAX)) ? WF_GOOD
										    : WF_PASSWORD;
}

size_t wifi_record_encode(const struct wifi_login *l, uint8_t *to, size_t cap)
{
	size_t ssid = text_len(l->ssid, sizeof(l->ssid));
	size_t password = text_len(l->password, sizeof(l->password));
	size_t len = HEAD + ssid + 1U + password;

	if ((wifi_record_check(l) != WF_GOOD) || (len > cap)) {
		return 0U;
	}
	to[0] = VERSION;
	to[1] = l->security;
	to[2] = (uint8_t)ssid;
	flow_copy(&to[HEAD], ssid, l->ssid);
	to[HEAD + ssid] = (uint8_t)password;
	flow_copy(&to[HEAD + ssid + 1U], password, l->password);
	return len;
}

static bool lengths_ok(const uint8_t *from, size_t len)
{
	size_t ssid;
	size_t password;

	if ((len <= HEAD) || (from[0] != VERSION)) {
		return false;
	}
	ssid = from[2];
	if ((ssid > WIFI_SSID_MAX) || (len <= (HEAD + ssid))) {
		return false;
	}
	password = from[HEAD + ssid];
	return (password <= WIFI_PASSWORD_MAX) && (len == (HEAD + ssid + 1U + password)) &&
	       !has_zero(&from[HEAD], ssid) && !has_zero(&from[HEAD + ssid + 1U], password);
}

int wifi_record_decode(const uint8_t *from, size_t len, struct wifi_login *to)
{
	flow_clear(to, sizeof(*to));
	if (!lengths_ok(from, len)) {
		return -EINVAL;
	}
	to->security = from[1];
	flow_copy(to->ssid, from[2], &from[HEAD]);
	flow_copy(to->password, from[HEAD + from[2]], &from[HEAD + from[2] + 1U]);
	if (wifi_record_check(to) != WF_GOOD) {
		flow_clear(to, sizeof(*to));
		return -EINVAL;
	}
	return 0;
}
