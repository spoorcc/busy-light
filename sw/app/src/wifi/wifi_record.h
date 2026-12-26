/* SPDX-License-Identifier: Apache-2.0 */
/* The network of the user (SW-030, SYS-012; plan 39 section 5.2): the record in the settings, and
 * the check of a form. Pure C. The input is untrusted. */
#ifndef LUMNAL_WIFI_RECORD_H
#define LUMNAL_WIFI_RECORD_H

#include <stddef.h>
#include <stdint.h>

#define WIFI_SSID_MAX 32U
#define WIFI_PASSWORD_MIN 8U
#define WIFI_PASSWORD_MAX 63U
#define WIFI_RECORD_MAX (4U + WIFI_SSID_MAX + WIFI_PASSWORD_MAX)

enum wifi_security { WS_OPEN, WS_PERSONAL, WS_UNSUPPORTED };

struct wifi_login {
	char ssid[WIFI_SSID_MAX + 1U];
	char password[WIFI_PASSWORD_MAX + 1U];
	uint8_t security; /* enum wifi_security */
};

/* The field that is wrong. */
enum wifi_form { WF_GOOD, WF_SSID, WF_PASSWORD, WF_SECURITY };

enum wifi_form wifi_record_check(const struct wifi_login *l);

/* The length; 0: the login is not good or does not fit. */
size_t wifi_record_encode(const struct wifi_login *l, uint8_t *to, size_t cap);

/* 0 or -EINVAL; then *to is empty. */
int wifi_record_decode(const uint8_t *from, size_t len, struct wifi_login *to);

#endif /* LUMNAL_WIFI_RECORD_H */
