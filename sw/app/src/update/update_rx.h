/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The states of an upload (SYS-029, SW-024, SW-039, SW-040; plan 40 section 4.3). Pure C: the flash
 * and the time come from outside. One thread uses it, that of the server. All that a client sends
 * is untrusted.
 *
 * NONE -> WAIT_LIGHT -> RECEIVE -> CHECK -> RESTART. Each error gives NONE, and then the bootloader
 * ignores the slot. After RESTART only the restart follows: the mark is set.
 */
#ifndef LUMNAL_UPDATE_RX_H
#define LUMNAL_UPDATE_RX_H

#include "update/update_flash.h"

#define UPDATE_SESSION_LEN 16U /* WEB_ID_LEN */
#define UPDATE_PIECE_MAX 4096U
#define UPDATE_HEAD_LEN 32U    /* the first piece has the header of the file */
#define UPDATE_LIGHT_MS 5000   /* to the picture on the ring */
#define UPDATE_PIECE_MS 60000  /* without a piece */
#define UPDATE_TOTAL_MS 600000 /* from the first request to the end of the check */

enum update_state { UPDATE_NONE, UPDATE_WAIT_LIGHT, UPDATE_RECEIVE, UPDATE_CHECK, UPDATE_RESTART };

struct update_info {
	enum update_state state;
	uint32_t next; /* the position of the next piece */
	uint32_t size;
	int error; /* of the last upload; 0: none */
};

struct update_rx {
	const struct update_flash *flash;
	struct update_info info;
	uint8_t session[UPDATE_SESSION_LEN];
	uint32_t last_at, last_len; /* the last piece; last_len 0: none */
	int64_t begin_ms;
	int64_t seen_ms; /* the last piece */
};

void update_rx_init(struct update_rx *u, const struct update_flash *flash);

/*
 * The requests. -EBUSY: not in this state. -EPERM: another session. -EINVAL: a wrong position or
 * length. These three change nothing. -EFBIG, -ENOEXEC (not a firmware file) and -EIO (a fault of
 * the flash) end the upload.
 */
int update_rx_begin(struct update_rx *u, int64_t now_ms, const uint8_t session[UPDATE_SESSION_LEN],
		    uint32_t size);
/* The last piece again is good and is not written again: its answer was lost. */
int update_rx_piece(struct update_rx *u, int64_t now_ms, const uint8_t session[UPDATE_SESSION_LEN],
		    uint32_t at, const uint8_t *data, size_t len);
int update_rx_end(struct update_rx *u, const uint8_t session[UPDATE_SESSION_LEN]);
int update_rx_cancel(struct update_rx *u, const uint8_t session[UPDATE_SESSION_LEN]);

/* The ring shows the update, so the flash can stop the processor: 0, -EBUSY or -EIO. */
int update_rx_light(struct update_rx *u, int64_t now_ms);
/* The result of the checks. 0 sets the mark: only then the next start tries the new firmware. */
int update_rx_checked(struct update_rx *u, int result);
/* Ends an upload; not in NONE and RESTART. */
void update_rx_stop(struct update_rx *u, int error);
void update_rx_session_gone(struct update_rx *u, const uint8_t session[UPDATE_SESSION_LEN]);
/* The time limits. */
void update_rx_step(struct update_rx *u, int64_t now_ms);

#endif
