/* SPDX-License-Identifier: Apache-2.0 */
#include "app_frame.h"

#include "cfg/cfg_service.h"
#include "flow_thread.h"

void app_frame_pass(void *user, uint32_t now_ms)
{
	flow_thread_show(user, now_ms);
	cfg_service_step(now_ms); /* at most one write of 64 bytes, no erase (SW-024) */
}
