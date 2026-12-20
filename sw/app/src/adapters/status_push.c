/* SPDX-License-Identifier: Apache-2.0 */
/* Push handler, see status_push.h. Pure C. */
#include "adapters/status_push.h"

#include <errno.h>
#include <string.h>

#include "adapters/status_json.h"

#define MICRO_PER_UNIT 1000000LL
#define LEVEL_MAX 1000LL

static bool token_equal(const struct status_push *p, const char *token, size_t n)
{
	unsigned int diff = (n != p->token_len) ? 1U : 0U;

	/* compares every position of the stored token, so the time does not show where a guess differs */
	for (size_t i = 0U; i < STATUS_PUSH_TOKEN_MAX; i++) {
		unsigned char a = (i < p->token_len) ? (unsigned char)p->token[i] : 0U;
		unsigned char b = (i < n) ? (unsigned char)token[i] : 0U;

		diff |= (unsigned int)(a ^ b);
	}
	return diff == 0U;
}

static bool window_allows(struct status_push *p, uint32_t now_s)
{
	if (!p->window_open || ((uint32_t)(now_s - p->window_start_s) >= p->window_s)) {
		p->window_open = true;
		p->window_start_s = now_s;
		p->count = 0U;
	}
	if (p->count >= p->max_per_window) {
		return false;
	}
	p->count++;
	return true;
}

static bool state_from_text(const struct status_value *v, enum status_state *out)
{
	static const struct {
		const char *name;
		enum status_state state;
	} names[] = {
		{"running", STATUS_RUNNING},
		{"success", STATUS_SUCCESS},
		{"unstable", STATUS_UNSTABLE},
		{"failed", STATUS_FAILED},
		{"aborted", STATUS_ABORTED},
	};

	for (size_t i = 0U; i < (sizeof(names) / sizeof(names[0])); i++) {
		size_t n = strlen(names[i].name);

		if ((v->text_len == n) && (memcmp(v->text, names[i].name, n) == 0)) {
			*out = names[i].state;
			return true;
		}
	}
	return false;
}

int status_push_init(struct status_push *p, const char *token, uint32_t max_per_window, uint32_t window_s)
{
	size_t n;

	if ((p == NULL) || (token == NULL)) {
		return -EINVAL;
	}
	n = strlen(token);
	if ((n == 0U) || (n > STATUS_PUSH_TOKEN_MAX) || (max_per_window == 0U) || (window_s == 0U)) {
		return -EINVAL;
	}
	memset(p, 0, sizeof(*p));
	memcpy(p->token, token, n);
	p->token[n] = '\0';
	p->token_len = n;
	p->max_per_window = max_per_window;
	p->window_s = window_s;
	return 0;
}

int status_push_handle(struct status_push *p, uint32_t now_s, const char *token, size_t token_len,
		       const char *body, size_t body_len)
{
	struct status_value state_v;
	struct status_value level_v;
	int rc_s;
	int rc_l;
	enum status_state st = STATUS_RUNNING;

	if ((p == NULL) || (token == NULL) || (body == NULL)) {
		return STATUS_PUSH_BAD_REQUEST;
	}
	if (!window_allows(p, now_s)) {
		return STATUS_PUSH_RATE_LIMITED;
	}
	if (!token_equal(p, token, token_len)) {
		return STATUS_PUSH_UNAUTHORIZED;
	}
	if (body_len > STATUS_PUSH_MAX_BODY) {
		return STATUS_PUSH_TOO_LARGE;
	}

	rc_s = status_json_extract(body, body_len, "/state", &state_v);
	rc_l = status_json_extract(body, body_len, "/level", &level_v);
	if (((rc_s != 0) && (rc_s != -ENOENT)) || ((rc_l != 0) && (rc_l != -ENOENT))) {
		return STATUS_PUSH_BAD_REQUEST; /* syntax error, or a value outside the rules of the extractor */
	}
	if ((rc_s == 0) == (rc_l == 0)) {
		return STATUS_PUSH_BAD_REQUEST; /* neither field, or both */
	}

	if (rc_s == 0) {
		if ((state_v.type != STATUS_VALUE_TEXT) || !state_from_text(&state_v, &st)) {
			return STATUS_PUSH_BAD_REQUEST;
		}
		p->has_state = true;
		p->state = st;
		p->has_level = false;
		return STATUS_PUSH_OK;
	}

	if ((level_v.type != STATUS_VALUE_NUMBER) || ((level_v.micro % MICRO_PER_UNIT) != 0) ||
	    (level_v.micro < 0) || ((level_v.micro / MICRO_PER_UNIT) > LEVEL_MAX)) {
		return STATUS_PUSH_BAD_REQUEST;
	}
	p->has_level = true;
	p->level_permille = (uint16_t)(level_v.micro / MICRO_PER_UNIT);
	p->has_state = false;
	return STATUS_PUSH_OK;
}
