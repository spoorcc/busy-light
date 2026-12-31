/* SPDX-License-Identifier: Apache-2.0 */
/* The JSON of the connection to Jenkins, for the web interface and for the simulation panel
 * (SYS-037, SW-029; plan 38 section 4.6, plan 39 section 4.9). No socket here, so ztest runs it. */
#ifndef LUMNAL_JENKINS_API_H
#define LUMNAL_JENKINS_API_H

#include <stddef.h>
#include <stdint.h>

#include "cfg/cfg_service.h"
#include "net/text_out.h"
#include "poll/connection.h"
#include "poll/poll_thread.h"

#define JENKINS_API_BODY_MAX 4096U
#define JENKINS_API_JSON_MAX 1024U
#define JENKINS_API_BODY 100 /* the text is not the JSON that we expect */

/* {"url", "user", "token", "time", "cert"}: texts, cert is base64 of the DER form. "old": true
 * permits old encryption (SW-038). An absent one is empty or false. 0, -JENKINS_API_BODY, or a
 * negative enum connection_error for a wrong field. */
int jenkins_api_parse(const uint8_t *body, size_t len, struct connection *to);

/* The connection and the last result, as an object. It never has the token. */
void jenkins_api_info(struct text_out *t, const struct poll_info *info,
		      enum cfg_service_state store);

/* The name of a refusal: rc is that of jenkins_api_parse, poll_thread_set or poll_thread_remove. */
const char *jenkins_api_error(int rc);

/* The name of the state of an area. */
const char *jenkins_api_store(enum cfg_service_state store);

#endif /* LUMNAL_JENKINS_API_H */
