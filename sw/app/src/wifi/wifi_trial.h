/* SPDX-License-Identifier: Apache-2.0 */
/* Trial of plan 41 step 1, only on the branch spike/radio-limit. Not for a merge. */
#ifndef LUMNAL_WIFI_TRIAL_H
#define LUMNAL_WIFI_TRIAL_H
#include <stdbool.h>

void trial_before(const char *what);       /* before a scan, join or access point */
void trial_after(const char *what, int rc); /* after it */
void trial_stopped(void);
extern volatile int trial_mark;
void trial_pass(bool has_address, int (*off)(void), int (*scan)(void));
bool trial_holds_join(void);
#endif
