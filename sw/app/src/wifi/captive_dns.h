/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The name server of the setup network (SYS-012, SW-030; plan 39 section 4.3): each name has the
 * address of the device, so that a phone opens the setup page. Pure C. The input is untrusted.
 */
#ifndef LUMNAL_CAPTIVE_DNS_H
#define LUMNAL_CAPTIVE_DNS_H

#include <stddef.h>
#include <stdint.h>

/* The longest question with its answer: header, name, type and class, one address. */
#define CAPTIVE_DNS_MAX (12U + 255U + 4U + 16U)

/*
 * Turns the question in `packet` into its answer. A question for an IPv4 address gets `address`
 * (network order), another question an answer without data. The length of the answer, 0: send
 * nothing. The buffer always has CAPTIVE_DNS_MAX bytes, because the answer is longer.
 */
size_t captive_dns_answer(uint32_t address, uint8_t packet[CAPTIVE_DNS_MAX], size_t len);

#endif /* LUMNAL_CAPTIVE_DNS_H */
