/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The requests of the web interface in the network of the user (SYS-014 to SYS-016, SW-018, SW-031,
 * SW-036; ADR-0048; plan 39 section 4.9). Each one but the page and the login needs a session, and
 * each change also the token of the session and the origin of the page. Only the thread of
 * net_server.
 */
#ifndef LUMNAL_WEB_API_H
#define LUMNAL_WEB_API_H

#include "net/http_request.h"

#define WEB_API_BODY_MAX 4096U

/* An http_route for the mode NET_LAN, also for the push messages. */
const struct http_handler *web_api_route(const struct http_head *h);

#endif /* LUMNAL_WEB_API_H */
