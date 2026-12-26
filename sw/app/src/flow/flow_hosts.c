/* SPDX-License-Identifier: Apache-2.0 */
/* Host rules of a flow, see flow_hosts.h (SW-014). */
#include "flow_hosts.h"

#include <errno.h>
#include <string.h>

#define LABEL_MAX 63U
#define PORT_MAX 65535U
#define PORT_HTTP 80U
#define PORT_HTTPS 443U

static bool is_digit(char c) { return (c >= '0') && (c <= '9'); }

static bool is_alnum(char c) { return is_digit(c) || ((c >= 'a') && (c <= 'z')); }

static char lower(char c)
{
	static const char az[] = "abcdefghijklmnopqrstuvwxyz";

	if ((c >= 'A') && (c <= 'Z')) {
		return az[c - 'A'];
	}
	return c;
}

/* Digits up to the end of the text. */
static int parse_port(const char *text, uint16_t *port)
{
	uint32_t v = 0U;
	size_t i = 0U;

	while (is_digit(text[i]) && (v <= PORT_MAX)) {
		v = (v * 10U) + (uint32_t)(text[i] - '0');
		i++;
	}
	if ((i == 0U) || (text[i] != '\0') || (v == 0U) || (v > PORT_MAX)) {
		return -EINVAL;
	}
	*port = (uint16_t)v;
	return 0;
}

/* A name of labels [a-z0-9-], each 1 to 63 long, that do not start or end with '-'. */
static bool is_name(const char *host)
{
	size_t label = 0U;
	size_t i = 0U;

	do {
		char c = host[i];

		if ((c == '.') || (c == '\0')) {
			if ((label == 0U) || (label > LABEL_MAX) || (host[i - 1U] == '-')) {
				return false;
			}
			label = 0U;
		} else if (is_alnum(c) || ((c == '-') && (label > 0U))) {
			label++;
		} else {
			return false;
		}
	} while (host[i++] != '\0');
	return true;
}

/* A browser reads a host as an IPv4 address when its last label is a number, also "0x7f". */
static bool ends_in_number(const char *host)
{
	const char *dot = strrchr(host, '.');
	const char *last = (dot != NULL) ? &dot[1] : host;
	size_t i = 0U;

	if ((last[0] == '0') && (last[1] == 'x')) {
		return true;
	}
	while (is_digit(last[i])) {
		i++;
	}
	return last[i] == '\0';
}

bool flow_host_ipv4(const char *host_norm, uint32_t *addr)
{
	const char *p = host_norm;
	uint32_t out = 0U;

	for (int part = 0; part < 4; part++) {
		uint32_t v = 0U;
		size_t n = 0U;

		while (is_digit(p[n]) && (n < 3U)) {
			v = (v * 10U) + (uint32_t)(p[n] - '0');
			n++;
		}
		if ((n == 0U) || (v > 255U) || ((n > 1U) && (p[0] == '0')) ||
		    (p[n] != ((part < 3) ? '.' : '\0'))) {
			return false;
		}
		out = (out << 8) | v;
		p = &p[n + 1U];
	}
	*addr = out;
	return true;
}

int flow_host_normalise(const char *authority, uint16_t default_port, char *host_out, size_t cap,
			uint16_t *port_out)
{
	const char *colon = strchr(authority, ':');
	size_t len = (colon != NULL) ? (size_t)(colon - authority) : strlen(authority);
	uint16_t port = default_port;
	uint32_t addr;

	if ((colon != NULL) && (parse_port(&colon[1], &port) != 0)) {
		return -EINVAL;
	}
	if ((len > 0U) && (authority[len - 1U] == '.')) {
		len--;
	}
	if ((len == 0U) || (len > FLOW_HOST_MAX) || (len >= cap)) {
		return -EINVAL;
	}
	for (size_t i = 0U; i < len; i++) {
		host_out[i] = lower(authority[i]);
	}
	host_out[len] = '\0';
	/* '@', '[' and '%' are not in the characters of a name */
	if (!is_name(host_out) || (ends_in_number(host_out) && !flow_host_ipv4(host_out, &addr))) {
		return -EINVAL;
	}
	*port_out = port;
	return 0;
}

int flow_url_split(const char *url, bool *https, char *host_out, size_t cap, uint16_t *port_out,
		   size_t *path)
{
	char authority[FLOW_HOST_MAX + 8U] = {0}; /* host, a dot, a colon, 5 digits, NUL */
	size_t start;
	size_t len;

	if (strncmp(url, "https://", 8U) == 0) {
		*https = true;
		start = 8U;
	} else if (strncmp(url, "http://", 7U) == 0) {
		*https = false;
		start = 7U;
	} else {
		return -EINVAL;
	}
	len = strcspn(&url[start], "/?#");
	if (len >= sizeof(authority)) {
		return -EINVAL;
	}
	for (size_t i = 0U; i < len; i++) {
		authority[i] = url[start + i];
	}
	authority[len] = '\0';
	*path = start + len;
	return flow_host_normalise(authority, *https ? PORT_HTTPS : PORT_HTTP, host_out, cap,
				   port_out);
}

bool flow_ipv4_refused(uint32_t addr, const struct flow_host_ctx *self)
{
	uint32_t net8 = addr >> 24;

	return (net8 == 0U) ||		    /* this network, 0.0.0.0/8 */
	       (net8 == 127U) ||	    /* loopback */
	       ((addr >> 16) == 0xA9FEU) || /* link-local, 169.254.0.0/16 */
	       (net8 >= 224U) ||	    /* multicast, reserved and broadcast */
	       ((self->own_ipv4 != 0U) && (addr == self->own_ipv4));
}

static bool ends_with(const char *text, const char *end)
{
	size_t n = strlen(text);
	size_t m = strlen(end);

	return (n >= m) && (strcmp(&text[n - m], end) == 0);
}

bool flow_host_refused(const char *host_norm, const struct flow_host_ctx *self)
{
	uint32_t addr;

	if (flow_host_ipv4(host_norm, &addr)) {
		return flow_ipv4_refused(addr, self);
	}
	if ((strcmp(host_norm, "localhost") == 0) || ends_with(host_norm, ".localhost")) {
		return true;
	}
	for (size_t i = 0U; i < FLOW_OWN_NAMES; i++) {
		if ((self->own_names[i] != NULL) && (strcmp(self->own_names[i], host_norm) == 0)) {
			return true;
		}
	}
	return false;
}

bool flow_host_allowed(const struct flow_host_entry *list, size_t n, const char *host_norm,
		       uint16_t port)
{
	for (size_t i = 0U; i < n; i++) {
		if ((list[i].port == port) && (strcmp(list[i].host, host_norm) == 0)) {
			return true;
		}
	}
	return false;
}
