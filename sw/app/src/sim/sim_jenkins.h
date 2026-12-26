/* SPDX-License-Identifier: Apache-2.0 */
/* The JSON of /jenkins on the simulation panel (SYS-037; plan 38 section 4.6). No socket here, so
 * ztest runs it. */
#ifndef LUMNAL_SIM_JENKINS_H
#define LUMNAL_SIM_JENKINS_H

#include <stddef.h>
#include <stdint.h>

#include "cfg/cfg_service.h"
#include "poll/connection.h"
#include "poll/poll_thread.h"

#define SIM_JENKINS_BODY_MAX 4096U
#define SIM_JENKINS_JSON_MAX 1024U
#define SIM_JENKINS_BODY 100 /* the text is not the JSON that we expect */

/* {"url", "user", "token", "time", "cert"}: texts, cert is base64 of the DER form. An absent one is
 * empty. Changes the text, which needs room for len + 1 characters. 0, -SIM_JENKINS_BODY, or a
 * negative enum connection_error for a text that is too long. */
int sim_jenkins_parse(char *json, size_t len, struct connection *to);

/* The answer of GET /jenkins; it never has the token. The length, or -ENOMEM. */
int sim_jenkins_json(char *buf, size_t len, const struct poll_info *info,
		     enum cfg_service_state store);

/* The answer to a refusal, {"error":"token_again"}: rc is that of sim_jenkins_parse, of
 * poll_thread_set or of poll_thread_remove. The length, or -ENOMEM. */
int sim_jenkins_error_json(char *buf, size_t len, int rc);

#endif /* LUMNAL_SIM_JENKINS_H */
