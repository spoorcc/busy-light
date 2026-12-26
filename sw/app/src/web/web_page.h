/* SPDX-License-Identifier: Apache-2.0 */
/* The pages of the device, made by scripts/web_page.py from sw/app/web/ (SW-034, SYS-016). */
#ifndef LUMNAL_WEB_PAGE_H
#define LUMNAL_WEB_PAGE_H

#include <stddef.h>
#include <stdint.h>

struct web_page {
	const char *lines; /* header lines: the compression and the security policy of this page */
	const uint8_t *data;
	size_t len;
};

extern const struct web_page web_page_setup;
extern const struct web_page web_page_web;

#endif /* LUMNAL_WEB_PAGE_H */
