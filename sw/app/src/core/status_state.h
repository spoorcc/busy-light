/* SPDX-License-Identifier: Apache-2.0 */
/*
 * States of a build status (SYS-007: running, successful, unstable, failed, aborted). Pure C, no OS calls.
 * The unknown and error indications belong to SYS-008 and SYS-010 and are not here until those are approved.
 */
#ifndef LUMNAL_CORE_STATUS_STATE_H
#define LUMNAL_CORE_STATUS_STATE_H

enum status_state {
	STATUS_RUNNING = 0,
	STATUS_SUCCESS,
	STATUS_UNSTABLE,
	STATUS_FAILED,
	STATUS_ABORTED,
};

#endif /* LUMNAL_CORE_STATUS_STATE_H */
