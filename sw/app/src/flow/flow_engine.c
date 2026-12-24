/* SPDX-License-Identifier: Apache-2.0 */
/* Load, inbox, passes and status of the flow engine, see flow_engine.h. */
#include "flow_engine.h"

#include <errno.h>
#include <string.h>

enum { PHASE_EMPTY, PHASE_LOADING, PHASE_RUNNING };

#define N_QUEUE ((uint8_t)CONFIG_LUMNAL_FLOW_QUEUE)

/* Ports of the sources (annex section 8). */
#define PUSH_STATE 0U
#define PUSH_LEVEL 1U
#define PUSH_HEARTBEAT 2U
#define POLL_VALUE 0U
#define POLL_TEXT 1U
#define POLL_OK 2U
#define POLL_ERROR 3U
#define POLL_STATE 4U
#define JENKINS_STATE 0U
#define JENKINS_ERROR 1U

_Static_assert(((uint32_t)CONFIG_LUMNAL_FLOW_FX_MAX <= UINT8_MAX) &&
		   (FLOW_SOURCES_MAX <= UINT8_MAX),
	       "one-byte indices");

static void lock(const struct flow_engine *e)
{
	if (e->cfg.lock != NULL) {
		e->cfg.lock(e->cfg.user);
	}
}

static void unlock(const struct flow_engine *e)
{
	if (e->cfg.unlock != NULL) {
		e->cfg.unlock(e->cfg.user);
	}
}

static uint8_t bit(uint8_t n) { return (uint8_t)(1U << n); }

/* ---- load ---- */

/* Stops the image and refuses every post; the ids of the old image become unknown. */
static void close_inbox(struct flow_engine *e)
{
	lock(e);
	e->open = false;
	e->generation++;
	e->overrun_flows = 0U;
	e->ring_head = 0U;
	e->ring_len = 0U;
	flow_clear(e->source, sizeof(e->source));
	unlock(e);
}

int flow_engine_init(struct flow_engine *e, const struct flow_engine_config *cfg)
{
	flow_clear(e, sizeof(*e));
	if ((cfg->cost_us == NULL) || (cfg->fx == NULL) || (cfg->fx->run == NULL) ||
	    (cfg->fx->stop_all == NULL) || ((cfg->lock == NULL) != (cfg->unlock == NULL))) {
		return -EINVAL;
	}
	e->cfg = *cfg;
	return 0;
}

void flow_engine_load_begin(struct flow_engine *e, uint32_t now_ms)
{
	close_inbox(e);
	e->cfg.fx->stop_all(e->cfg.user);
	flow_clear(&e->img, sizeof(e->img));
	flow_clear(&e->acc, sizeof(e->acc));
	e->phase = (uint8_t)PHASE_LOADING;
	e->n_sources = 1U; /* entry 0 is the push endpoint */
	e->faults = 0U;
	e->load_failed = false;
	e->load_ms = now_ms;
}

/* Decodes the parameters of a node; flow_set_add checked that they fit. */
static void add_params(struct flow_image *img, const struct flow_doc *doc,
		       const struct flow_node *from)
{
	const struct flow_node_desc *desc = flow_desc(from->type);
	uint16_t first = img->n_words;
	uint16_t at = (uint16_t)(first + desc->n_params);
	struct flow_rec rec;

	for (uint8_t i = 0U; i < desc->n_params; i++) {
		uint8_t kind = desc->params[i].kind;

		if ((kind == (uint8_t)FLOW_K_INT) || (kind == (uint8_t)FLOW_K_BOOL) ||
		    (kind == (uint8_t)FLOW_K_ENUM)) {
			img->arena[first + i] = (uint32_t)flow_param_int(doc, from, i);
		} else if (flow_rec_find(doc, from, i, &rec)) {
			uint8_t *to = (uint8_t *)&img->arena[at];

			img->arena[first + i] = 4U * (uint32_t)at;
			flow_put_le16(to, rec.len);
			flow_copy(&to[2], rec.len, rec.value);
			at = (uint16_t)(at + ((rec.len + 2U + 3U) / 4U));
		} else {
			img->arena[first + i] = 0U;
		}
	}
	img->n_words = at;
}

static void add_node(struct flow_image *img, uint16_t n, const struct flow_doc *doc,
		     uint16_t first_node)
{
	const struct flow_node *from = &doc->nodes[n];
	const struct flow_node_desc *desc = flow_desc(from->type);
	struct flow_rt_node *node = &img->node[img->n_nodes];

	node->type = from->type;
	node->flow = img->n_flows;
	node->n_in = desc->n_in;
	node->out_cell = img->n_cells;
	node->par = img->n_words;
	add_params(img, doc, from);
	for (uint8_t i = 0U; i < FLOW_IN_MAX; i++) {
		node->in_cell[i] = FLOW_NO_CELL;
		if ((i < desc->n_in) && (from->in_wire[i] != FLOW_UNWIRED)) {
			const struct flow_wire *wire = &doc->wires[from->in_wire[i]];

			/* the document is in topological order: the source node is there already */
			node->in_cell[i] =
			    (uint16_t)(img->node[first_node + wire->from_node].out_cell +
				       wire->from_port - doc->nodes[wire->from_node].n_in);
		}
	}
	for (uint8_t i = 0U; i < desc->n_out; i++) {
		struct flow_cell *cell = &img->cell[img->n_cells];
		uint8_t rule = desc->ports[desc->n_in + i].rule;

		if (rule == (uint8_t)FLOW_P_SAME) {
			/* the condition of select is not a data input */
			uint8_t data = (from->type == (uint8_t)FLOW_N_SELECT) ? 1U : 0U;

			rule = img->cell[node->in_cell[data]].type;
		}
		cell->type = rule;
		if (rule == (uint8_t)FLOW_T_TEXT) {
			cell->text = img->n_texts;
			img->n_texts++;
		}
		img->n_cells++;
	}
	img->n_nodes++;
}

static void add_source(struct flow_engine *e, uint16_t n)
{
	const struct flow_rt_node *node = &e->img.node[n];
	bool push = node->type == (uint8_t)FLOW_N_SRC_PUSH;
	struct flow_inbox_source *src;

	if (!push && !flow_is_poll(node->type) && (node->type != (uint8_t)FLOW_N_SRC_MANUAL)) {
		return;
	}
	src = push ? &e->source[0] : &e->source[e->n_sources];
	e->n_sources = (uint8_t)(e->n_sources + (push ? 0U : 1U));
	if (src->kind == 0U) {
		src->kind = node->type;
		src->node = n;
		src->heard_ms = e->load_ms;
		src->stale_after_ms = FLOW_STALE_MS;
	}
	src->flows |= bit(node->flow);
	if (flow_is_poll(node->type)) {
		uint32_t wait_ms = 3U * (uint32_t)flow_par_int(&e->img, node, 1U);

		if (wait_ms > FLOW_STALE_MS) {
			src->stale_after_ms = wait_ms;
		}
	}
}

int flow_engine_load_add(struct flow_engine *e, const struct flow_doc *doc, struct flow_error *err)
{
	struct flow_image *img = &e->img;
	uint16_t first = img->n_nodes;
	int rc;

	if (e->phase != (uint8_t)PHASE_LOADING) {
		return -EPERM;
	}
	rc = flow_set_add(&e->acc, doc, err);
	if (rc != 0) {
		e->phase = (uint8_t)PHASE_EMPTY;
		e->load_failed = true;
		return rc;
	}
	/* the inbox is closed, so its tables can be written without the lock */
	for (uint16_t n = 0U; n < doc->n_nodes; n++) {
		add_node(img, n, doc, first);
		add_source(e, (uint16_t)(first + n));
	}
	img->n_states[img->n_flows] = doc->n_states;
	flow_copy(img->state_name[img->n_flows], sizeof(doc->state_name), doc->state_name);
	img->node_end[img->n_flows] = img->n_nodes;
	img->cell_end[img->n_flows] = img->n_cells;
	img->n_flows++;
	return 0;
}

void flow_engine_note_load_failure(struct flow_engine *e) { e->load_failed = true; }

int flow_engine_source_info(const struct flow_engine *e, uint8_t index,
			    struct flow_source_info *out)
{
	const struct flow_inbox_source *src;
	const struct flow_rt_node *node;

	if ((e->phase != (uint8_t)PHASE_RUNNING) || (index >= (uint8_t)FLOW_SOURCES_MAX) ||
	    (e->source[index].kind == 0U)) {
		return -ENOENT;
	}
	src = &e->source[index];
	node = &e->img.node[src->node];
	flow_clear(out, sizeof(*out));
	out->id = (uint16_t)(((uint16_t)e->generation << 8) | index);
	out->kind = src->kind;
	out->node = src->node;
	out->flows = src->flows;
	if (flow_is_poll(src->kind)) {
		bool poll = src->kind == (uint8_t)FLOW_N_SRC_POLL;

		out->url = flow_par_bytes(&e->img, node, 0U, &out->url_len);
		out->interval_ms = (uint32_t)flow_par_int(&e->img, node, 1U);
		if (poll) {
			out->pointer = flow_par_bytes(&e->img, node, 2U, &out->pointer_len);
		}
		out->credential =
		    flow_par_bytes(&e->img, node, poll ? 3U : 2U, &out->credential_len);
	}
	return 0;
}

/* ---- evaluation ---- */

static uint16_t first_node(const struct flow_image *img, uint8_t flow)
{
	return (flow == 0U) ? 0U : img->node_end[flow - 1U];
}

static void clear_fresh(struct flow_image *img, uint8_t flow)
{
	uint16_t c = (flow == 0U) ? 0U : img->cell_end[flow - 1U];

	for (; c < img->cell_end[flow]; c++) {
		img->cell[c].flags &= (uint8_t)(FLOW_CELL_VALID | FLOW_CELL_NONE);
	}
}

/* Annex rule 11: a later command of a node removes its earlier one and goes to the end. */
static void queue_effect(struct flow_engine *e, uint16_t n)
{
	const struct flow_rt_node *node = &e->img.node[n];
	struct flow_queued_fx *fx;
	uint8_t kept = 0U;

	for (uint8_t i = 0U; i < e->n_queued; i++) {
		if (e->queued[i].node != n) {
			e->queued[kept] = e->queued[i];
			kept++;
		}
	}
	/* one entry per fx node, so the limit of the fx nodes is the limit here */
	fx = &e->queued[kept];
	e->n_queued = (uint8_t)(kept + 1U);
	fx->node = n;
	fx->in[0] = *flow_node_in(&e->img, node, 0U);
	fx->in[1] = *flow_node_in(&e->img, node, 1U);
}

enum pass_kind { PASS_INPUT, PASS_TIMERS, PASS_INITIAL };
struct tick {
	uint32_t now_ms;
	enum pass_kind kind;
};

/*
 * One pass over one flow in topological order. A node runs when one of its inputs was emitted in
 * this pass, so each node runs at most once and no list of consumers is needed.
 */
static void pass(struct flow_engine *e, uint8_t flow, struct tick tick)
{
	for (uint16_t n = first_node(&e->img, flow); n < e->img.node_end[flow]; n++) {
		struct flow_rt_node *node = &e->img.node[n];

		if ((tick.kind == PASS_TIMERS) && flow_node_due(node, tick.now_ms)) {
			(void)flow_node_fire(&e->img, tick.now_ms, node);
		}
		if (flow_node_input(&e->img, tick.now_ms, node, tick.kind == PASS_INITIAL) ==
		    FLOW_EV_EFFECT) {
			queue_effect(e, n);
		}
	}
}

/* The commands of a flow that has a fault are dropped. */
static void run_effects(struct flow_engine *e, uint32_t now_ms)
{
	for (uint8_t i = 0U; i < e->n_queued; i++) {
		const struct flow_queued_fx *fx = &e->queued[i];

		if ((e->faults & bit(e->img.node[fx->node].flow)) == 0U) {
			struct flow_activation act = {
			    .img = &e->img, .node = fx->node, .in = {fx->in[0], fx->in[1]}};

			e->cfg.fx->run(e->cfg.user, &act, now_ms);
		}
	}
	e->n_queued = 0U;
}

int flow_engine_load_commit(struct flow_engine *e)
{
	if (e->phase != (uint8_t)PHASE_LOADING) {
		return -EPERM;
	}
	e->phase = (uint8_t)PHASE_RUNNING;
	e->n_queued = 0U;
	for (uint8_t flow = 0U; flow < e->img.n_flows; flow++) {
		for (uint16_t n = first_node(&e->img, flow); n < e->img.node_end[flow]; n++) {
			flow_node_start(&e->img, e->load_ms, &e->img.node[n]);
		}
		pass(e, flow, (struct tick){e->load_ms, PASS_INITIAL});
	}
	run_effects(e, e->load_ms);
	e->heartbeat = 1U;
	lock(e);
	e->open = true;
	unlock(e);
	return 0;
}

/* ---- inbox ---- */

/* The source of an id of the running image, or NULL. Under the lock. */
static struct flow_inbox_source *find_source(struct flow_engine *e, uint16_t source_id)
{
	uint8_t index = (uint8_t)(source_id & 0xFFU);

	if (!e->open || ((source_id >> 8) != e->generation) ||
	    (index >= (uint8_t)FLOW_SOURCES_MAX) || (e->source[index].kind == 0U)) {
		return NULL;
	}
	return &e->source[index];
}

static bool post_fits(uint8_t kind, const struct flow_value *v, uint8_t port)
{
	bool state =
	    (v->type == FLOW_T_STATE) && (v->num >= 0) && (v->num < (int32_t)FLOW_STATE_USER);
	bool text = (v->type == FLOW_T_TEXT) && (memchr(v->text, '\0', sizeof(v->text)) != NULL);

	switch (kind) {
	case FLOW_N_SRC_PUSH:
		return ((port == PUSH_STATE) && (state || text)) ||
		       ((port == PUSH_LEVEL) && (v->type == FLOW_T_NUMBER)) ||
		       ((port == PUSH_HEARTBEAT) && (v->type == FLOW_T_EVENT));
	case FLOW_N_SRC_POLL:
		return ((port == POLL_VALUE) && (v->type == FLOW_T_NUMBER)) ||
		       ((port == POLL_TEXT) && text);
	case FLOW_N_SRC_JENKINS:
		return (port == JENKINS_STATE) && (state || text);
	default: /* src.manual */
		return (port == 0U) && (v->type == FLOW_T_EVENT);
	}
}

/* Annex rule 6: true when the post is within the rate of its port. */
static bool within_rate(struct flow_inbox_source *src, const struct flow_post *post)
{
	uint8_t port = post->port;
	uint32_t produced_ms = post->value->produced_ms;
	uint32_t limit =
	    (src->kind == (uint8_t)FLOW_N_SRC_MANUAL) ? FLOW_RATE_MANUAL : FLOW_RATE_POSTS;

	if ((src->count[port] == 0U) ||
	    ((uint32_t)(produced_ms - src->window_ms[port]) >= FLOW_RATE_WINDOW_MS)) {
		src->window_ms[port] = produced_ms;
		src->count[port] = 0U;
	}
	if (src->count[port] >= limit) {
		return false;
	}
	src->count[port]++;
	return true;
}

static int queue_event(struct flow_engine *e, uint32_t produced_ms,
		       const struct flow_inbox_source *src, uint8_t port)
{
	uint8_t at;

	if (e->ring_len == N_QUEUE) {
		e->overruns++;
		e->overrun_flows |= src->flows;
		return -ENOSPC;
	}
	at = (uint8_t)(((uint32_t)e->ring_head + e->ring_len) % N_QUEUE);
	e->ring[at] = (struct flow_event){(uint8_t)(src - e->source), port, produced_ms};
	e->ring_len++;
	return 0;
}

static int take_post(struct flow_engine *e, struct flow_inbox_source *src,
		     const struct flow_post *post)
{
	const struct flow_value *v = post->value;
	uint8_t port = post->port;
	bool in_rate = within_rate(src, post);

	src->heard = true;
	if (v->type == FLOW_T_EVENT) {
		if (!in_rate) {
			e->coalesced++;
			return -EAGAIN;
		}
		return queue_event(e, v->produced_ms, src, port);
	}
	if (!in_rate || ((src->pending & bit(port)) != 0U)) {
		e->coalesced++;
	}
	src->pending |= bit(port);
	src->produced_ms[port] = v->produced_ms;
	if (v->type == FLOW_T_TEXT) {
		flow_copy(src->text, sizeof(src->text), v->text);
		src->named = true;
	} else {
		src->num[port] = v->num;
		src->named = src->named && (port != PUSH_STATE);
	}
	src->fails = 0U;
	src->bad = false;
	return 0;
}

int flow_engine_post(struct flow_engine *e, uint16_t source_id, const struct flow_post *posts,
		     size_t n)
{
	struct flow_inbox_source *src;
	int rc = 0;

	lock(e);
	src = find_source(e, source_id);
	if (src == NULL) {
		rc = -ENOENT;
	}
	for (size_t i = 0U; (i < n) && (rc == 0); i++) {
		rc = post_fits(src->kind, posts[i].value, posts[i].port) ? 0 : -EINVAL;
	}
	if (rc == 0) {
		for (size_t i = 0U; i < n; i++) {
			int one = take_post(e, src, &posts[i]);

			rc = (rc == 0) ? one : rc;
		}
	}
	unlock(e);
	return rc;
}

void flow_engine_post_error(struct flow_engine *e, uint16_t source_id)
{
	struct flow_inbox_source *src;

	lock(e);
	src = find_source(e, source_id);
	if ((src != NULL) && flow_is_poll(src->kind)) {
		src->heard = true;
		src->bad = true;
		src->fails = (uint8_t)(src->fails + ((src->fails < FLOW_ERRORS_MAX) ? 1U : 0U));
		/* a full queue raises the fault of the flow, so nothing is lost without a sign */
		(void)queue_event(e, 0U, src,
				  (src->kind == (uint8_t)FLOW_N_SRC_POLL) ? POLL_ERROR
									  : JENKINS_ERROR);
	}
	unlock(e);
}

/* ---- run ---- */

/* Writes one event into the cells of its source node. */
static void write_event(const struct flow_inbox_source *src, const struct flow_event *ev,
			struct flow_cell *out, uint32_t now_ms)
{
	if (!flow_is_poll(src->kind)) {
		flow_cell_emit(&out[ev->port], (struct flow_emit){1, ev->produced_ms, 0U});
		return;
	}
	flow_cell_emit(&out[ev->port], (struct flow_emit){1, now_ms, 0U});
	if (src->kind == (uint8_t)FLOW_N_SRC_POLL) {
		flow_cell_emit(&out[POLL_OK], (struct flow_emit){0, now_ms, 0U});
	}
	if (src->fails >= FLOW_ERRORS_MAX) {
		flow_cell_emit(
		    &out[(src->kind == (uint8_t)FLOW_N_SRC_POLL) ? POLL_STATE : JENKINS_STATE],
		    (struct flow_emit){(int32_t)FLOW_STATE_UNKNOWN, now_ms, 0U});
	}
}

/* Writes the pending values of a source into the cells of one of its nodes. */
static void write_values(struct flow_image *img, uint8_t flow, const struct flow_inbox_source *src,
			 struct flow_cell *out)
{
	bool failed = src->fails >= FLOW_ERRORS_MAX;
	bool first = (src->pending & bit(0U)) != 0U;
	bool second = (src->pending & bit(1U)) != 0U;
	int32_t state = src->named ? flow_image_state_id(img, flow, src->text) : src->num[0];

	if (src->kind == (uint8_t)FLOW_N_SRC_POLL) {
		uint32_t produced_ms = src->produced_ms[second ? POLL_TEXT : POLL_VALUE];

		if (first) {
			flow_cell_emit(&out[POLL_VALUE],
				       (struct flow_emit){src->num[0], src->produced_ms[0], 0U});
		}
		if (second) {
			flow_copy(img->text[out[POLL_TEXT].text], sizeof(src->text), src->text);
			flow_cell_emit(&out[POLL_TEXT], (struct flow_emit){0, produced_ms, 0U});
		}
		flow_cell_emit(&out[POLL_OK],
			       (struct flow_emit){src->bad ? 0 : 1, produced_ms, 0U});
		flow_cell_emit(&out[POLL_STATE],
			       (struct flow_emit){(failed || !second)
						      ? (int32_t)FLOW_STATE_UNKNOWN
						      : flow_image_state_id(img, flow, src->text),
						  produced_ms, 0U});
		return;
	}
	if (first) {
		flow_cell_emit(&out[PUSH_STATE],
			       (struct flow_emit){failed ? (int32_t)FLOW_STATE_UNKNOWN : state,
						  src->produced_ms[0], 0U});
	}
	if (second) {
		flow_cell_emit(&out[PUSH_LEVEL],
			       (struct flow_emit){src->num[1], src->produced_ms[1], 0U});
	}
}

struct cost {
	uint32_t start_us;
	uint32_t last_us;
};

/* Annex rule 8: the time of one pass goes to its flow. */
static void charge(struct flow_engine *e, struct cost *cost, uint8_t flow)
{
	uint32_t now_us = e->cfg.cost_us(e->cfg.user);
	uint32_t took_us = now_us - cost->last_us;

	cost->last_us = now_us;
	e->used_us[flow] += took_us;
	if (took_us > (uint32_t)CONFIG_LUMNAL_FLOW_EVENT_BUDGET_US) {
		e->faults |= bit(flow);
	}
}

/* One pass per flow that the source feeds. ev is NULL for the pending values. */
static void deliver(struct flow_engine *e, const struct flow_inbox_source *src,
		    const struct flow_event *ev, uint32_t now_ms, struct cost *cost)
{
	struct flow_image *img = &e->img;

	for (uint8_t flow = 0U; flow < img->n_flows; flow++) {
		if ((src->flows & (uint8_t)~e->faults & bit(flow)) != 0U) {
			clear_fresh(img, flow);
			for (uint16_t n = first_node(img, flow); n < img->node_end[flow]; n++) {
				struct flow_cell *out = &img->cell[img->node[n].out_cell];

				/* one push reaches every src.push node */
				if ((n == src->node) || ((src->kind == (uint8_t)FLOW_N_SRC_PUSH) &&
							 (img->node[n].type == src->kind))) {
					if (ev != NULL) {
						write_event(src, ev, out, now_ms);
					} else {
						write_values(img, flow, src, out);
					}
				}
			}
			pass(e, flow, (struct tick){now_ms, PASS_INPUT});
			charge(e, cost, flow);
		}
	}
}

static void run_timers(struct flow_engine *e, uint32_t now_ms, struct cost *cost)
{
	for (uint8_t flow = 0U; flow < e->img.n_flows; flow++) {
		bool due = false;

		for (uint16_t n = first_node(&e->img, flow); n < e->img.node_end[flow]; n++) {
			due = due || flow_node_due(&e->img.node[n], now_ms);
		}
		if (due && ((e->faults & bit(flow)) == 0U)) {
			clear_fresh(&e->img, flow);
			pass(e, flow, (struct tick){now_ms, PASS_TIMERS});
			charge(e, cost, flow);
		}
	}
}

/* Annex rule 7. stale stays set until the source is heard again, also over a wrap of the clock. */
static void check_heard(struct flow_engine *e, uint32_t now_ms)
{
	for (uint8_t i = 0U; i < (uint8_t)FLOW_SOURCES_MAX; i++) {
		struct flow_inbox_source *src = &e->source[i];

		if (src->heard) {
			src->heard = false;
			src->heard_ms = now_ms;
			src->stale = false;
		} else if ((src->kind != 0U) && (src->kind != (uint8_t)FLOW_N_SRC_MANUAL) &&
			   ((uint32_t)(now_ms - src->heard_ms) >= src->stale_after_ms)) {
			src->stale = true;
		} else {
			/* nothing to do */
		}
	}
}

/* Annex rule 8: a tick over its budget faults the flow that used the most time. */
static void check_tick(struct flow_engine *e, const struct cost *cost)
{
	uint8_t most = 0U;

	if ((cost->last_us - cost->start_us) <= (uint32_t)CONFIG_LUMNAL_FLOW_TICK_BUDGET_US) {
		return;
	}
	for (uint8_t flow = 1U; flow < e->img.n_flows; flow++) {
		if (e->used_us[flow] > e->used_us[most]) {
			most = flow;
		}
	}
	e->faults |= bit(most);
}

void flow_engine_run(struct flow_engine *e, uint32_t now_ms)
{
	struct cost cost;
	struct flow_inbox_source src;
	struct flow_event ev;
	uint8_t n_events;

	e->heartbeat++;
	if (e->phase != (uint8_t)PHASE_RUNNING) {
		return;
	}
	cost.start_us = e->cfg.cost_us(e->cfg.user);
	cost.last_us = cost.start_us;
	flow_clear(e->used_us, sizeof(e->used_us));
	lock(e);
	check_heard(e, now_ms);
	n_events = e->ring_len;
	unlock(e);
	/* each entry is copied under the lock and evaluated without it */
	for (uint8_t i = 0U; i < n_events; i++) {
		lock(e);
		ev = e->ring[e->ring_head];
		e->ring_head = (uint8_t)((e->ring_head + 1U) % N_QUEUE);
		e->ring_len--;
		src = e->source[ev.source];
		e->faults |= e->overrun_flows;
		unlock(e);
		deliver(e, &src, &ev, now_ms, &cost);
	}
	for (uint8_t i = 0U; i < (uint8_t)FLOW_SOURCES_MAX; i++) {
		lock(e);
		src = e->source[i];
		e->source[i].pending = 0U;
		e->faults |= e->overrun_flows;
		unlock(e);
		if (src.pending != 0U) {
			deliver(e, &src, NULL, now_ms, &cost);
		}
	}
	run_timers(e, now_ms, &cost);
	check_tick(e, &cost);
	run_effects(e, now_ms);
}

void flow_engine_status(const struct flow_engine *e, struct flow_status *out)
{
	flow_clear(out, sizeof(*out));
	lock(e);
	for (uint8_t i = 0U; i < (uint8_t)FLOW_SOURCES_MAX; i++) {
		out->src_error = out->src_error || (e->source[i].fails >= FLOW_ERRORS_MAX);
		out->src_stale = out->src_stale || e->source[i].stale;
	}
	out->faulted_flows = e->faults | e->overrun_flows;
	out->posts_coalesced = e->coalesced;
	out->overruns = e->overruns;
	unlock(e);
	out->fault = out->faulted_flows != 0U;
	out->load_failed = e->load_failed;
	out->heartbeat = e->heartbeat;
}
