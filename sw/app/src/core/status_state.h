/* SPDX-License-Identifier: Apache-2.0 */
/*
 * States of a build status (SYS-007: running, successful, unstable, failed, aborted). Pure C, no OS calls.
 * The unknown and error indications belong to SYS-008 and SYS-010 and are not here until those are approved.
 */
#ifndef LUMNAL_CORE_STATUS_STATE_H
#define LUMNAL_CORE_STATUS_STATE_H

#include <stdbool.h>
#include <stdint.h>

enum status_state {
	STATUS_RUNNING = 0,
	STATUS_SUCCESS,
	STATUS_UNSTABLE,
	STATUS_FAILED,
	STATUS_ABORTED,
};

/* One answer of a status source, in domain terms. The application takes this, never wire bytes (the adapters
 * translate). Either a state (is_level false) or a level in permille, 0 to 1000 (is_level true). */
struct status_answer {
	bool is_level;
	enum status_state state;
	uint16_t level_permille;
};

#endif /* LUMNAL_CORE_STATUS_STATE_H */
