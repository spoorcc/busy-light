/* SPDX-License-Identifier: Apache-2.0 */
/* See sim_jenkins.h. */
#include "sim_jenkins.h"

#include <errno.h>
#include <stdio.h>
#include <string.h>

#include <zephyr/data/json.h>
#include <zephyr/sys/base64.h>
#include <zephyr/sys/util.h>

struct request {
	const char *url;
	const char *user;
	const char *token;
	const char *time;
	const char *cert;
};
static const struct json_obj_descr request_descr[] = {
    JSON_OBJ_DESCR_PRIM(struct request, url, JSON_TOK_STRING),
    JSON_OBJ_DESCR_PRIM(struct request, user, JSON_TOK_STRING),
    JSON_OBJ_DESCR_PRIM(struct request, token, JSON_TOK_STRING),
    JSON_OBJ_DESCR_PRIM(struct request, time, JSON_TOK_STRING),
    JSON_OBJ_DESCR_PRIM(struct request, cert, JSON_TOK_STRING),
};

/* error, or 0. An absent text is empty. */
static int copy(char *to, size_t cap, const char *from, int error)
{
	size_t n = (from != NULL) ? strlen(from) : 0U;

	if (n >= cap) {
		return error;
	}
	if (n > 0U) {
		(void)memcpy(to, from, n);
	}
	to[n] = '\0';
	return 0;
}

int sim_jenkins_parse(char *json, size_t len, struct connection *to)
{
	struct request req = {0};
	size_t n = 0U;
	int rc;

	(void)memset(to, 0, sizeof(*to));
	if (json_obj_parse(json, len, request_descr, ARRAY_SIZE(request_descr), &req) < 0) {
		return -SIM_JENKINS_BODY;
	}
	rc = copy(to->url, sizeof(to->url), req.url, -CONNECTION_URL);
	rc = (rc == 0) ? copy(to->user, sizeof(to->user), req.user, -CONNECTION_USER) : rc;
	rc = (rc == 0) ? copy(to->token, sizeof(to->token), req.token, -CONNECTION_TOKEN) : rc;
	rc = (rc == 0) ? copy(to->time_server, sizeof(to->time_server), req.time, -CONNECTION_TIME)
		       : rc;
	if ((rc == 0) && (req.cert != NULL) && (req.cert[0] != '\0')) {
		if ((base64_decode(to->cert, sizeof(to->cert), &n, (const uint8_t *)req.cert,
				   strlen(req.cert)) != 0) ||
		    (n == 0U)) {
			return -CONNECTION_CERT;
		}
		to->cert_len = (uint16_t)n;
	}
	return rc;
}

static const char *const reasons[] = {
    [POLL_NEVER] = "never",	    [POLL_OK] = "ok",
    [POLL_TIME] = "time",	    [POLL_NAME] = "name",
    [POLL_ADDRESS] = "address",	    [POLL_CONNECT] = "connect",
    [POLL_AUTHORITY] = "authority", [POLL_CERT_NAME] = "cert_name",
    [POLL_CERT_DATE] = "cert_date", [POLL_TLS] = "tls",
    [POLL_LOGIN] = "login",	    [POLL_PERMISSION] = "permission",
    [POLL_NOT_FOUND] = "not_found", [POLL_REDIRECT] = "redirect",
    [POLL_HTTP] = "http",	    [POLL_NOT_A_JOB] = "not_a_job",
    [POLL_ANSWER] = "answer",	    [POLL_TIMEOUT] = "timeout",
};
static const char *const stores[] = {
    [CFG_SAVED] = "saved",     [CFG_PENDING] = "pending", [CFG_FAILED] = "failed",
    [CFG_FULL] = "full",       [CFG_WIPED] = "wiped",	  [CFG_LOCKED] = "locked",
    [CFG_UNCLEAN] = "unclean",
};

/* No text of a connection or a certificate has a character that needs an escape (plan 38 section
 * 4.1). */
int sim_jenkins_json(char *buf, size_t len, const struct poll_info *info,
		     enum cfg_service_state store)
{
	int n =
	    snprintf(buf, len,
		     "{\"url\":\"%s\",\"user\":\"%s\",\"token\":%s,\"time\":\"%s\","
		     "\"cert\":{\"name\":\"%s\",\"until\":\"%s\"},\"reason\":\"%s\","
		     "\"http\":%u,\"state\":\"%s\",\"age_s\":%u,\"tries_left\":%u,"
		     "\"store\":\"%s\"}",
		     info->url, info->user, info->token ? "true" : "false", info->time_server,
		     info->cert.name, info->cert.until, reasons[info->reason],
		     (unsigned int)info->http, info->state, (unsigned int)(info->age_ms / 1000U),
		     (unsigned int)info->tries_left, stores[store]);

	return ((size_t)n < len) ? n : -ENOMEM;
}

static const char *error_name(int rc)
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

int sim_jenkins_error_json(char *buf, size_t len, int rc)
{
	int n = snprintf(buf, len, "{\"error\":\"%s\"}", error_name(rc));

	return ((size_t)n < len) ? n : -ENOMEM;
}
