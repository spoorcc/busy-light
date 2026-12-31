/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Looks at the network threads (SW-035; plan 39 section 4.11). The light and its watchdog do not
 * depend on them, so the watchdog does not see one that hangs.
 */
#ifndef LUMNAL_SUPERVISION_H
#define LUMNAL_SUPERVISION_H

#include <stdbool.h>
#include <stdint.h>

#define SUPERVISION_LIMIT_MS 60000U
#define SUPERVISION_PAUSE_S 3600U /* between two restarts */

enum supervised { SV_SERVER, SV_WIFI, SV_COUNT };

/* Any thread. The first call starts the supervision of the thread; then at least each 10 s. */
void supervision_alive(enum supervised who);

/* The main loop, in each pass. True: a thread hangs; the caller must restart the device now. */
bool supervision_step(uint32_t now_ms);
/* The main loop. True: each thread has started and gave a sign of life in the last max_ms. */
bool supervision_healthy(uint32_t now_ms, uint32_t max_ms);

#endif /* LUMNAL_SUPERVISION_H */
