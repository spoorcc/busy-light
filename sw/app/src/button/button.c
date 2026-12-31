/* SPDX-License-Identifier: Apache-2.0 */
/* See button.h. */
#include "button.h"

static enum button_action released(const struct button *b)
{
	uint32_t held = b->edge_ms - b->down_ms;

	if (b->early || b->stuck || (held > BUTTON_STUCK_MS)) {
		return BA_NONE;
	}
	if (held >= BUTTON_FACTORY_MS) {
		return BA_FACTORY;
	}
	if (held >= BUTTON_SETUP_MS) {
		return BA_SETUP;
	}
	return (held < BUTTON_SHORT_MS) ? BA_LIGHT : BA_NONE;
}

enum button_action button_step(struct button *b, bool pressed, uint32_t now_ms)
{
	uint32_t held;

	if (b->ignored) {
		b->ignored = pressed;
		b->started = b->started || (now_ms >= BUTTON_START_MS);
		return BA_NONE;
	}
	if (now_ms >= BUTTON_START_MS) {
		b->started = true; /* it stays, also when the time wraps after 49 days */
	}
	if (pressed != b->raw) {
		b->raw = pressed;
		b->edge_ms = now_ms;
		b->early = b->down ? b->early : !b->started;
	}
	if ((b->raw != b->down) && ((now_ms - b->edge_ms) >= BUTTON_BOUNCE_MS)) {
		b->down = b->raw;
		if (!b->down) {
			return released(b);
		}
		b->down_ms = b->edge_ms;
		b->stuck = false;
		b->labelled = false;
	}
	if (!b->down) {
		return BA_NONE;
	}
	held = now_ms - b->down_ms;
	if (b->raw && (held > BUTTON_STUCK_MS)) {
		b->stuck = true;
	}
	if (b->early && b->raw && !b->labelled && (held >= BUTTON_LABEL_MS)) {
		b->labelled = true;
		return BA_LABEL;
	}
	return BA_NONE;
}

enum device_pattern button_pattern(const struct button *b, uint32_t now_ms)
{
	uint32_t held = now_ms - b->down_ms;

	if (!b->down || b->early || b->stuck || (held < BUTTON_SETUP_MS)) {
		return DP_NONE;
	}
	return (held < BUTTON_FACTORY_MS) ? DP_SETUP : DP_RESET;
}
