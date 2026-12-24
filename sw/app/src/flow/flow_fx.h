/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Effects and compositor (SYS-056, SW-021; annex section 9; detailed design section 7). Pure C, no
 * heap. One owner: the flow thread. The frame that comes out has not passed the flash stage.
 */
#ifndef LUMNAL_FLOW_FX_H
#define LUMNAL_FLOW_FX_H

#include "../led_rgb.h"
#include "flow_engine.h"

/* What the LEDs show, and the peak of the running effects for led_out_set_reference. */
struct flow_frame {
	struct led_rgb led[FLOW_LEDS];
	struct led_rgb ref[FLOW_LEDS];
	bool has_ref;
};

/* The effect of one fx node. */
struct flow_fx_slot {
	bool used; /* the node has computed once: node, kind and the inputs count */
	bool live; /* it runs; an effect that ended stays used, so an equal value does not restart
		      it */
	uint8_t kind; /* enum flow_node_type */
	uint8_t zone;
	uint8_t priority;
	uint8_t n_stops;
	bool has_background;
	bool none; /* the input is the colour "none" */
	uint16_t node;
	uint32_t seq; /* effects of a later tick are higher */
	uint32_t start_ms;
	uint32_t expiry_ms; /* 0: none */
	int32_t value;	    /* the input */
	int32_t a;	    /* duration, on, period or turn in ms; first LED of a level */
	int32_t b;	    /* curve, off in ms, minimum in percent or tail */
	int32_t c;	    /* count of a blink */
	struct led_rgb colour;
	struct led_rgb stops[FLOW_STOPS_MAX]; /* a level: [0] is the background */
	struct led_rgb from[FLOW_RING_LEDS];  /* a fade: the start colours */
};

struct flow_fx {
	uint32_t seq;
	uint32_t seq_ms;
	struct flow_fx_slot slot[CONFIG_LUMNAL_FLOW_FX_MAX];
	struct led_rgb last[FLOW_LEDS]; /* the last composed frame */
};

/* Ends all effects and forgets them. A fade that starts next still starts from the last frame. */
void flow_fx_stop_all(struct flow_fx *fx);
void flow_fx_init(struct flow_fx *fx);
/* The engine gives one activation of an fx node (struct flow_fx_port). */
void flow_fx_run(struct flow_fx *fx, const struct flow_activation *act, uint32_t now_ms);
/* Composes the frame. Returns false in the idle case: no effect covers an LED and none blinks. */
bool flow_fx_render(struct flow_fx *fx, uint32_t now_ms, struct flow_frame *out);

/* The arithmetic of fx.pulse, also for the device indications (annex section 11). */
struct flow_pulse {
	uint32_t period_ms;
	uint32_t min_percent;
};
struct led_rgb flow_fx_pulse(struct led_rgb colour, struct flow_pulse pulse, uint32_t elapsed_ms);

#endif /* LUMNAL_FLOW_FX_H */
