/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Host normalisation, refused addresses and the allow-list (plan 30 section 4.4; SW-014).
 * Pure C, no Zephyr include. Integers and bounded loops only; no heap.
 */
#include <errno.h>
#include <string.h>

#include "flow_hosts.h"

/* Longest authority accepted: host, one colon and five port digits. */
#define AUTH_MAX (FLOW_HOST_MAX + 6U)
#define LABEL_MAX 63U
#define PORT_DIGITS_MAX 5U
#define PORT_MAX 65535U
#define IPV4_PARTS 4U

static bool is_digit(char c)
{
	return (c >= '0') && (c <= '9');
}

static bool is_upper(char c)
{
	return (c >= 'A') && (c <= 'Z');
}

static bool is_alpha(char c)
{
	return ((c >= 'a') && (c <= 'z')) || is_upper(c);
}

static char to_lower(char c)
{
	char out = c;

	if (is_upper(c)) {
		out = (char)(c + ('a' - 'A'));
	}
	return out;
}

/* Canonical dotted decimal only: four parts, 1 to 3 digits, no leading zero, value 0 to 255. */
static bool parse_ipv4(const char *s, size_t len, uint32_t *out)
{
	uint32_t addr = 0U;
	size_t i = 0U;

	for (uint32_t part = 0U; part < IPV4_PARTS; part++) {
		uint32_t value = 0U;
		size_t digits = 0U;

		while ((i < len) && is_digit(s[i]) && (digits < 3U)) {
			value = (value * 10U) + (uint32_t)(s[i] - '0');
			digits++;
			i++;
		}
		if ((digits == 0U) || (value > 255U) || ((digits > 1U) && (s[i - digits] == '0'))) {
			return false;
		}
		addr = (addr << 8) | value;
		if (part < (IPV4_PARTS - 1U)) {
			if ((i >= len) || (s[i] != '.')) {
				return false;
			}
			i++;
		}
	}
	if (i != len) {
		return false;
	}
	*out = addr;
	return true;
}

/* True when every character is a digit or a dot (the name is written as an IPv4 literal). */
static bool numeric_name(const char *s, size_t len)
{
	for (size_t i = 0U; i < len; i++) {
		if (!is_digit(s[i]) && (s[i] != '.')) {
			return false;
		}
	}
	return true;
}

/* True when the last label (after the last dot) holds digits only. */
static bool last_label_numeric(const char *s, size_t len)
{
	size_t start = len;

	while ((start > 0U) && (s[start - 1U] != '.')) {
		start--;
	}
	for (size_t i = start; i < len; i++) {
		if (!is_digit(s[i])) {
			return false;
		}
	}
	return true;
}

/* Every label is non-empty, at most LABEL_MAX characters, and does not start or end with '-'. */
static bool labels_ok(const char *s, size_t len)
{
	size_t label_start = 0U;

	for (size_t i = 0U; i <= len; i++) {
		if ((i == len) || (s[i] == '.')) {
			size_t label_len = i - label_start;

			if ((label_len == 0U) || (label_len > LABEL_MAX)) {
				return false;
			}
			if ((s[label_start] == '-') || (s[i - 1U] == '-')) {
				return false;
			}
			label_start = i + 1U;
		}
	}
	return true;
}

/* Length of a NUL-terminated string, or max + 1 when there is no NUL within max bytes. */
static size_t bounded_len(const char *s, size_t max)
{
	size_t len = 0U;

	while ((len <= max) && (s[len] != '\0')) {
		len++;
	}
	return len;
}

/* True when the len characters of host equal the device's own name, without case, and the own
 * name ends there. The own name is read only up to its terminator. */
static bool equal_ci(const char *host, size_t len, const char *own)
{
	for (size_t i = 0U; i < len; i++) {
		if ((own[i] == '\0') || (to_lower(host[i]) != to_lower(own[i]))) {
			return false;
		}
	}
	return own[len] == '\0';
}

static bool is_localhost_name(const char *s, size_t len)
{
	static const char name[] = "localhost";
	const size_t n = sizeof(name) - 1U;

	if (len == n) {
		return memcmp(s, name, n) == 0;
	}
	/* "<label>.localhost" */
	return (len > (n + 1U)) && (s[len - n - 1U] == '.') && (memcmp(&s[len - n], name, n) == 0);
}

int flow_host_normalise(const char *authority, uint16_t default_port, char *host_out, size_t cap,
			uint16_t *port_out)
{
	char host[FLOW_HOST_MAX + 1U];
	size_t len;
	size_t host_len;
	uint32_t port = default_port;

	if ((authority == NULL) || (host_out == NULL) || (port_out == NULL)) {
		return -EINVAL;
	}
	len = bounded_len(authority, AUTH_MAX);
	if (len > AUTH_MAX) {
		return -EINVAL;
	}

	/* The host ends at the first colon. A colon inside the port is a non-digit and is refused below. */
	host_len = 0U;
	while ((host_len < len) && (authority[host_len] != ':')) {
		host_len++;
	}
	if (host_len == 0U) {
		return -EINVAL;
	}
	if (host_len < len) {
		uint32_t digits = 0U;

		port = 0U;
		for (size_t p = host_len + 1U; p < len; p++) {
			if (!is_digit(authority[p]) || (digits == PORT_DIGITS_MAX)) {
				return -EINVAL;
			}
			port = (port * 10U) + (uint32_t)(authority[p] - '0');
			digits++;
		}
		if (digits == 0U) {
			return -EINVAL;
		}
	}
	if ((port == 0U) || (port > PORT_MAX)) {
		return -EINVAL;
	}

	if (host_len > (FLOW_HOST_MAX + 1U)) {
		return -EINVAL;
	}
	for (size_t i = 0U; i < host_len; i++) {
		char c = authority[i];

		if (is_alpha(c)) {
			host[i] = to_lower(c);
		} else if (is_digit(c) || (c == '-') || (c == '.')) {
			host[i] = c;
		} else {
			/* Includes '@' (userinfo), '[' (IPv6), '/', '?', '#', '%' and non-ASCII bytes. */
			return -EINVAL;
		}
	}

	/* Remove exactly one trailing dot (host_len is at least 1 here). */
	if (host[host_len - 1U] == '.') {
		host_len--;
	}
	if ((host_len == 0U) || (host_len > FLOW_HOST_MAX)) {
		return -EINVAL;
	}
	if (!labels_ok(host, host_len)) {
		return -EINVAL;
	}
	if (numeric_name(host, host_len)) {
		uint32_t addr;

		if (!parse_ipv4(host, host_len, &addr)) {
			return -EINVAL;
		}
	} else if (last_label_numeric(host, host_len)) {
		/* A name whose top label is numeric is an IPv4 spelling we do not accept. */
		return -EINVAL;
	}

	if (cap <= host_len) {
		return -EINVAL;
	}
	for (size_t i = 0U; i < host_len; i++) {
		host_out[i] = host[i];
	}
	host_out[host_len] = '\0';
	*port_out = (uint16_t)port;
	return 0;
}

bool flow_host_refused_fixed(const char *host_norm)
{
	uint32_t addr = 0U;
	size_t len;

	if (host_norm == NULL) {
		return true;
	}
	len = bounded_len(host_norm, FLOW_HOST_MAX);
	if ((len == 0U) || (len > FLOW_HOST_MAX)) {
		return true;
	}
	if (parse_ipv4(host_norm, len, &addr)) {
		return ((addr >> 24) == 127U)            /* loopback 127.0.0.0/8 */
		       || ((addr >> 16) == 0xA9FEU)      /* link-local 169.254.0.0/16 */
		       || ((addr >> 28) == 0xEU)         /* multicast 224.0.0.0/4 */
		       || ((addr >> 24) == 0U)           /* this network 0.0.0.0/8 */
		       || (addr == 0xFFFFFFFFU);         /* limited broadcast */
	}
	if (numeric_name(host_norm, len)) {
		/* Not a canonical address: fail closed. */
		return true;
	}
	return is_localhost_name(host_norm, len);
}

bool flow_host_refused(const char *host_norm, const struct flow_host_ctx *self)
{
	uint32_t addr = 0U;
	size_t len;

	if (host_norm == NULL) {
		return true;
	}
	if (flow_host_refused_fixed(host_norm)) {
		return true;
	}
	/* The fixed check refuses a host longer than FLOW_HOST_MAX, so the string ends in time. */
	len = bounded_len(host_norm, FLOW_HOST_MAX);
	if (self == NULL) {
		return false;
	}
	for (size_t i = 0U; i < FLOW_OWN_NAMES_MAX; i++) {
		if ((self->own_names[i] != NULL) && equal_ci(host_norm, len, self->own_names[i])) {
			return true;
		}
	}
	return parse_ipv4(host_norm, len, &addr) && (addr == self->own_ipv4);
}

bool flow_host_allowed(const struct flow_host_entry *list, size_t n, const char *host_norm,
		       uint16_t port)
{
	if ((list == NULL) || (host_norm == NULL)) {
		return false;
	}
	for (size_t i = 0U; i < n; i++) {
		if ((list[i].port == port) && (strcmp(list[i].host, host_norm) == 0)) {
			return true;
		}
	}
	return false;
}
