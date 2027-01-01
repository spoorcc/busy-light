/* SPDX-License-Identifier: Apache-2.0 */
/* See update_api.h. */
#include "update_api.h"

#include <errno.h>
#include <string.h>

#include <zephyr/app_version.h>
#include <zephyr/sys/util.h>

#include "update/update_job.h"

#define AT "at="
#define AT_DIGITS 7U
#define HASH_SHOWN 4U /* bytes */
#define HASH_TEXT ((2U * HASH_SHOWN) + 1U)

static const char *state_name(enum update_state state)
{
	static const char *const names[] = {[UPDATE_NONE] = "none",
					    [UPDATE_WAIT_LIGHT] = "light",
					    [UPDATE_RECEIVE] = "receive",
					    [UPDATE_CHECK] = "check",
					    [UPDATE_RESTART] = "restart"};

	return names[state];
}

static const char *result_name(uint8_t result)
{
	static const char *const names[] = {[RESULT_NONE] = "none",
					    [RESULT_TRIED] = "tried",
					    [RESULT_OK] = "ok",
					    [RESULT_BACK] = "back"};

	return (result < ARRAY_SIZE(names)) ? names[result] : "none";
}

static const char *error_name(int error)
{
	static const struct {
		int error;
		const char *name;
	} all[] = {{0, ""},
		   {-EFBIG, "size"},
		   {-ENOEXEC, "file"},
		   {-ENODEV, "product"},
		   {-ENXIO, "hardware"},
		   {-EPROTO, "older"},
		   {-EALREADY, "same"},
		   {-EBADMSG, "damaged"},
		   {-EACCES, "signature"},
		   {-EIO, "flash"},
		   {-ENOSPC, "store"},
		   {-ETIME, "light"},
		   {-ETIMEDOUT, "time"},
		   {-ECONNRESET, "session"},
		   {-ECANCELED, "cancelled"}};

	for (size_t i = 0U; i < ARRAY_SIZE(all); i++) {
		if (all[i].error == error) {
			return all[i].name;
		}
	}
	return "flash"; /* an error of the flash driver */
}

static void put_hash(struct text_out *t, const uint8_t hash[UPDATE_HASH_PART])
{
	char text[HASH_TEXT];

	(void)bin2hex(hash, HASH_SHOWN, text, sizeof(text));
	web_answer_member(t, "hash", text);
}

void update_api_info(struct text_out *t)
{
	struct update_info info;
	struct update_record last;
	uint8_t hash[UPDATE_HASH_PART];

	update_job_info(&info);
	update_job_last(&last);
	update_job_hash(hash);
	text_put(t, "{\"next\":");
	text_number(t, info.next);
	text_put(t, ",\"size\":");
	text_number(t, info.size);
	web_answer_member(t, "state", state_name(info.state));
	web_answer_member(t, "error", error_name(info.error));
	text_put(t, update_job_on_trial() ? ",\"confirmed\":false" : ",\"confirmed\":true");
	/* C5 of plan 40: everyone has the key of such a build */
	text_put(t, IS_ENABLED(CONFIG_LUMNAL_RELEASE) ? ",\"test\":false" : ",\"test\":true");
	text_put(t, ",\"running\":{\"version\":\"" APP_VERSION_STRING
		    "\",\"build\":\"" STRINGIFY(APP_BUILD_VERSION) "\"");
	put_hash(t, hash);
	text_put(t, "},\"last\":{\"reason\":");
	text_json(t, (last.reason == REASON_NOT_HEALTHY) ? "health" : "");
	web_answer_member(t, "result", result_name(last.result));
	put_hash(t, last.to);
	text_put(t, "}}");
}

bool update_api_at(const char *query, uint32_t *at)
{
	const char *digit = &query[strlen(AT)];
	uint32_t n = 0U;

	if (strncmp(query, AT, strlen(AT)) != 0) {
		return false;
	}
	*at = 0U;
	while ((digit[n] >= '0') && (digit[n] <= '9') && (n < AT_DIGITS)) {
		*at = (*at * 10U) + (uint32_t)(digit[n] - '0');
		n++;
	}
	return (n > 0U) && (digit[n] == '\0');
}

static int code_of(int rc, int good)
{
	switch (rc) {
	case 0:
		return good;
	case -EPERM:
		return 403;
	case -EBUSY:
	case -EINVAL:
		return 409; /* the page continues at "next" */
	case -EFBIG:
		return 413;
	case -ENOEXEC:
		return 400;
	default:
		return 500;
	}
}

int update_api_answer(struct http_answer *to, int rc, int good)
{
	struct update_info info;
	struct text_out t;

	update_job_info(&info);
	t = web_answer_begin();
	text_put(&t, "{\"next\":");
	text_number(&t, info.next);
	if ((rc != 0) && (rc != -EBUSY) && (rc != -EPERM) && (rc != -EINVAL)) {
		web_answer_member(&t, "error", error_name(rc));
	}
	text_put(&t, "}");
	return web_answer_give(&t, to, code_of(rc, good));
}
