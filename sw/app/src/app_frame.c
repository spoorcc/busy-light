/* SPDX-License-Identifier: Apache-2.0 */
#include "app_frame.h"

#include "button/button_zephyr.h"
#include "cfg/cfg_service.h"
#include "flow_thread.h"
#include "restart_hw.h"
#include "supervision.h"
#include "update/update_job.h"

void app_frame_pass(void *user, uint32_t now_ms)
{
	button_zephyr_step(now_ms);
	update_job_main_pass(now_ms); /* before the frame */
	flow_thread_show(user, now_ms);
	cfg_service_step(now_ms); /* at most one write of 64 bytes, no erase (SW-024) */
	if (supervision_step(now_ms)) {
		restart_hw_now(); /* SW-035 */
	}
}
