/* SPDX-License-Identifier: Apache-2.0 */
/* See update_rx.h. */
#include "update/update_rx.h"

#include <errno.h>

static bool same_session(const struct update_rx *u, const uint8_t session[UPDATE_SESSION_LEN])
{
	uint32_t wrong = 0U;

	for (size_t i = 0U; i < UPDATE_SESSION_LEN; i++) {
		wrong |= (uint32_t)u->session[i] ^ session[i];
	}
	return wrong == 0U;
}

static int permitted(const struct update_rx *u, enum update_state state,
		     const uint8_t session[UPDATE_SESSION_LEN])
{
	if (u->info.state != state) {
		return -EBUSY;
	}
	return same_session(u, session) ? 0 : -EPERM;
}

/* Ends the upload, also one that did not begin. */
static int fail(struct update_rx *u, int error)
{
	*u = (struct update_rx){.flash = u->flash, .info = {.state = UPDATE_NONE, .error = error}};
	return error;
}

void update_rx_init(struct update_rx *u, const struct update_flash *flash)
{
	*u = (struct update_rx){.flash = flash};
}

int update_rx_begin(struct update_rx *u, int64_t now_ms, const uint8_t session[UPDATE_SESSION_LEN],
		    uint32_t size)
{
	if ((u->info.state != UPDATE_NONE) || u->flash->way_back(u->flash->user)) {
		return -EBUSY;
	}
	if (size > u->flash->max) {
		return fail(u, -EFBIG);
	}
	if (size < UPDATE_HEAD_LEN) {
		return fail(u, -ENOEXEC);
	}
	u->info = (struct update_info){.state = UPDATE_WAIT_LIGHT, .size = size};
	for (size_t i = 0U; i < UPDATE_SESSION_LEN; i++) {
		u->session[i] = session[i];
	}
	u->begin_ms = now_ms;
	return 0;
}

int update_rx_light(struct update_rx *u, int64_t now_ms)
{
	if (u->info.state != UPDATE_WAIT_LIGHT) {
		return -EBUSY;
	}
	if (u->flash->open(u->flash->user) != 0) {
		return fail(u, -EIO);
	}
	u->info.state = UPDATE_RECEIVE;
	u->seen_ms = now_ms;
	return 0;
}

/* The magic number of MCUboot, little-endian: the user gets the answer before the upload of a wrong
 * file. */
static bool is_firmware(const uint8_t *data, size_t len)
{
	return (len >= UPDATE_HEAD_LEN) && (data[0] == 0x3DU) && (data[1] == 0xB8U) &&
	       (data[2] == 0xF3U) && (data[3] == 0x96U);
}

int update_rx_piece(struct update_rx *u, int64_t now_ms, const uint8_t session[UPDATE_SESSION_LEN],
		    uint32_t at, const uint8_t *data, size_t len)
{
	struct update_info *i = &u->info;
	int rc = permitted(u, UPDATE_RECEIVE, session);

	if (rc != 0) {
		return rc;
	}
	if ((len == 0U) || (len > UPDATE_PIECE_MAX)) {
		return -EINVAL;
	}
	if ((at == u->last_at) && (len == u->last_len)) {
		u->seen_ms = now_ms;
		return 0;
	}
	if ((at != i->next) || (len > (i->size - at))) {
		return -EINVAL;
	}
	if ((at == 0U) && !is_firmware(data, len)) {
		return fail(u, -ENOEXEC);
	}
	if (u->flash->write(u->flash->user, data, len, (at + len) == i->size) != 0) {
		return fail(u, -EIO);
	}
	u->last_at = at;
	u->last_len = (uint32_t)len;
	u->seen_ms = now_ms;
	i->next = at + (uint32_t)len;
	return 0;
}

int update_rx_end(struct update_rx *u, const uint8_t session[UPDATE_SESSION_LEN])
{
	int rc = permitted(u, UPDATE_RECEIVE, session);

	if (rc != 0) {
		return rc;
	}
	if (u->info.next != u->info.size) {
		return -EINVAL;
	}
	u->info.state = UPDATE_CHECK;
	return 0;
}

int update_rx_cancel(struct update_rx *u, const uint8_t session[UPDATE_SESSION_LEN])
{
	enum update_state state =
	    (u->info.state == UPDATE_WAIT_LIGHT) ? UPDATE_WAIT_LIGHT : UPDATE_RECEIVE;
	int rc = permitted(u, state, session);

	if (rc == 0) {
		update_rx_stop(u, -ECANCELED);
	}
	return rc;
}

int update_rx_checked(struct update_rx *u, int result)
{
	if (u->info.state != UPDATE_CHECK) {
		return -EBUSY;
	}
	if (result != 0) {
		return fail(u, result);
	}
	if (u->flash->mark(u->flash->user) != 0) {
		return fail(u, -EIO);
	}
	u->info.state = UPDATE_RESTART;
	return 0;
}

void update_rx_stop(struct update_rx *u, int error)
{
	if ((u->info.state != UPDATE_NONE) && (u->info.state != UPDATE_RESTART)) {
		(void)fail(u, error);
	}
}

void update_rx_session_gone(struct update_rx *u, const uint8_t session[UPDATE_SESSION_LEN])
{
	if (same_session(u, session)) {
		update_rx_stop(u, -ECONNRESET);
	}
}

void update_rx_step(struct update_rx *u, int64_t now_ms)
{
	if ((u->info.state == UPDATE_WAIT_LIGHT) && ((now_ms - u->begin_ms) >= UPDATE_LIGHT_MS)) {
		update_rx_stop(u, -ETIME);
	}
	if ((u->info.state == UPDATE_RECEIVE) && ((now_ms - u->seen_ms) >= UPDATE_PIECE_MS)) {
		update_rx_stop(u, -ETIMEDOUT);
	}
	if ((now_ms - u->begin_ms) >= UPDATE_TOTAL_MS) {
		update_rx_stop(u, -ETIMEDOUT);
	}
}
