/* SPDX-License-Identifier: Apache-2.0 */
/*
 * A restart, and the three values in RAM that survive it (plan 39 sections 4.7 and 4.11, plan 41
 * section 4.3). A power-on
 * clears them. Each has a check value, so other content of the RAM means "none" and 0.
 */
#ifndef LUMNAL_RESTART_HW_H
#define LUMNAL_RESTART_HW_H

#include <stdbool.h>
#include <stdint.h>

#include "reset.h"

/* Any thread. Does not return on a device. */
void restart_hw_now(void);

/* The reset that the next start does. */
void restart_hw_set_reset(enum reset_kind kind);
enum reset_kind restart_hw_reset(void);

/* Seconds until supervision can restart the device again. */
void restart_hw_set_pause_s(uint32_t seconds);
uint32_t restart_hw_pause_s(void);

/* SW-045: a weaker source was the reason of a restart. It stays until the power is removed. */
void restart_hw_set_weak_source(bool weak);
bool restart_hw_weak_source(void);

#endif /* LUMNAL_RESTART_HW_H */
