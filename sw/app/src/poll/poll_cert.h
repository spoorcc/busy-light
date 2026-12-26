/* SPDX-License-Identifier: Apache-2.0 */
/* The certificate of a connection (SYS-030, SYS-031; plan 38 sections 4.1 and 4.2). */
#ifndef LUMNAL_POLL_CERT_H
#define LUMNAL_POLL_CERT_H

#include <stddef.h>
#include <stdint.h>

#include "poll_reason.h"

#define POLL_CERT_NAME_MAX 64U

struct poll_cert_info {
	/* The common name, else the subject. Only space to '~', without '"' and '\\'; other
	 * characters become '?'. */
	char name[POLL_CERT_NAME_MAX + 1U];
	char until[11]; /* the last day: 2027-03-25 */
};

/* One X.509 certificate in DER form. It is an authority, or it signed itself. 0, or -EBADMSG. Any
 * thread. */
int poll_cert_check(const uint8_t *der, size_t len, struct poll_cert_info *to);

/* The reason for the flags that Mbed TLS gives for the certificate of a server. No flag: another
 * fault of TLS. */
enum poll_reason poll_cert_reason(uint32_t flags);

#endif /* LUMNAL_POLL_CERT_H */
