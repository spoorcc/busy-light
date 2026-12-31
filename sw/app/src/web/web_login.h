/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The login of the web interface (SYS-016, SYS-039, SW-018, SW-031; ADR-0048; plan 39 section 4.6):
 * the sessions, the marks of the browsers and the count of wrong passwords. Pure C; web_hash has
 * the cryptography. One thread uses it. The cookies are untrusted.
 */
#ifndef LUMNAL_WEB_LOGIN_H
#define LUMNAL_WEB_LOGIN_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "web_hash.h"

#define WEB_SESSIONS 2U
#define WEB_MARKS 4U
#define WEB_WRONG_MAX 5U
#define WEB_WAIT_MS 60000
#define WEB_IDLE_MS (15LL * 60 * 1000)	   /* without a request of the user */
#define WEB_SESSION_MS (8LL * 3600 * 1000) /* in all cases */
#define WEB_ID_LEN 16U
#define WEB_ID_TEXT ((2U * WEB_ID_LEN) + 1U)
#define WEB_MARK_RECORD (WEB_MARK_ID + WEB_MARK_MAC)
#define WEB_MARK_TEXT ((2U * WEB_MARK_RECORD) + 1U)

struct web_session {
	bool used;
	uint8_t id[WEB_ID_LEN];
	uint8_t csrf[WEB_ID_LEN];
	uint8_t mark[WEB_MARK_ID];
	int64_t made_ms;
	int64_t seen_ms;
};

struct web_count {
	bool used; /* only for a mark */
	uint8_t mark[WEB_MARK_ID];
	uint8_t wrong;
	int64_t last_ms;
	int64_t until_ms; /* refused before this time */
};

struct web_login {
	struct web_session sessions[WEB_SESSIONS];
	struct web_count marks[WEB_MARKS];
	struct web_count others; /* all that have no valid mark */
	struct web_password password;
	bool has_password;
	uint8_t mark_key[WEB_MARK_KEY];
};

/* What login and web_login_check need. */
struct web_try {
	const char *password;
	const char *cookies; /* the header, or an empty text */
	int64_t now_ms;
};

enum login_result {
	LOGIN_OK,
	LOGIN_WRONG,
	LOGIN_WAIT, /* refused without a look at the password */
	LOGIN_FAULT /* no random numbers */
};

struct web_cookies {
	char session[WEB_ID_TEXT];
	char mark[WEB_MARK_TEXT];
};

/* *gone: called just before a session ends in any way, with its number. NULL: nothing. */
void web_login_on_end(void (*gone)(const uint8_t id[WEB_ID_LEN]));

/* Ends all sessions and counts. NULL: there is no password, and each login is wrong. */
void web_login_init(struct web_login *w, const struct web_password *password,
		    const uint8_t mark_key[WEB_MARK_KEY]);

/* *wait_s: the time until the next try, 0: none. The fifth wrong one gives it also. */
enum login_result web_login_try(struct web_login *w, const struct web_try *t,
				struct web_cookies *to, uint32_t *wait_s);

/* The password again, in a session; the count is that of its mark. */
enum login_result web_login_again(struct web_login *w, const struct web_session *s,
				  const struct web_try *t, uint32_t *wait_s);

/* The session of a request, or NULL. automatic: the page sent it, so the time of the user stays.
 * Valid until the next call of a function with *w. */
struct web_session *web_login_find(struct web_login *w, const char *cookies, bool automatic,
				   int64_t now_ms);

/* The token of the session that each change needs. */
bool web_login_csrf_ok(const struct web_session *s, const char *text);
void web_login_csrf(const struct web_session *s, char to[WEB_ID_TEXT]);

void web_login_end(struct web_session *s);

#endif /* LUMNAL_WEB_LOGIN_H */
