/* SPDX-License-Identifier: Apache-2.0 */
/* See web_login.h. Each comparison of a secret reads all bytes. */
#include "web_login.h"

#include <string.h>

#include "flow/flow_types.h"

#define PREFIX "__Host-"
#define PREFIX_LEN 7U

/* ---- texts ---- */

static void to_hex(char *to, const uint8_t *from, size_t n)
{
	static const char digits[] = "0123456789abcdef";

	for (size_t i = 0U; i < n; i++) {
		to[2U * i] = digits[from[i] >> 4U];
		to[(2U * i) + 1U] = digits[from[i] & 15U];
	}
	to[2U * n] = '\0';
}

/* The number of the digit, or 16. */
static uint8_t digit(char c)
{
	if ((c >= '0') && (c <= '9')) {
		return (uint8_t)(c - '0');
	}
	return ((c >= 'a') && (c <= 'f')) ? (uint8_t)((c - 'a') + 10) : 16U;
}

/* Exactly n bytes, then the end or a semicolon. */
static bool from_hex(uint8_t *to, const char *text, size_t n)
{
	for (size_t i = 0U; i < n; i++) {
		uint8_t high = digit(text[2U * i]);
		uint8_t low = (high < 16U) ? digit(text[(2U * i) + 1U]) : 16U;

		if (low == 16U) {
			return false;
		}
		to[i] = (uint8_t)((high << 4U) | low);
	}
	return (text[2U * n] == '\0') || (text[2U * n] == ';');
}

/* The cookie __Host-<name> as n bytes. */
static bool take_cookie(const char *cookies, char name, uint8_t *to, size_t n)
{
	const char *at = cookies;

	while (at != NULL) {
		at = &at[strspn(at, "; ")];
		if ((strncmp(at, PREFIX, PREFIX_LEN) == 0) && (at[PREFIX_LEN] == name) &&
		    (at[PREFIX_LEN + 1U] == '=')) {
			return from_hex(to, &at[PREFIX_LEN + 2U], n);
		}
		at = strchr(at, ';');
	}
	return false;
}

static bool same(const uint8_t *a, const uint8_t *b, size_t n)
{
	uint32_t wrong = 0U;

	for (size_t i = 0U; i < n; i++) {
		wrong |= (uint32_t)a[i] ^ b[i];
	}
	return wrong == 0U;
}

/* ---- marks and counts ---- */

/* The number of a mark that this device made with its key of now. */
static bool take_mark(const struct web_login *w, const char *cookies, uint8_t id[WEB_MARK_ID])
{
	uint8_t mark[WEB_MARK_RECORD];
	uint8_t mac[WEB_MARK_MAC];

	if (!take_cookie(cookies, 'm', mark, sizeof(mark)) ||
	    (web_hash_mark(w->mark_key, mark, mac) != 0) ||
	    !same(&mark[WEB_MARK_ID], mac, sizeof(mac))) {
		return false;
	}
	flow_copy(id, WEB_MARK_ID, mark);
	return true;
}

/* The count of a mark. A mark that is not in the table takes the place of the oldest one. */
static struct web_count *count_of(struct web_login *w, const uint8_t id[WEB_MARK_ID],
				  int64_t now_ms)
{
	struct web_count *c = &w->marks[0];

	for (size_t i = 0U; i < WEB_MARKS; i++) {
		if (w->marks[i].used && same(w->marks[i].mark, id, WEB_MARK_ID)) {
			w->marks[i].last_ms = now_ms;
			return &w->marks[i];
		}
		if (!w->marks[i].used || (c->used && (w->marks[i].last_ms < c->last_ms))) {
			c = &w->marks[i];
		}
	}
	*c = (struct web_count){.used = true, .last_ms = now_ms};
	flow_copy(c->mark, WEB_MARK_ID, id);
	return c;
}

static enum login_result check(const struct web_login *w, struct web_count *c,
			       const struct web_try *t, uint32_t *wait_s)
{
	*wait_s = 0U;
	if (t->now_ms < c->until_ms) {
		*wait_s = (uint32_t)(((c->until_ms - t->now_ms) + 999) / 1000);
		return LOGIN_WAIT;
	}
	if (w->has_password && web_hash_same(t->password, &w->password)) {
		c->wrong = 0U;
		return LOGIN_OK;
	}
	c->wrong++;
	if (c->wrong >= WEB_WRONG_MAX) {
		c->wrong = 0U;
		c->until_ms = t->now_ms + WEB_WAIT_MS;
		*wait_s = WEB_WAIT_MS / 1000;
	}
	return LOGIN_WRONG;
}

/* ---- sessions ---- */

static void (*on_end)(const uint8_t id[WEB_ID_LEN]);

void web_login_on_end(void (*gone)(const uint8_t id[WEB_ID_LEN])) { on_end = gone; }

void web_login_end(struct web_session *s)
{
	if (s->used && (on_end != NULL)) {
		on_end(s->id);
	}
	*s = (struct web_session){0};
}

static bool is_over(const struct web_session *s, int64_t now_ms)
{
	return ((now_ms - s->seen_ms) >= WEB_IDLE_MS) || ((now_ms - s->made_ms) >= WEB_SESSION_MS);
}

/* A free place, or that of the oldest session. */
static struct web_session *place(struct web_login *w, int64_t now_ms)
{
	struct web_session *oldest = &w->sessions[0];

	for (size_t i = 0U; i < WEB_SESSIONS; i++) {
		struct web_session *s = &w->sessions[i];

		if (!s->used || is_over(s, now_ms)) {
			return s;
		}
		oldest = (s->made_ms < oldest->made_ms) ? s : oldest;
	}
	return oldest;
}

/* ---- the interface ---- */

void web_login_init(struct web_login *w, const struct web_password *password,
		    const uint8_t mark_key[WEB_MARK_KEY])
{
	for (size_t i = 0U; i < WEB_SESSIONS; i++) {
		web_login_end(&w->sessions[i]);
	}
	*w = (struct web_login){.has_password = password != NULL};
	if (password != NULL) {
		w->password = *password;
		flow_copy(w->mark_key, WEB_MARK_KEY, mark_key);
	}
}

enum login_result web_login_try(struct web_login *w, const struct web_try *t,
				struct web_cookies *to, uint32_t *wait_s)
{
	struct web_session new = {.used = true, .made_ms = t->now_ms, .seen_ms = t->now_ms};
	struct web_session *s;
	uint8_t mark[WEB_MARK_RECORD];
	uint8_t id[WEB_MARK_ID];
	bool marked = w->has_password && take_mark(w, t->cookies, id);
	enum login_result r = check(w, marked ? count_of(w, id, t->now_ms) : &w->others, t, wait_s);

	if (r != LOGIN_OK) {
		return r;
	}
	if ((!marked && (web_hash_random(id, sizeof(id)) != 0)) ||
	    (web_hash_random(new.id, sizeof(new.id)) != 0) ||
	    (web_hash_random(new.csrf, sizeof(new.csrf)) != 0) ||
	    (web_hash_mark(w->mark_key, id, &mark[WEB_MARK_ID]) != 0)) {
		return LOGIN_FAULT;
	}
	(void)count_of(w, id, t->now_ms);
	flow_copy(mark, sizeof(id), id);
	flow_copy(new.mark, sizeof(id), id);
	s = place(w, t->now_ms);
	web_login_end(s);
	*s = new;
	to_hex(to->session, new.id, sizeof(new.id));
	to_hex(to->mark, mark, sizeof(mark));
	return LOGIN_OK;
}

enum login_result web_login_again(struct web_login *w, const struct web_session *s,
				  const struct web_try *t, uint32_t *wait_s)
{
	return check(w, count_of(w, s->mark, t->now_ms), t, wait_s);
}

struct web_session *web_login_find(struct web_login *w, const char *cookies, bool automatic,
				   int64_t now_ms)
{
	struct web_session *found = NULL;
	uint8_t id[WEB_ID_LEN];

	if (!take_cookie(cookies, 's', id, sizeof(id))) {
		return NULL;
	}
	for (size_t i = 0U; i < WEB_SESSIONS; i++) {
		struct web_session *s = &w->sessions[i];

		if (s->used && is_over(s, now_ms)) {
			web_login_end(s);
		}
		if (same(s->id, id, sizeof(id)) && s->used) {
			found = s;
		}
	}
	if ((found != NULL) && !automatic) {
		found->seen_ms = now_ms;
	}
	return found;
}

bool web_login_csrf_ok(const struct web_session *s, const char *text)
{
	uint8_t csrf[WEB_ID_LEN];

	return from_hex(csrf, text, sizeof(csrf)) && same(csrf, s->csrf, sizeof(csrf));
}

void web_login_csrf(const struct web_session *s, char to[WEB_ID_TEXT])
{
	to_hex(to, s->csrf, sizeof(s->csrf));
}
