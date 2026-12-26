/* SPDX-License-Identifier: Apache-2.0 */
/* See wifi_store.h. */
#include "wifi_store.h"

#include <errno.h>

#include <mbedtls/platform_util.h>
#include <psa/crypto.h>
#include <zephyr/sys/util.h>

#include "cfg/cfg_service.h"

/* -ENOENT: absent. Another negative number: it is there and it is wrong. */
static int load_network(struct wifi_login *to)
{
	uint8_t raw[WIFI_RECORD_MAX];
	int n = cfg_service_get(CFG_SETTINGS, CFG_ID_WIFI, raw, sizeof(raw));

	*to = (struct wifi_login){0};
	n = (n < 0) ? n : wifi_record_decode(raw, (size_t)n, to);
	mbedtls_platform_zeroize(raw, sizeof(raw));
	return n;
}

static int check_password(void)
{
	uint8_t raw[WEB_HASH_RECORD];
	struct web_password p;
	int n = cfg_service_get(CFG_SETTINGS, CFG_ID_WEB_PASSWORD, raw, sizeof(raw));

	return (n < 0) ? n : web_hash_decode(raw, (size_t)n, &p);
}

enum wifi_start wifi_store_load(struct wifi_login *to)
{
	enum cfg_service_state state = cfg_service_state(CFG_SETTINGS);
	int network = load_network(to);
	int password = check_password();
	uint8_t reset;

	/* a reset that is not complete: old settings can be there */
	if ((cfg_service_get(CFG_SETTINGS, CFG_ID_RESET, &reset, sizeof(reset)) != -ENOENT) ||
	    (state == CFG_LOCKED) || (state == CFG_UNCLEAN) ||
	    ((network != 0) && (network != -ENOENT)) ||
	    ((password != 0) && (password != -ENOENT))) {
		return WB_FAULT;
	}
	return ((network == 0) && (password == 0)) ? WB_CONFIGURED : WB_EMPTY;
}

int wifi_store_prepare(struct wifi_setup *s, const char *web_password)
{
	if (psa_generate_random(s->mark_key, sizeof(s->mark_key)) != PSA_SUCCESS) {
		return -EIO;
	}
	return web_hash_make(web_password, &s->password);
}

int wifi_store_save_setup(const struct wifi_setup *s)
{
	uint8_t network[WIFI_RECORD_MAX];
	uint8_t password[WEB_HASH_RECORD];
	const struct cfg_change all[] = {
	    {CFG_ID_WIFI, network, wifi_record_encode(&s->login, network, sizeof(network))},
	    {CFG_ID_WEB_PASSWORD, password, sizeof(password)},
	    {CFG_ID_MARK_KEY, s->mark_key, sizeof(s->mark_key)}};
	int rc = -EINVAL;

	web_hash_encode(&s->password, password);
	if (all[0].n > 0U) {
		rc = cfg_service_set_all(CFG_SETTINGS, all, ARRAY_SIZE(all));
	}
	mbedtls_platform_zeroize(network, sizeof(network));
	return rc;
}

int wifi_store_save_network(const struct wifi_login *l)
{
	uint8_t network[WIFI_RECORD_MAX];
	size_t n = wifi_record_encode(l, network, sizeof(network));
	int rc = (n > 0U) ? cfg_service_set(CFG_SETTINGS, CFG_ID_WIFI, network, n) : -EINVAL;

	mbedtls_platform_zeroize(network, sizeof(network));
	return rc;
}

void wifi_store_remove(void)
{
	static const struct cfg_change all[] = {
	    {CFG_ID_WIFI, NULL, 0U}, {CFG_ID_WEB_PASSWORD, NULL, 0U}, {CFG_ID_MARK_KEY, NULL, 0U}};

	/* An area that takes no change did not take the records either. */
	(void)cfg_service_set_all(CFG_SETTINGS, all, ARRAY_SIZE(all));
}
