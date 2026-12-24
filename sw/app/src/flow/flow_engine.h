/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The flow engine (SYS-056, SYS-062, SW-015, SW-019, SW-020; annex section 6; detailed design
 * sections 2.2 and 6): load, inbox, passes, timers, cost check and status. Pure C, no heap.
 *
 * Threads: flow_engine_post and flow_engine_post_error may come from any thread. Everything else
 * belongs to one thread, the flow thread. The lock covers the inbox only.
 *
 * It does not render. An fx node gives an activation to the effect port, and the owner of the
 * effects does the rest.
 */
#ifndef LUMNAL_FLOW_ENGINE_H
#define LUMNAL_FLOW_ENGINE_H

#include "flow_nodes_logic.h"
#include "flow_validate.h"

/* Index 0 is the push endpoint; then the polls and the manual sources in node order. */
#define FLOW_SOURCES_MAX (1 + CONFIG_LUMNAL_FLOW_POLL_MAX + CONFIG_LUMNAL_FLOW_MANUAL_MAX)
#define FLOW_SOURCE_PORTS 3U /* ports that take a post, from port 0 */
#define FLOW_ERRORS_MAX 3U   /* annex rule 7 */
#define FLOW_STALE_MS 300000U
#define FLOW_RATE_WINDOW_MS 1000U
#define FLOW_RATE_POSTS 10U
#define FLOW_RATE_MANUAL 2U

/* A value of a source. A text must end within FLOW_TEXT_MAX characters. */
struct flow_value {
	enum flow_type type;
	uint32_t produced_ms;
	int32_t num; /* number, or the id of a built-in state */
	/* text; on a state port: the name of a state, "unknown" in a flow that does not know it */
	char text[FLOW_TEXT_MAX + 1U];
};
struct flow_post {
	uint8_t port; /* output port, annex section 8 */
	const struct flow_value *value;
};

/* An fx node that computed. Valid during the call only. */
struct flow_activation {
	const struct flow_image *img; /* flow_par_int and flow_par_bytes read the parameters */
	uint16_t node;
	struct flow_cell in[2]; /* copies; an unwired input is not valid */
};
struct flow_fx_port {
	void (*run)(void *user, const struct flow_activation *act, uint32_t now_ms);
	void (*stop_all)(void *user);
};

struct flow_engine_config {
	uint32_t (*cost_us)(void *user); /* execution time of the flow thread */
	void (*lock)(void *user);	 /* both, or none */
	void (*unlock)(void *user);
	const struct flow_fx_port *fx;
	void *user;
};

struct flow_status {
	bool fault;
	uint8_t faulted_flows; /* one bit per enabled flow, in load order */
	bool load_failed;
	bool src_error;
	bool src_stale;
	uint32_t posts_coalesced;
	uint32_t overruns;
	uint32_t heartbeat; /* changes with every run */
};

struct flow_source_info {
	uint16_t id;	      /* for flow_engine_post */
	uint8_t kind;	      /* enum flow_node_type */
	uint16_t node;	      /* index in the image; for src.push the first one */
	uint8_t flows;	      /* one bit per flow that it feeds */
	uint32_t interval_ms; /* polls */
	const uint8_t *url;   /* polls; no NUL at the end */
	uint16_t url_len;
	const uint8_t *credential; /* NULL: none */
	uint16_t credential_len;
	const uint8_t *pointer; /* src.poll; NULL: none */
	uint16_t pointer_len;
};

struct flow_inbox_source {
	uint8_t kind;  /* 0: not used */
	uint8_t flows; /* one bit per flow that it feeds */
	uint16_t node;
	uint8_t fails; /* successive errors, up to FLOW_ERRORS_MAX */
	bool bad;      /* the last thing that arrived was an error */
	bool heard;    /* something arrived since the last run */
	bool stale;
	uint8_t pending; /* one bit per port */
	uint8_t count[FLOW_SOURCE_PORTS];
	uint32_t window_ms[FLOW_SOURCE_PORTS];
	uint32_t produced_ms[2];
	int32_t num[2];
	bool named; /* port 0 of a push or a Jenkins source: the state is in text */
	char text[FLOW_TEXT_MAX + 1U];
	uint32_t heard_ms;
	uint32_t stale_after_ms;
};

struct flow_event {
	uint8_t source;
	uint8_t port;
	uint32_t produced_ms;
};

struct flow_queued_fx {
	uint16_t node;
	struct flow_cell in[2];
};

struct flow_engine {
	struct flow_engine_config cfg;
	struct flow_image img;
	struct flow_set_acc acc;
	uint8_t phase;
	uint8_t n_sources; /* used entries of source, entry 0 included */
	uint8_t faults;	   /* one bit per flow, owned by the flow thread */
	bool load_failed;
	uint8_t n_queued;
	uint32_t load_ms;
	uint32_t heartbeat;
	uint32_t used_us[CONFIG_LUMNAL_FLOW_FLOWS_ENABLED_MAX];
	struct flow_queued_fx queued[CONFIG_LUMNAL_FLOW_FX_MAX];
	/* the inbox: under the lock */
	bool open;
	uint8_t generation;
	uint8_t overrun_flows;
	uint8_t ring_head;
	uint8_t ring_len;
	uint32_t coalesced;
	uint32_t overruns;
	struct flow_event ring[CONFIG_LUMNAL_FLOW_QUEUE];
	struct flow_inbox_source source[FLOW_SOURCES_MAX];
};

/* 0, or -EINVAL when the cost counter, the effect port or one half of the lock is missing. */
int flow_engine_init(struct flow_engine *e, const struct flow_engine_config *cfg);

/*
 * Load: begin, add once per enabled flow, commit. begin stops the running flows and all effects.
 * doc must have passed flow_validate and may be reused after the call. A failure leaves no flow
 * running and sets load_failed; then only begin helps (the others give -EPERM).
 */
void flow_engine_load_begin(struct flow_engine *e, uint32_t now_ms);
int flow_engine_load_add(struct flow_engine *e, const struct flow_doc *doc, struct flow_error *err);
int flow_engine_load_commit(struct flow_engine *e);
/* A stored flow could not be read. Call it after begin; it stays until the next begin. */
void flow_engine_note_load_failure(struct flow_engine *e);

/* -ENOENT for an index without a source. Go through all of 0 to FLOW_SOURCES_MAX - 1. */
int flow_engine_source_info(const struct flow_engine *e, uint8_t index,
			    struct flow_source_info *out);

/*
 * All posts of one call are seen in one pass; give value and text of a poll in one call. Nothing is
 * taken when one of them is wrong. Returns 0, or
 * -EINVAL wrong port, type, state or text; -ENOENT old or unknown source;
 * -EAGAIN an event over the rate, dropped; -ENOSPC queue full, the flows of the source are faulted.
 */
int flow_engine_post(struct flow_engine *e, uint16_t source_id, const struct flow_post *posts,
		     size_t n);
/* A poll failed. No effect on another source. */
void flow_engine_post_error(struct flow_engine *e, uint16_t source_id);

/* Every 20 ms: queued events, pending values, due timers, then the effects. */
void flow_engine_run(struct flow_engine *e, uint32_t now_ms);
void flow_engine_status(const struct flow_engine *e, struct flow_status *out);

/* Detailed design D12: the engine and a reserve for the later modules fit the budget of SW-015. */
#define FLOW_RAM_RESERVE 5168U
_Static_assert((sizeof(struct flow_engine) + FLOW_RAM_RESERVE) <= CONFIG_LUMNAL_FLOW_RAM_MAX,
	       "SW-015: RAM budget of the flow engine");

#endif /* LUMNAL_FLOW_ENGINE_H */
