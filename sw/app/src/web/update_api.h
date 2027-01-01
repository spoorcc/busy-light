/* SPDX-License-Identifier: Apache-2.0 */
/* The JSON and the answers of a firmware update, for the web interface (SYS-029, SW-040, SW-043;
 * plan 40 section 4.3). The page web/web.js has a text for each name. Only the server thread. */
#ifndef LUMNAL_UPDATE_API_H
#define LUMNAL_UPDATE_API_H

#include <stdbool.h>
#include <stdint.h>

#include "net/text_out.h"
#include "web_answer.h"

/* The upload, the firmware that runs and the result of the last update, as an object. */
void update_api_info(struct text_out *t);

/* The position in the query of a piece: at=N with 1 to 7 digits and nothing more. */
bool update_api_at(const char *query, uint32_t *at);

/* The answer to a request. rc is that of update_job; good: the code for 0. */
int update_api_answer(struct http_answer *to, int rc, int good);

#endif /* LUMNAL_UPDATE_API_H */
