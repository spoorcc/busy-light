/* SPDX-License-Identifier: Apache-2.0 */
/* See reset.h. */
#include "reset.h"

#include <errno.h>

#include "cfg/cfg_records.h"

#define PASSPHRASE_LEN 16U /* IDENTITY_PASSPHRASE_LEN */

struct job {
	const struct reset_tools *tools;
	struct cfg_store store;
	size_t len; /* of the payload in the slot */
	enum reset_kind kind;
	bool has_passphrase;
	uint8_t passphrase[PASSPHRASE_LEN];
};

/* volatile: the compiler must not leave it out because nothing reads the bytes after it. */
static void clear(void *at, size_t n)
{
	volatile uint8_t *b = at;

	for (size_t i = 0U; i < n; i++) {
		b[i] = 0U;
	}
}

static uint8_t *payload(const struct job *j) { return &j->tools->slot[CFG_HEAD]; }

/* The result of cfg_store_start; the payload is empty when there is none. */
static int open_store(struct job *j, const struct cfg_flash *flash)
{
	size_t len = 0U;
	int rc = cfg_store_start(&j->store, flash, payload(j), &len);

	j->len = cfg_records_check(payload(j), len);
	j->tools->pass();
	return rc;
}

static void look_for_passphrase(struct job *j, uint16_t id)
{
	if (!j->has_passphrase) {
		j->has_passphrase = cfg_records_get(payload(j), j->len, id, j->passphrase,
						    PASSPHRASE_LEN) == (int)PASSPHRASE_LEN;
	}
}

static int change(struct job *j, uint16_t id, const void *from, size_t n)
{
	int len = cfg_records_set(payload(j), j->len, id, from, n);

	if (len < 0) {
		return len;
	}
	j->len = (size_t)len;
	return 0;
}

/* The settings after the reset, with its record. The start of the identity makes its own copy of
 * the passphrase again, but a power cut before that must not lose the only one. */
static int reduce_settings(struct job *j)
{
	static const uint16_t of_setup[] = {CFG_ID_WIFI, CFG_ID_WEB_PASSWORD, CFG_ID_MARK_KEY};
	const uint8_t kind = (uint8_t)j->kind;
	int rc = 0;

	if (j->kind == RESET_FACTORY) {
		j->len = 0U;
	} else {
		for (size_t i = 0U; i < (sizeof(of_setup) / sizeof(of_setup[0])); i++) {
			(void)change(j, of_setup[i], NULL, 0U); /* a removal has no errors */
		}
	}
	if (j->has_passphrase) {
		rc = change(j, CFG_ID_FALLBACK_PASSPHRASE, j->passphrase, PASSPHRASE_LEN);
	}
	return (rc == 0) ? change(j, CFG_ID_RESET, &kind, sizeof(kind)) : rc;
}

/* No byte of the old image stays. When the store takes no new one, it is erased first. */
static int replace(struct job *j)
{
	int rc = cfg_store_purge(&j->store, j->tools->slot, j->len);

	if ((rc != -EROFS) && (rc != -ENOSPC)) {
		return rc;
	}
	j->tools->pass(); /* both can take seconds */
	rc = cfg_store_format(&j->store);
	j->tools->pass();
	if ((j->len > 0U) && (cfg_store_put(&j->store, j->tools->slot, j->len) != 0)) {
		return -ENOTEMPTY;
	}
	return rc;
}

/* Step 1. The payload is that of the settings. The passphrase also: step 3 can lose the one of the
 * identity in a power cut. */
static int record(struct job *j)
{
	const uint8_t kind = (uint8_t)j->kind;
	int rc = j->store.closed ? -EROFS : change(j, CFG_ID_RESET, &kind, sizeof(kind));

	if ((rc == 0) && j->has_passphrase) {
		rc = change(j, CFG_ID_FALLBACK_PASSPHRASE, j->passphrase, PASSPHRASE_LEN);
	}

	return (rc == 0) ? cfg_store_put(&j->store, j->tools->slot, j->len) : rc;
}

/* Step 2. */
static int empty_connection(struct job *j, const struct cfg_flash *flash)
{
	int rc;

	if (flash == NULL) {
		return -EIO; /* it did not open: its old content can come back */
	}
	(void)open_store(j, flash); /* the format needs what it found, not its result */
	rc = cfg_store_format(&j->store);
	j->tools->pass();
	return rc;
}

/* Step 3. An identity without a passphrase becomes empty: the settings have it, if anything has. */
static int reduce_identity(struct job *j, const struct cfg_flash *flash)
{
	int rc = 0;

	if (flash == NULL) {
		return -EIO;
	}
	(void)open_store(j, flash);
	j->len = 0U;
	if (j->has_passphrase) {
		rc = change(j, CFG_ID_PASSPHRASE, j->passphrase, PASSPHRASE_LEN);
	}
	rc = (rc == 0) ? replace(j) : -ENOTEMPTY;
	j->tools->pass();
	return rc;
}

/* Step 4. */
static int reduce_and_replace(struct job *j)
{
	int rc = reduce_settings(j);

	rc = (rc == 0) ? replace(j) : -ENOTEMPTY;
	j->tools->pass();
	return rc;
}

static int run(struct job *j, const struct app_flash *flash)
{
	int others = 0;
	int rc;

	if (record(j) != 0) {
		if (j->kind == RESET_SETUP) {
			return -EIO;
		}
		/* locked, not clean or full: step 4 comes first. After a cut before its end, the
		 * settings are empty or as before. */
		others = reduce_and_replace(j);
	}
	if (others == 0) {
		j->tools->recorded();
	}
	if (j->kind == RESET_FACTORY) {
		rc = empty_connection(j, flash->connection);
		others = (others == 0) ? rc : others;
		rc = reduce_identity(j, flash->identity);
		others = (others == 0) ? rc : others;
	}
	(void)open_store(j, flash->settings);
	rc = reduce_and_replace(j);
	if ((rc != 0) || (others != 0)) {
		return -ENOTEMPTY; /* CFG_ID_RESET stays */
	}
	(void)change(j, CFG_ID_RESET, NULL, 0U); /* step 5 */
	return (cfg_store_put(&j->store, j->tools->slot, j->len) == 0) ? 0 : -ENOTEMPTY;
}

int reset_complete(const struct app_flash *flash, enum reset_kind asked,
		   const struct reset_tools *tools)
{
	struct job j = {.tools = tools, .kind = asked};
	uint8_t stored = (uint8_t)RESET_NONE;
	int rc;

	if (flash->settings == NULL) {
		return (asked == RESET_NONE) ? 0 : -ENOTEMPTY;
	}
	if (flash->identity != NULL) { /* when both have a passphrase, this one counts */
		(void)open_store(&j, flash->identity);
		look_for_passphrase(&j, CFG_ID_PASSPHRASE);
	}
	(void)open_store(&j, flash->settings);
	look_for_passphrase(&j, CFG_ID_FALLBACK_PASSPHRASE);
	if ((cfg_records_get(payload(&j), j.len, CFG_ID_RESET, &stored, sizeof(stored)) ==
	     (int)sizeof(stored)) &&
	    (stored > (uint8_t)j.kind)) {
		j.kind = (stored == (uint8_t)RESET_SETUP) ? RESET_SETUP : RESET_FACTORY;
	}
	rc = (j.kind == RESET_NONE) ? 0 : run(&j, flash);
	clear(tools->slot, CFG_SLOT_MAX);
	clear(&j, sizeof(j));
	return rc;
}
