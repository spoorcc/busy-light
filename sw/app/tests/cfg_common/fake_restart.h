/* SPDX-License-Identifier: Apache-2.0 */
/* restart_hw.h with values that the test can see. A restart is only counted. */
#ifndef FAKE_RESTART_H
#define FAKE_RESTART_H

#include "restart_hw.h"

struct fake_restart {
	uint32_t restarts;
	enum reset_kind reset;
	uint32_t pause_s;
	bool weak_source;
};
extern struct fake_restart fake_restart;

#endif /* FAKE_RESTART_H */
