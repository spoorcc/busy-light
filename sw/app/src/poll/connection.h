/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The address, the login and the certificate of a Jenkins job (SW-029, SYS-030; plan 38 section
 * 4.1), and their form in the flash. Pure C. The input is untrusted.
 */
#ifndef LUMNAL_CONNECTION_H
#define LUMNAL_CONNECTION_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "flow/flow_hosts.h"

#define CONNECTION_URL_MAX 240U
#define CONNECTION_TEXT_MAX 64U /* user, token, time server */
#define CONNECTION_CERT_MAX 1480U
#define CONNECTION_HEAD 7U /* version, four lengths of one byte, one of two */
#define CONNECTION_RECORD_MAX                                                                      \
	(CONNECTION_HEAD + CONNECTION_URL_MAX + (3U * CONNECTION_TEXT_MAX) + CONNECTION_CERT_MAX)

struct connection {
	char url[CONNECTION_URL_MAX + 1U]; /* without '/' at the end */
	char host[FLOW_HOST_MAX + 1U];
	uint16_t port;
	uint16_t path; /* where the path starts in url */
	char user[CONNECTION_TEXT_MAX + 1U];
	char token[CONNECTION_TEXT_MAX + 1U];
	char time_server[CONNECTION_TEXT_MAX + 1U]; /* empty: that of the network */
	bool old; /* the user permits old encryption for this server (SW-038) */
	uint16_t cert_len;
	uint8_t cert[CONNECTION_CERT_MAX];
};

enum connection_error {
	CONNECTION_URL = 1,
	CONNECTION_USER,
	CONNECTION_TOKEN,
	CONNECTION_CERT,
	CONNECTION_TIME,
	CONNECTION_TOKEN_AGAIN, /* another server, user or certificate needs the token again */
	/* of the store */
	CONNECTION_CERT_TEXT, /* the certificate has the mark of the store, LMN1 */
	CONNECTION_FULL,
	CONNECTION_WIPED,
	CONNECTION_LOCKED
};

/* 0, or a negative enum connection_error. Removes each '/' at the end of url, and fills host, port
 * and path. It does not read the contents of the certificate (poll_cert.h). */
int connection_check(struct connection *c);

/*
 * For the fields that the user left empty, before connection_check: takes the certificate from old,
 * and the token only if host, port, user and certificate are those of old. User and token both
 * empty: no login. The permission for old encryption stays only for the host and port of old, so a
 * new server never starts with it. old: as connection_check leaves it; an empty url: there is no
 * old one. 0, -CONNECTION_URL or -CONNECTION_TOKEN_AGAIN.
 */
int connection_keep(struct connection *c, const struct connection *old);

/* c has passed connection_check. The length, at most CONNECTION_RECORD_MAX; 0: no room. */
size_t connection_encode(const struct connection *c, uint8_t *to, size_t cap);

/* 0, or -EBADMSG; then *c is empty. */
int connection_decode(struct connection *c, const uint8_t *from, size_t len);

#endif /* LUMNAL_CONNECTION_H */
