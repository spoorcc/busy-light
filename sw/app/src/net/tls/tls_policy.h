/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The mechanisms of TLS that the device accepts (SW-038, ADR-0051). The library has no option to
 * require Extended Master Secret with TLS 1.2, so tls_policy.c looks at the step that makes the
 * keys. That is before the first data of the user.
 */
#ifndef LUMNAL_TLS_POLICY_H
#define LUMNAL_TLS_POLICY_H

#include <stdbool.h>

#define TLS_POLICY_RSA_BITS 3000U     /* the shortest RSA key */
#define TLS_POLICY_RSA_OLD_BITS 2048U /* the same, with the permission of the user */

/* Before each handshake of the poll, which is the only client: true permits TLS 1.2 without
 * Extended Master Secret. It has no effect on the server of the device. */
void tls_policy_client(bool permit_old);

/* The last handshake of the client stopped because it had no Extended Master Secret. */
bool tls_policy_client_refused(void);

#endif /* LUMNAL_TLS_POLICY_H */
