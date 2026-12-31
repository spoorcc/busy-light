/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Zephyr glue of the flows (plan 30 section 5; SYS-056, SYS-058, SYS-061, SW-019): the flow thread
 * runs the engine and the effects and gives its frame to the frame_mux in the main loop.
 *
 * There is no store for the user's own flows yet (plan 31), only the name of a preset is stored
 * (SYS-019, plan 33). Values come from the push receiver (plan 36), from the poll of Jenkins
 * (plan 38) and from the simulation panel.
 */
#ifndef LUMNAL_FLOW_THREAD_H
#define LUMNAL_FLOW_THREAD_H

#include "flow/flow_engine.h"
#include "frame_mux.h"
#include "net/push_body.h"

/* Call it after power_cap_zephyr_init. From then on flow_thread_show gives a dark frame. */
int flow_thread_init(void);
/* Then starts the thread with this preset. NULL or an unknown name: default-status. */
int flow_thread_start(const char *preset);
/* The frame hook of the main loop (power_cap_zephyr_set_frame_hook). */
void flow_thread_show(void *user, uint32_t now_ms);

/* From any thread. A preset by its name: 0, or -ENOENT. The flow thread loads it after that. */
int flow_thread_select(const char *preset);
/*
 * From any thread: a value for the first source of a kind (enum flow_node_type); NULL: the source
 * failed. 0, -ENOENT when no flow has such a source, -EAGAIN during a load, or the errors of
 * flow_engine_post.
 */
int flow_thread_post(uint8_t kind, uint8_t port, const struct flow_value *value);

/*
 * From any thread: an event from the network (SYS-040; plan 36 section 5.2). One lock for the check
 * and the value. 0, -EINVAL the running flow does not know the state, -ENOENT it has no push input,
 * -EAGAIN a load runs or waits. A fault of the flow does not change the answer: the engine shows
 * it.
 */
int flow_thread_push(const struct push_event *event);

/* From any thread: what the ring shows in the place of the flow (plan 39 section 4.8). */
void flow_thread_pattern_wifi(enum device_pattern p);
/* It goes first; DP_NONE: the button is not down, or shows nothing. */
void flow_thread_pattern_button(enum device_pattern p);
/* The main loop: the ring shows a firmware update, also with the light off (SYS-018). */
void flow_thread_update(bool on);
/* The main loop. True: the LEDs have this picture now, at the current of DEFAULT (SW-024). */
bool flow_thread_update_shown(void);
/* The main loop. The flow thread runs. */
bool flow_thread_alive(uint32_t now_ms);
/* The light off or on (SYS-017). It is not stored. */
void flow_thread_light(bool on);
bool flow_thread_light_on(void);
/* The maximum brightness of all frames, 10 to 100 % (SYS-015). */
#define FLOW_MAX_PERCENT_LEAST 10U
void flow_thread_max(uint8_t percent);
uint8_t flow_thread_max_percent(void);

/* From any thread (plan 38 section 4.5): the shortest interval of the src.jenkins nodes of the
 * running flow in milliseconds; 0: there is none, or a load runs. *load: the number of loads that
 * are complete. */
uint32_t flow_thread_poll(uint32_t *load);
/* From any thread, to all src.jenkins nodes: a state (SYS-009: start_ms is the start of the
 * request), or NULL for one failure. 0, -ENOENT there is no such node, -EAGAIN a load runs or
 * waits. */
int flow_thread_poll_result(const char *state, uint32_t start_ms);
/* The same nodes show the source error at once, not after three failures. The same results. */
int flow_thread_poll_failed(void);

/* For the log and the simulation panel: the name of the running preset, and the main loop's mux. */
const char *flow_thread_preset(void);
const struct frame_mux *flow_thread_mux(void);

#if defined(CONFIG_LUMNAL_SIM_PANEL)
/* Simulation only: a test frame in the place of the flow, FLOW_LEDS entries; NULL: the flow. */
void flow_thread_test_frame(const struct led_rgb *frame);
#endif

#endif /* LUMNAL_FLOW_THREAD_H */
