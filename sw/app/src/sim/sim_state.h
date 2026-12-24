/* SPDX-License-Identifier: Apache-2.0 */
/*
 * State of the simulation panel (plan 32, SYS-037; native_sim only): a copy of the last sent frame,
 * the status of the power cap, the requested supply inputs and one pending test frame. The HTTP
 * thread and the main loop share it under one lock. No socket and no GPIO here, so ztest runs it.
 */
#ifndef LUMNAL_SIM_STATE_H
#define LUMNAL_SIM_STATE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "led_out.h"

#define SIM_STATE_JSON_MAX 640U

struct sim_inputs {
	bool cc_ok_1a5;
	bool hold_ok;
	bool fault_n;
};

struct sim_status {
	uint32_t level; /* enum power_level */
	uint32_t budget_ua;
	uint32_t backoff_s;	  /* SW-007 */
	bool locked;		  /* SW-007 */
	uint32_t seq;		  /* the last test frame given to led_out, 0: none */
	struct sim_inputs inputs; /* the levels at the pins */
};

/* Back to the start: no frame, no pending test, inputs of a good source with the default current.
 */
void sim_state_reset(void);

/* Driver side: keeps a copy of a sent frame and counts it. */
void sim_state_put_frame(const struct led_rgb *frame, uint16_t n_led);

/* Main loop side. */
void sim_state_put_status(const struct sim_status *st);
void sim_state_get_inputs(struct sim_inputs *out);
/* True once for each pending test frame: fills n_led entries and the sequence number. */
bool sim_state_take_test(struct led_rgb *frame, uint16_t n_led, uint32_t *seq);

/*
 * HTTP side. The JSON text is changed by the parser and needs room for len + 1 characters.
 * Inputs: {"cc_ok_1a5": true}, only the given keys change. Returns 0, or -EINVAL when the text is
 * wrong or has no known key.
 * Test: {"led": 0, "rgb": "ff0000"}, led -1 is all LEDs. A newer request replaces a pending one.
 * Returns the sequence number (above 0) or -EINVAL.
 */
int sim_state_post_inputs(char *json, size_t len);
int sim_state_post_test(char *json, size_t len);

/* The answer of GET /frame. Returns the length, or -ENOMEM when buf is too small. */
int sim_state_frame_json(char *buf, size_t len);

#endif /* LUMNAL_SIM_STATE_H */
