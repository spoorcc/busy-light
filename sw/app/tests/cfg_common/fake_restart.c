/* SPDX-License-Identifier: Apache-2.0 */
#include "fake_restart.h"

struct fake_restart fake_restart;

void restart_hw_now(void) { fake_restart.restarts++; }
void restart_hw_set_reset(enum reset_kind kind) { fake_restart.reset = kind; }
enum reset_kind restart_hw_reset(void) { return fake_restart.reset; }
void restart_hw_set_pause_s(uint32_t seconds) { fake_restart.pause_s = seconds; }
uint32_t restart_hw_pause_s(void) { return fake_restart.pause_s; }
void restart_hw_set_weak_source(bool weak) { fake_restart.weak_source = weak; }
bool restart_hw_weak_source(void) { return fake_restart.weak_source; }
