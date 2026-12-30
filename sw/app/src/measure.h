/* SPDX-License-Identifier: Apache-2.0 */
#ifndef MEASURE_H
#define MEASURE_H

#include <stddef.h>

/* The memory at the worst moment since the start (SW-002, RISK-072). TLS has its own heap. */
struct measure {
	size_t system_size;
	size_t system_lowest;
	size_t tls_size;
	size_t tls_lowest;
};

void measure_read(struct measure *to);

/* Network packets that are free now, with CONFIG_NET_ARP only. A leak makes the device silent. */
struct measure_net {
	unsigned int rx_free;
	unsigned int tx_free;
};

void measure_net_read(struct measure_net *to);

#endif
