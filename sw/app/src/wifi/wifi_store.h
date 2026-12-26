/* SPDX-License-Identifier: Apache-2.0 */
/*
 * What the setup stores (SW-030, SW-031, SYS-019; plan 39 sections 4.2 and 5.2): the network, the
 * hash of the web password and the key of the marks, in the settings. All of them or none.
 */
#ifndef LUMNAL_WIFI_STORE_H
#define LUMNAL_WIFI_STORE_H

#include "web/web_hash.h"
#include "wifi_plan.h"
#include "wifi_record.h"

#define WIFI_MARK_KEY 32U

struct wifi_setup {
	struct wifi_login login;
	struct web_password password;
	uint8_t mark_key[WIFI_MARK_KEY];
};

/* What the settings have. *to gets the network, also when there is no web password. */
enum wifi_start wifi_store_load(struct wifi_login *to);

/* A new hash and a new key; slow. 0 or -EIO. */
int wifi_store_prepare(struct wifi_setup *s, const char *web_password);

/* The errors are those of cfg_service_set; -EINVAL also for a login that is not good. */
int wifi_store_save_setup(const struct wifi_setup *s);
int wifi_store_save_network(const struct wifi_login *l);

/* After "not saved", so that a later save cannot write what was refused. */
void wifi_store_remove(void);

#endif /* LUMNAL_WIFI_STORE_H */
