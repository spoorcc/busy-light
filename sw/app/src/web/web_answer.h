/* SPDX-License-Identifier: Apache-2.0 */
/*
 * What the setup page and the web interface share (SW-034; plan 39 section 4.9): one buffer for the
 * JSON of an answer, the list of networks and the form of a network. Only the thread of net_server.
 */
#ifndef LUMNAL_WEB_ANSWER_H
#define LUMNAL_WEB_ANSWER_H

#include "net/http_request.h"
#include "net/identity.h"
#include "net/text_out.h"
#include "web_page.h"
#include "wifi/wifi_thread.h"

#define WEB_ANSWER_COMMON "X-Content-Type-Options: nosniff\r\nCache-Control: no-store\r\n"
#define WEB_FINGERPRINT_TEXT (IDENTITY_HASH_LEN * 3U)

/* An empty text in the buffer. The answer before it is no longer valid. */
struct text_out web_answer_begin(void);
/* The text as the body. The code, or 500: it did not fit. */
int web_answer_give(const struct text_out *t, struct http_answer *to, int code);
/* {} */
int web_answer_done(struct http_answer *to, int code);
/* 400 with {"error":"<field>"} */
int web_answer_wrong(struct http_answer *to, const char *field);

/* A page of the device, with its security policy. */
int web_answer_page(const struct web_page *page, struct http_answer *to);

/* ,"name":"value" */
void web_answer_member(struct text_out *t, const char *name, const char *value);

/* An http_handler body: the networks of the last scan. ?again=1 starts a new one. */
int web_answer_networks(void *user, const struct http_head *h, const uint8_t *body, size_t len,
			struct http_answer *to);

const char *web_answer_reason(enum wifi_reason reason);
/* As a browser shows it: AB:CD:... */
void web_answer_fingerprint(char to[WEB_FINGERPRINT_TEXT]);
/* The IPv4 address as text, empty for 0. */
void web_answer_address(uint32_t address, char to[16]);

/* NULL, or the field that is wrong. */
const char *web_answer_check_network(const struct wifi_login *login);

/* The type of the body is JSON. */
bool web_answer_is_json(const struct http_head *h);

#endif /* LUMNAL_WEB_ANSWER_H */
