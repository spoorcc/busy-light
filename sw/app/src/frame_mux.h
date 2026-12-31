/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Chooses what the LEDs show (SYS-058; annex section 11; detailed design section 9): a firmware
 * update (SYS-018, also with the light off), device off, device pattern, flow fault, source error,
 * stale source, flow, idle. Every frame goes through the
 * flash stage and then to led_out. Pure C.
 *
 * This is the only code that gives frames to led_out (scripts/check_led_choke_point.py).
 */
#ifndef LUMNAL_FRAME_MUX_H
#define LUMNAL_FRAME_MUX_H

#include "device_pattern.h"
#include "flow/flow_safety.h"
#include "led_out.h"

#define FRAME_MUX_REFRESH_MS 1000U /* a steady frame is sent again */
#define FRAME_MUX_MISSES 3U	   /* ticks without the lock before the fault indication */
/* The flow thread gives no sign of life: longer than a network burst, too short to trust a colour
 */
#define FRAME_MUX_STALL_MS 200U
#define FRAME_MUX_LOADING_MS 1000U /* the same while it loads flows */

enum frame_mux_rank {
	FRAME_MUX_UPDATE,
	FRAME_MUX_OFF,
	FRAME_MUX_PATTERN,
	FRAME_MUX_FAULT,
	FRAME_MUX_ERROR,
	FRAME_MUX_STALE,
	FRAME_MUX_FLOW,
	FRAME_MUX_IDLE
};

struct frame_mux_device {
	bool update;
	bool off;
	enum device_pattern pattern;
	uint8_t max_percent; /* of all frames (SYS-015); led_out can reduce them more */
};

/* What the flow thread gives, as one block. */
struct frame_mux_flow {
	struct flow_frame frame;
	bool lit; /* an effect covers at least one LED */
	bool fault;
	bool src_error;
	bool src_stale;
};

/* Read without the lock, so a flow thread that hangs with the lock is seen. */
struct frame_mux_health {
	uint32_t heartbeat;
	bool loading;
};

struct frame_mux_config {
	struct led_out_ctx *out;
	void (*device)(void *user, struct frame_mux_device *to);
	/* waits a short time only; false: not available, *to is not changed */
	bool (*flow)(void *user, struct frame_mux_flow *to);
	void (*health)(void *user, struct frame_mux_health *to);
	void *user;
};

struct frame_mux {
	struct frame_mux_config cfg;
	bool started;
	uint32_t tick_ms;
	enum frame_mux_rank rank;
	enum device_pattern pattern; /* with FRAME_MUX_PATTERN */
	uint32_t rank_ms;	     /* the start of the indication */
	uint8_t misses;
	uint32_t heartbeat;
	uint32_t heartbeat_ms; /* when it changed */
	uint32_t held;	       /* ticks that the flash stage held */
	struct frame_mux_flow flow;
	struct flow_safety safety;
	struct flow_frame sent;
	uint32_t sent_ms;
};

/* 0, or -EINVAL when a part of the configuration is missing. */
int frame_mux_init(struct frame_mux *m, const struct frame_mux_config *cfg);
/* Every pass of the main loop. It works at most once in 20 ms. */
void frame_mux_step(struct frame_mux *m, uint32_t now_ms);
/* True: led_out has the picture of an update, and nothing of the frame before. */
bool frame_mux_shows_update(const struct frame_mux *m);
/* True: the flow thread gave a sign of life in the last FRAME_MUX_LOADING_MS. */
bool frame_mux_flow_alive(const struct frame_mux *m, uint32_t now_ms);

#endif /* LUMNAL_FRAME_MUX_H */
