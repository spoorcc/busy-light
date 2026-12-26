/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The answer of Jenkins to <job>/api/json?tree=lastBuild[building,result] (SYS-007; plan 38 section
 * 4.3). Pure C. The input is untrusted.
 */
#ifndef LUMNAL_JENKINS_BODY_H
#define LUMNAL_JENKINS_BODY_H

#include <stddef.h>
#include <stdint.h>

#include "poll_reason.h"

#define JENKINS_DEPTH_MAX 8U

/* 0, and the name of a built-in state of the flows (a constant); -POLL_NOT_A_JOB: an object without
 * lastBuild; -POLL_ANSWER: all else. */
int jenkins_body_state(const uint8_t *body, size_t len, const char **state);

#endif /* LUMNAL_JENKINS_BODY_H */
