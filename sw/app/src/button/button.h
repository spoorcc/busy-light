/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The one button (SYS-017, SW-033; plan 39 section 4.7): what a press does, from the level of the
 * pin and the time. The function starts when the user releases it. Pure C.
 */
#ifndef LUMNAL_BUTTON_H
#define LUMNAL_BUTTON_H

#include <stdbool.h>
#include <stdint.h>

#include "device_pattern.h"

#define BUTTON_BOUNCE_MS 30U
#define BUTTON_SHORT_MS 1000U /* below it: the light */
#define BUTTON_LABEL_MS 3000U
#define BUTTON_SETUP_MS 5000U
#define BUTTON_FACTORY_MS 10000U
#define BUTTON_STUCK_MS 20000U /* above it: the button can be stuck, so it does nothing */
#define BUTTON_START_MS 10000U /* a press that begins before it only writes the label */

enum button_action { BA_NONE, BA_LIGHT, BA_SETUP, BA_FACTORY, BA_LABEL };

struct button {
	bool raw;     /* the last level */
	bool down;    /* without the bounce */
	bool started; /* BUTTON_START_MS are over */
	bool early;   /* this press began before that */
	bool stuck;
	bool ignored; /* set from outside: no press counts until the button is up */
	bool labelled;
	uint32_t edge_ms; /* of raw */
	uint32_t down_ms; /* the start of the press */
};

/* In each pass of the main loop. now_ms is the time since the start of the device. */
enum button_action button_step(struct button *b, bool pressed, uint32_t now_ms);

/* What the ring shows while the button is down; DP_NONE: the button changes nothing. */
enum device_pattern button_pattern(const struct button *b, uint32_t now_ms);

#endif /* LUMNAL_BUTTON_H */
