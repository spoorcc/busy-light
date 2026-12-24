/* SPDX-License-Identifier: Apache-2.0 */
/* The work of one pass of the main loop (plan 33 section 5.1): the frame, then the settings. */
#ifndef LUMNAL_APP_FRAME_H
#define LUMNAL_APP_FRAME_H

#include <stdint.h>

/* The frame hook of the main loop (power_cap_zephyr_set_frame_hook). */
void app_frame_pass(void *user, uint32_t now_ms);

#endif /* LUMNAL_APP_FRAME_H */
