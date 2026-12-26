/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The requests in the setup network (SYS-012, SYS-013, SW-030, SW-034; plan 39 section 4.9): the
 * setup page, its state, the list of networks and the form. There is no login: the passphrase of
 * the setup network protects it. Only the thread of net_server.
 */
#ifndef LUMNAL_WEB_SETUP_H
#define LUMNAL_WEB_SETUP_H

#include "net/http_request.h"

#define WEB_SETUP_BODY_MAX 512U

/* An http_route for the mode NET_SETUP. A GET for another name or path goes to the page, so that a
 * phone shows it. */
const struct http_handler *web_setup_route(const struct http_head *h);

#endif /* LUMNAL_WEB_SETUP_H */
