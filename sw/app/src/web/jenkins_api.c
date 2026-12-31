/* SPDX-License-Identifier: Apache-2.0 */
/* See jenkins_api.h. */
#include "jenkins_api.h"

#include <errno.h>
#include <string.h>

#include <zephyr/sys/base64.h>
#include <zephyr/sys/util.h>

#include "web_json.h"

int jenkins_api_parse(const uint8_t *body, size_t len, struct connection *to)
{
	static const int errors[] = {-CONNECTION_URL,  -CONNECTION_USER, -CONNECTION_TOKEN,
				     -CONNECTION_TIME, -CONNECTION_CERT, -JENKINS_API_BODY};
	struct web_raw cert = {0};
	const struct web_field fields[] = {
	    {.name = "url", .text = to->url, .cap = sizeof(to->url), .optional = true},
	    {.name = "user", .text = to->user, .cap = sizeof(to->user), .optional = true},
	    {.name = "token", .text = to->token, .cap = sizeof(to->token), .optional = true},
	    {.name = "time",
	     .text = to->time_server,
	     .cap = sizeof(to->time_server),
	     .optional = true},
	    {.name = "cert", .raw = &cert, .optional = true},
	    {.name = "old", .flag = &to->old, .optional = true}};
	const char *wrong;
	uint32_t given;
	size_t n = 0U;

	BUILD_ASSERT(ARRAY_SIZE(errors) == ARRAY_SIZE(fields));
	(void)memset(to, 0, sizeof(*to));
	wrong = web_json_read(body, len, fields, ARRAY_SIZE(fields), &given);
	if (wrong != NULL) {
		for (size_t i = 0U; i < ARRAY_SIZE(fields); i++) {
			if (wrong == fields[i].name) {
				return errors[i];
			}
		}
		return -JENKINS_API_BODY;
	}
	if (cert.len > 0U) {
		if ((base64_decode(to->cert, sizeof(to->cert), &n, cert.at, cert.len) != 0) ||
		    (n == 0U)) {
			return -CONNECTION_CERT;
		}
		to->cert_len = (uint16_t)n;
	}
	return 0;
}

static const char *const reasons[] = {
    [POLL_NEVER] = "never",
    [POLL_OK] = "ok",
    [POLL_TIME] = "time",
    [POLL_NAME] = "name",
    [POLL_ADDRESS] = "address",
    [POLL_CONNECT] = "connect",
    [POLL_AUTHORITY] = "authority",
    [POLL_CERT_NAME] = "cert_name",
    [POLL_CERT_DATE] = "cert_date",
    [POLL_WEAK] = "weak",
    [POLL_OLD] = "old",
    [POLL_TLS] = "tls",
    [POLL_LOGIN] = "login",
    [POLL_PERMISSION] = "permission",
    [POLL_NOT_FOUND] = "not_found",
    [POLL_REDIRECT] = "redirect",
    [POLL_HTTP] = "http",
    [POLL_NOT_A_JOB] = "not_a_job",
    [POLL_ANSWER] = "answer",
    [POLL_TIMEOUT] = "timeout",
};
static const char *const stores[] = {
    [CFG_SAVED] = "saved",     [CFG_PENDING] = "pending", [CFG_FAILED] = "failed",
    [CFG_FULL] = "full",       [CFG_WIPED] = "wiped",	  [CFG_LOCKED] = "locked",
    [CFG_UNCLEAN] = "unclean",
};

const char *jenkins_api_store(enum cfg_service_state store) { return stores[store]; }

static void member(struct text_out *t, const char *name, const char *value)
{
	text_put(t, name);
	text_json(t, value);
}

void jenkins_api_info(struct text_out *t, const struct poll_info *info,
		      enum cfg_service_state store)
{
	member(t, "{\"url\":", info->url);
	member(t, ",\"user\":", info->user);
	text_put(t, info->token ? ",\"token\":true" : ",\"token\":false");
	text_put(t, info->old ? ",\"old\":true" : ",\"old\":false");
	member(t, ",\"time\":", info->time_server);
	member(t, ",\"cert\":{\"name\":", info->cert.name);
	member(t, ",\"until\":", info->cert.until);
	member(t, "},\"reason\":", reasons[info->reason]);
	text_put(t, ",\"http\":");
	text_number(t, info->http);
	member(t, ",\"state\":", info->state);
	text_put(t, ",\"age_s\":");
	text_number(t, info->age_ms / 1000U);
	text_put(t, ",\"tries_left\":");
	text_number(t, info->tries_left);
	member(t, ",\"store\":", stores[store]);
	text_put(t, "}");
}

const char *jenkins_api_error(int rc)
{
	switch (-rc) {
	case CONNECTION_URL:
		return "url";
	case CONNECTION_USER:
		return "user";
	case CONNECTION_TOKEN:
		return "token";
	case CONNECTION_CERT:
		return "cert";
	case CONNECTION_TIME:
		return "time";
	case CONNECTION_TOKEN_AGAIN:
		return "token_again";
	case CONNECTION_CERT_TEXT:
		return "cert_text";
	case CONNECTION_FULL:
		return "full";
	case CONNECTION_WIPED:
		return "wiped";
	case CONNECTION_LOCKED:
	case EROFS: /* of poll_thread_remove */
		return "locked";
	default:
		return "body";
	}
}
