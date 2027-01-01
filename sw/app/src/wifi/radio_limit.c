/* SPDX-License-Identifier: Apache-2.0 */
/* See radio_limit.h. */
#include "radio_limit.h"

#include <errno.h>

static int fail(struct radio_limit *l, uint32_t now_ms)
{
	l->on = false;
	l->failed = true;
	l->failed_ms = now_ms;
	l->stuck = l->calls->stop() != 0;
	return -EIO;
}

static int read_back(const struct radio_limit *l)
{
	int8_t power = 0;
	int rc = l->calls->get_power(&power);

	if ((rc != 0) || (power <= RADIO_LIMIT_POWER)) {
		return rc;
	}
	rc = l->calls->set_power(RADIO_LIMIT_POWER);
	if (rc == 0) {
		rc = l->calls->get_power(&power);
	}
	return ((rc == 0) && (power > RADIO_LIMIT_POWER)) ? -ERANGE : rc;
}

int radio_limit_look(struct radio_limit *l, uint32_t now_ms)
{
	int rc;

	if (l->full) {
		return 0;
	}
	if (l->stuck && ((now_ms - l->failed_ms) >= RADIO_LIMIT_AGAIN_MS)) {
		l->failed_ms = now_ms;
		l->stuck = l->calls->stop() != 0;
	}
	if (!l->on) {
		return 0;
	}
	rc = read_back(l);
	if (rc == -ESHUTDOWN) {
		l->on = false; /* the driver stops it when the setup network ends */
		return 0;
	}
	return (rc == 0) ? 0 : fail(l, now_ms);
}

int radio_limit_begin(struct radio_limit *l, uint32_t now_ms)
{
	int rc;

	if (l->full) {
		return 0;
	}
	if (l->failed && ((now_ms - l->failed_ms) < RADIO_LIMIT_AGAIN_MS)) {
		return -EBUSY;
	}
	rc = radio_limit_look(l, now_ms);
	if ((rc != 0) || l->on) {
		return rc;
	}
	rc = l->calls->stop();
	rc = (rc == 0) ? l->calls->no_11b() : rc;
	rc = (rc == 0) ? l->calls->start() : rc;
	rc = (rc == 0) ? l->calls->set_power(RADIO_LIMIT_POWER) : rc;
	rc = (rc == 0) ? read_back(l) : rc;
	if (rc != 0) {
		return fail(l, now_ms);
	}
	l->on = true;
	l->failed = false;
	l->stuck = false;
	return 0;
}

void radio_limit_try_now(struct radio_limit *l) { l->failed = false; }

int radio_limit_stop(struct radio_limit *l)
{
	int rc = l->calls->stop();

	if (rc == 0) {
		l->on = false;
		l->stuck = false;
	}
	return rc;
}
