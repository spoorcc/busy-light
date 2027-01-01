/* SPDX-License-Identifier: Apache-2.0 */
/*
 * The simulation panel (plan 32 sections 4 and 5). The HTTP thread only stores requests in
 * sim_state; the frame hook applies them in the main loop, which owns led_out and the GPIO inputs.
 */
#include "sim_panel.h"

#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <strings.h>

#include <cmdline.h>
#include <mbedtls/platform_util.h>
#include <soc.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/net/http/server.h>
#include <zephyr/net/http/service.h>
#include <zephyr/net/socket.h>

#include "app_frame.h"
#include "cfg/cfg_service.h"
#include "flow_thread.h"
#include "net/identity.h"
#include "poll/poll_thread.h"
#include "power_cap_zephyr.h"
#include "sim_state.h"
#include "sim_wifi.h"
#include "web/jenkins_api.h"
#include "wifi/wifi_port_sim.h"

LOG_MODULE_REGISTER(sim_panel, LOG_LEVEL_INF);

#define PINS DT_NODELABEL(lumnal_pins)
#define ADDRESS "127.0.0.1"
#define PORT CONFIG_LUMNAL_SIM_PANEL_PORT
#define BODY_MAX 128U
#define ANSWER_MAX MAX(SIM_STATE_JSON_MAX, JENKINS_API_JSON_MAX)

static const struct gpio_dt_spec pin_cc = GPIO_DT_SPEC_GET(PINS, cc_ok_1a5_gpios);
static const struct gpio_dt_spec pin_hold = GPIO_DT_SPEC_GET(PINS, supply_ok_gpios);
static const struct gpio_dt_spec pin_fault = GPIO_DT_SPEC_GET(PINS, fault_n_gpios);
static const struct gpio_dt_spec pin_button = GPIO_DT_SPEC_GET(PINS, button_gpios);

/* ---- main loop side ---- */

/* The emulator takes the level of the pin, so an active-low input is inverted here. It sees an edge
 * only when the level changes, so setting it in each pass is harmless. */
static void set_pin(const struct gpio_dt_spec *pin, bool active)
{
	bool low_active = (pin->dt_flags & GPIO_ACTIVE_LOW) != 0U;
	int rc = gpio_emul_input_set(pin->port, pin->pin, (active != low_active) ? 1 : 0);

	if (rc != 0) {
		LOG_ERR("input %u: %d", (unsigned int)pin->pin, rc);
	}
}

static void set_source(const struct sim_inputs *inputs)
{
	set_pin(&pin_cc, inputs->cc_ok_1a5);
	set_pin(&pin_hold, inputs->hold_ok);
	set_pin(&pin_fault, inputs->fault_n);
}

static bool strong_charger; /* --strong-charger */

void sim_panel_connect(void)
{
	struct sim_inputs inputs;

	if (strong_charger) {
		sim_state_strong_charger();
	}
	sim_state_get_inputs(&inputs);
	set_source(&inputs);
}

static void add_options(void)
{
	static struct args_struct_t options[] = {
	    {.option = "strong-charger",
	     .is_switch = true,
	     .type = 'b',
	     .dest = &strong_charger,
	     .descript = "The charger offers 1.5 A or more from the start"},
	    ARG_TABLE_ENDMARKER};

	native_add_command_line_opts(options);
}
NATIVE_TASK(add_options, PRE_BOOT_1, 1);

static void on_pass(void *user, uint32_t now_ms)
{
	static struct led_rgb frame[CONFIG_LUMNAL_LED_COUNT];
	static uint32_t seq; /* of the test frame that waits for the flash limit */
	static uint32_t shown_seq;
	const struct frame_mux *mux = flow_thread_mux();
	const struct power_cap_ctx *pc = power_cap_zephyr_ctx();
	struct sim_status st;

	ARG_UNUSED(user);
	sim_state_get_inputs(&st.inputs);
	set_source(&st.inputs);
	set_pin(&pin_button, st.inputs.button);
	if (sim_state_take_test(frame, CONFIG_LUMNAL_LED_COUNT, &seq)) {
		flow_thread_test_frame(frame);
	} else if (!sim_state_test_on()) {
		flow_thread_test_frame(NULL);
	} else {
		/* the same test frame */
	}
	app_frame_pass(NULL, now_ms);
	if (memcmp(mux->safety.out.led, frame, sizeof(frame)) == 0) {
		shown_seq = seq;
	}
	st.preset = flow_thread_preset();
	st.rank = (uint32_t)mux->rank;
	st.held = mux->held;
	st.store = (uint32_t)cfg_service_state(CFG_SETTINGS);
	st.level = (uint32_t)power_cap_level(pc);
	st.budget_ua = power_cap_budget_ua(pc);
	st.backoff_s = pc->store.backoff_remaining_s;
	st.locked = power_cap_locked(pc);
	st.seq = shown_seq;
	sim_state_put_status(&st);
}

/* ---- HTTP side ---- */

/* The page gives the values that the network gives to the device (plan 30). */
static int on_push(char *json, size_t len)
{
	struct flow_value v = {.type = FLOW_T_TEXT, .produced_ms = k_uptime_get_32()};
	struct sim_push push = {0};
	uint8_t kind;

	if ((sim_state_parse_push(json, len, &push) != 0) ||
	    ((push.kind == SIM_PUSH_ERROR) && !push.jenkins)) {
		return -EINVAL; /* a push source has no failure */
	}
	kind = push.jenkins ? (uint8_t)FLOW_N_SRC_JENKINS : (uint8_t)FLOW_N_SRC_PUSH;
	sim_state_end_test();
	if (push.kind == SIM_PUSH_ERROR) {
		return flow_thread_post(kind, 0U, NULL);
	}
	if (push.kind == SIM_PUSH_LEVEL) {
		v.type = FLOW_T_NUMBER;
		v.num = push.level;
		return flow_thread_post(kind, 1U, &v);
	}
	if (strlen(push.state) >= sizeof(v.text)) {
		return -EINVAL;
	}
	(void)strcpy(v.text, push.state);
	return flow_thread_post(kind, 0U, &v);
}

static int on_flow(char *json, size_t len)
{
	const char *name = NULL;
	int rc = sim_state_parse_flow(json, len, &name);

	rc = (rc == 0) ? flow_thread_select(name) : rc;
	if (rc == 0) {
		sim_state_end_test();
		/* The light changes in all cases; the page shows from the state if the choice is
		 * not saved (plan 33 section 4.4). */
		int saved = cfg_service_set(CFG_SETTINGS, CFG_ID_FLOW, name, strlen(name));

		if (saved != 0) {
			LOG_WRN("flow %s is not saved: %d", name, saved);
		}
	}
	return rc;
}

static int on_flow_again(char *json, size_t len)
{
	ARG_UNUSED(json);
	ARG_UNUSED(len);
	sim_state_end_test();
	return 0;
}

/* What a sender needs (plan 36 section 4.6). Empty texts: there is no identity, so no receiver. */
static int push_info(char *json, size_t len)
{
	const struct identity_public *id = identity_get();

	return snprintf(json, len,
			"{\"url\":\"https://" CONFIG_LUMNAL_PUSH_ADDRESS ":%d" PUSH_PATH
			"\",\"token\":\"%s\",\"pin\":\"%s\"}",
			CONFIG_LUMNAL_PUSH_PORT, id->token, id->pin);
}

static int jenkins_info(char *json, size_t len)
{
	static struct poll_info info; /* only the HTTP thread */
	struct text_out t = {.to = json, .cap = len};

	poll_thread_info(&info);
	jenkins_api_info(&t, &info, cfg_service_state(CFG_CONNECTION));
	return text_fits(&t) ? (int)t.len : -ENOMEM;
}

static int jenkins_error(char *json, size_t len, int rc)
{
	return snprintf(json, len, "{\"error\":\"%s\"}", jenkins_api_error(rc));
}

static int on_jenkins(char *json, size_t len)
{
	static struct connection c; /* only the HTTP thread; it has the token until the end */
	int rc = jenkins_api_parse((const uint8_t *)json, len, &c);

	rc = (rc == 0) ? poll_thread_set(&c) : rc;
	mbedtls_platform_zeroize(&c, sizeof(c));
	return rc;
}

static int on_jenkins_remove(char *json, size_t len)
{
	ARG_UNUSED(json);
	ARG_UNUSED(len);
	return poll_thread_remove();
}

static int wifi_info(char *json, size_t len)
{
	struct wifi_info info;

	wifi_thread_info(&info);
	return sim_wifi_json(json, len, &info);
}

static int on_wifi(char *json, size_t len)
{
	int rc = sim_wifi_post(json, len);

	if (rc == 0) {
		wifi_port_sim_changed();
	}
	return rc;
}

/* The panel is for the PC of the developer: a page of another site must not reach it. The server
 * gives the headers only with the first part of a request. */
HTTP_SERVER_REGISTER_HEADER_CAPTURE(capture_host, "Host");
HTTP_SERVER_REGISTER_HEADER_CAPTURE(capture_type, "Content-Type");

static const char *header(const struct http_request_ctx *req, const char *name)
{
	for (size_t i = 0U; i < req->header_count; i++) {
		if (strcasecmp(req->headers[i].name, name) == 0) {
			return req->headers[i].value;
		}
	}
	return "";
}

static enum http_status check_headers(const struct http_request_ctx *req, bool post)
{
	const char *host = header(req, "Host");
	const char *type = header(req, "Content-Type");

	if ((strcmp(host, ADDRESS ":" STRINGIFY(CONFIG_LUMNAL_SIM_PANEL_PORT)) != 0) &&
	    (strcmp(host, "localhost:" STRINGIFY(CONFIG_LUMNAL_SIM_PANEL_PORT)) != 0)) {
		return HTTP_403_FORBIDDEN;
	}
	if (post && (strncasecmp(type, "application/json", strlen("application/json")) != 0)) {
		return HTTP_415_UNSUPPORTED_MEDIA_TYPE;
	}
	return HTTP_200_OK;
}

struct panel_resource {
	/* a fixed text (GET), or a text made now (GET), or the parser (POST), or the last two */
	const uint8_t *text;
	size_t text_len;
	int (*get)(char *json, size_t len);
	int (*post)(char *json, size_t len);
	/* the text of a refusal by the parser; NULL: none */
	int (*refusal)(char *json, size_t len, int rc);
	char *body; /* with one byte more than body_max; only with a parser */
	size_t body_max;
	/* one request at a time: the server refuses a second client of a resource with 409 */
	bool started;
	bool posting;
	enum http_status verdict;
	size_t len;
	char answer[ANSWER_MAX];
};

static void take_part(struct panel_resource *r, const struct http_request_ctx *req, bool post)
{
	if (!r->started) {
		r->started = true;
		r->len = 0U;
		r->verdict = check_headers(req, post);
		r->posting = post;
	}
	if (!r->posting || (r->verdict != HTTP_200_OK) || (req->data_len == 0U)) {
		return;
	}
	if (req->data_len > (r->body_max - r->len)) {
		r->verdict = HTTP_413_PAYLOAD_TOO_LARGE;
		return;
	}
	(void)memcpy(&r->body[r->len], req->data, req->data_len);
	r->len += req->data_len;
}

static void answer(struct panel_resource *r, struct http_response_ctx *rsp)
{
	int n = 0;

	if ((r->verdict == HTTP_200_OK) && r->posting) {
		r->body[r->len] = '\0';
		n = r->post(r->body, r->len);
		if (n < 0) {
			r->verdict = HTTP_400_BAD_REQUEST;
			n = (r->refusal != NULL) ? r->refusal(r->answer, sizeof(r->answer), n) : 0;
		} else {
			n = snprintf(r->answer, sizeof(r->answer), "{\"seq\":%d}", n);
		}
	} else if ((r->verdict == HTTP_200_OK) && (r->get != NULL)) {
		n = r->get(r->answer, sizeof(r->answer));
		if (n < 0) {
			r->verdict = HTTP_500_INTERNAL_SERVER_ERROR;
		}
	} else {
		/* a fixed text or a refusal */
	}
	rsp->status = r->verdict;
	rsp->final_chunk = true;
	if ((r->verdict == HTTP_200_OK) || (n > 0)) {
		rsp->body = (r->text != NULL) ? r->text : (const uint8_t *)r->answer;
		rsp->body_len = (r->text != NULL) ? r->text_len : (size_t)n;
	}
}

/* A body can have the token for Jenkins, so nothing of it stays (SW-029). */
static void end_request(struct panel_resource *r)
{
	if (r->posting) {
		mbedtls_platform_zeroize(r->body, r->body_max + 1U);
	}
	r->started = false;
	r->posting = false;
}

static int on_request(struct http_client_ctx *client, enum http_transaction_status status,
		      const struct http_request_ctx *req, struct http_response_ctx *rsp, void *user)
{
	struct panel_resource *r = user;

	if ((status == HTTP_SERVER_TRANSACTION_ABORTED) ||
	    (status == HTTP_SERVER_TRANSACTION_COMPLETE)) {
		end_request(r);
		return 0;
	}
	take_part(r, req, client->method == HTTP_POST);
	if (status == HTTP_SERVER_REQUEST_DATA_FINAL) {
		answer(r, rsp);
		end_request(r);
	}
	return 0;
}

static const uint8_t page_html[] = {
#include "panel.html.inc"
};
static const uint8_t layout_json[] = {
#include "led_layout.json.inc"
};

static struct panel_resource res_page = {.text = page_html, .text_len = sizeof(page_html)};
static struct panel_resource res_layout = {.text = layout_json, .text_len = sizeof(layout_json)};
static struct panel_resource res_frame = {.get = sim_state_frame_json};
static struct panel_resource res_push_info = {.get = push_info};

#define PANEL_POST(_name, _post)                                                                   \
	static char _name##_body[BODY_MAX + 1U];                                                   \
	static struct panel_resource _name = {                                                     \
	    .post = _post, .body = _name##_body, .body_max = BODY_MAX}

PANEL_POST(res_inputs, sim_state_post_inputs);
PANEL_POST(res_test, sim_state_post_test);
PANEL_POST(res_test_end, on_flow_again);
PANEL_POST(res_push, on_push);
PANEL_POST(res_flow, on_flow);

static char jenkins_body[JENKINS_API_BODY_MAX + 1U];
static struct panel_resource res_jenkins = {.get = jenkins_info,
					    .post = on_jenkins,
					    .refusal = jenkins_error,
					    .body = jenkins_body,
					    .body_max = JENKINS_API_BODY_MAX};
static char jenkins_remove_body[BODY_MAX + 1U];
static struct panel_resource res_jenkins_remove = {.post = on_jenkins_remove,
						   .refusal = jenkins_error,
						   .body = jenkins_remove_body,
						   .body_max = BODY_MAX};

static char wifi_body[BODY_MAX + 1U];
static struct panel_resource res_wifi = {
    .get = wifi_info, .post = on_wifi, .body = wifi_body, .body_max = BODY_MAX};

static uint16_t port = PORT;

#define PANEL_DETAIL(_name, _methods, _type)                                                       \
	static struct http_resource_detail_dynamic _name##_detail = {                              \
	    .common = {.type = HTTP_RESOURCE_TYPE_DYNAMIC,                                         \
		       .bitmask_of_supported_http_methods = (_methods),                            \
		       .content_type = _type},                                                     \
	    .cb = on_request,                                                                      \
	    .user_data = &_name}

PANEL_DETAIL(res_page, BIT(HTTP_GET), "text/html; charset=utf-8");
PANEL_DETAIL(res_layout, BIT(HTTP_GET), "application/json");
PANEL_DETAIL(res_frame, BIT(HTTP_GET), "application/json");
PANEL_DETAIL(res_push_info, BIT(HTTP_GET), "application/json");
PANEL_DETAIL(res_inputs, BIT(HTTP_POST), "application/json");
PANEL_DETAIL(res_test, BIT(HTTP_POST), "application/json");
PANEL_DETAIL(res_test_end, BIT(HTTP_POST), "application/json");
PANEL_DETAIL(res_push, BIT(HTTP_POST), "application/json");
PANEL_DETAIL(res_flow, BIT(HTTP_POST), "application/json");
PANEL_DETAIL(res_jenkins, BIT(HTTP_GET) | BIT(HTTP_POST), "application/json");
PANEL_DETAIL(res_wifi, BIT(HTTP_GET) | BIT(HTTP_POST), "application/json");
PANEL_DETAIL(res_jenkins_remove, BIT(HTTP_POST), "application/json");

HTTP_SERVICE_DEFINE(sim_panel, ADDRESS, &port, CONFIG_HTTP_SERVER_MAX_CLIENTS, 4, NULL, NULL, NULL);
HTTP_RESOURCE_DEFINE(panel_page, sim_panel, "/", &res_page_detail);
HTTP_RESOURCE_DEFINE(panel_layout, sim_panel, "/layout.json", &res_layout_detail);
HTTP_RESOURCE_DEFINE(panel_frame, sim_panel, "/frame", &res_frame_detail);
HTTP_RESOURCE_DEFINE(panel_push_info, sim_panel, "/push-info", &res_push_info_detail);
HTTP_RESOURCE_DEFINE(panel_inputs, sim_panel, "/inputs", &res_inputs_detail);
HTTP_RESOURCE_DEFINE(panel_test, sim_panel, "/test", &res_test_detail);
HTTP_RESOURCE_DEFINE(panel_test_end, sim_panel, "/test/end", &res_test_end_detail);
HTTP_RESOURCE_DEFINE(panel_push, sim_panel, "/push", &res_push_detail);
HTTP_RESOURCE_DEFINE(panel_flow, sim_panel, "/flow", &res_flow_detail);
HTTP_RESOURCE_DEFINE(panel_jenkins, sim_panel, "/jenkins", &res_jenkins_detail);
HTTP_RESOURCE_DEFINE(panel_wifi, sim_panel, "/wifi", &res_wifi_detail);
HTTP_RESOURCE_DEFINE(panel_jenkins_remove, sim_panel, "/jenkins/remove",
		     &res_jenkins_remove_detail);

/* The server retries for ever when it cannot bind, and an older simulation on the port would answer
 * in its place. So the port is tried once here. SO_REUSEADDR as the server: closed connections of
 * an earlier run do not count, a listening process does. */
static int check_port(void)
{
	struct net_sockaddr_in addr = {.sin_family = NET_AF_INET, .sin_port = net_htons(PORT)};
	int one = 1;
	int rc = 0;
	int fd = zsock_socket(NET_AF_INET, NET_SOCK_STREAM, NET_IPPROTO_TCP);

	if (fd < 0) {
		return -errno;
	}
	(void)zsock_inet_pton(NET_AF_INET, ADDRESS, &addr.sin_addr);
	if ((zsock_setsockopt(fd, ZSOCK_SOL_SOCKET, ZSOCK_SO_REUSEADDR, &one, sizeof(one)) != 0) ||
	    (zsock_bind(fd, (struct net_sockaddr *)&addr, sizeof(addr)) != 0)) {
		rc = -errno;
	}
	(void)zsock_close(fd);
	return rc;
}

int sim_panel_start(void)
{
	int rc = check_port();

	if (rc != 0) {
		LOG_ERR("port %d is not free (%d): is another simulation running?", PORT, rc);
		return rc;
	}
	power_cap_zephyr_set_frame_hook(on_pass, NULL);
	rc = http_server_start();
	if (rc == 0) {
		LOG_INF("simulation panel: http://" ADDRESS ":%d/", PORT);
	}
	return rc;
}
