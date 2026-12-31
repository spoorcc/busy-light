/* SPDX-License-Identifier: Apache-2.0 */
/* The result of one poll of Jenkins (SW-028; plan 38 section 4.2). The order is that of the steps.
 */
#ifndef LUMNAL_POLL_REASON_H
#define LUMNAL_POLL_REASON_H

enum poll_reason {
	POLL_NEVER, /* no poll yet */
	POLL_OK,
	POLL_TIME,
	POLL_NAME,
	POLL_ADDRESS,
	POLL_CONNECT,
	POLL_AUTHORITY,
	POLL_CERT_NAME,
	POLL_CERT_DATE,
	POLL_WEAK, /* an RSA key that is never permitted */
	POLL_OLD,  /* refused, but the user can permit it (SW-038) */
	POLL_TLS,
	POLL_LOGIN,
	POLL_PERMISSION,
	POLL_NOT_FOUND,
	POLL_REDIRECT,
	POLL_HTTP,
	POLL_NOT_A_JOB,
	POLL_ANSWER,
	POLL_TIMEOUT,
	POLL_ABANDONED /* the connection changed before the login: not a failure */
};

#endif /* LUMNAL_POLL_REASON_H */
