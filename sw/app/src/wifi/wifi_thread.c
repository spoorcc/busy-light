/* SPDX-License-Identifier: Apache-2.0 */
/* See wifi_thread.h. Order of locks: this one, then that of the poll, the settings or the flow. */
#include "wifi_thread.h"

#include <errno.h>
#include <stdio.h>
#include <string.h>

#include <mbedtls/platform_util.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/net/hostname.h>
#include <zephyr/net/net_ip.h>

#include "cfg/cfg_service.h"
#include "event_log.h"
#include "flow_thread.h"
#include "net/identity.h"
#include "net/net_server.h"
#include "net/setup_net.h"
#include "poll/poll_thread.h"
#include "supervision.h"
#include "wifi_store.h"

LOG_MODULE_REGISTER(wifi, LOG_LEVEL_INF);

#define TICK_MS 500U
#define SAVE_LOOK_MS 50U /* the settings are being saved */
#define DNS_AGAIN_MS 5000U
#define DNS_LOOK_MS 50U	      /* the setup network is on: a wait for a question and for an event */
#define SCAN_MS 15000U	      /* a scan without an end is over */
#define SETUP_NET 0xC0A80400U /* 192.168.4.0/24, that of the setup network */
#define NET_MASK_24 0xFFFFFF00U

struct message {
	struct wifi_step step;
	uint32_t attempt; /* 0: it belongs to no join */
};
K_MSGQ_DEFINE(queue, sizeof(struct message), 16, 4);

static K_MUTEX_DEFINE(lock);
static K_THREAD_STACK_DEFINE(stack, CONFIG_LUMNAL_WIFI_STACK);
static struct k_thread thread;

/* Under the lock. */
static struct wifi_plan plan;
static struct wifi_net nets[WIFI_NETS_MAX];
static size_t net_count;
static struct wifi_setup form; /* zero without a form */
static bool form_used;	       /* from the form to the end of its try */
static bool scan_wanted;
static bool scanning;
static uint32_t scan_ms;
static struct wifi_login stored; /* the network in the settings; empty: none */

/* Only the thread. */
static const struct wifi_port *port;
static uint32_t attempt;
static bool ap_on;
static bool dns_on; /* the name server of the setup network */
static uint32_t dns_ms;
static bool online;	/* the network of the user is in use */
static uint32_t served; /* the address that the server and the poll know */
static bool saving;	/* the settings have the form, but it is not saved yet */

static void take(void) { (void)k_mutex_lock(&lock, K_FOREVER); }
static void give(void) { (void)k_mutex_unlock(&lock); }

/* ---- any thread ---- */

void wifi_thread_event(enum wifi_event e, uint32_t of)
{
	const struct message m = {{WI_RADIO, e}, of};

	/* A full queue: the time limits of the plan and look_at_address find the loss. */
	(void)k_msgq_put(&queue, &m, K_NO_WAIT);
}

static int post(enum wifi_input in)
{
	const struct message m = {{in, WE_NONE}, 0U};

	return (k_msgq_put(&queue, &m, K_NO_WAIT) == 0) ? 0 : -EBUSY;
}

/* A name has one place, with its best signal. The weakest network goes when the list is full. */
void wifi_thread_found(const struct wifi_net *net)
{
	size_t at = 0U;
	size_t end;

	if (net->ssid[0] == '\0') {
		return; /* it hides its name */
	}
	take();
	for (end = 0U; end < net_count; end++) {
		if (strcmp(nets[end].ssid, net->ssid) == 0) {
			break;
		}
	}
	while ((at < end) && (nets[at].rssi >= net->rssi)) {
		at++;
	}
	/* else the name is there with a better signal */
	if ((end == net_count) || (nets[end].rssi < net->rssi)) {
		if (end == net_count) {
			net_count = MIN(net_count + 1U, WIFI_NETS_MAX);
			end = MIN(end, WIFI_NETS_MAX - 1U);
		}
		if (at < WIFI_NETS_MAX) {
			(void)memmove(&nets[at + 1U], &nets[at], (end - at) * sizeof(nets[0]));
			nets[at] = *net;
		}
	}
	give();
}

size_t wifi_thread_nets(struct wifi_net *to, size_t cap)
{
	size_t n;

	take();
	n = MIN(cap, net_count);
	(void)memcpy(to, nets, n * sizeof(nets[0]));
	give();
	return n;
}

void wifi_thread_info(struct wifi_info *to)
{
	*to = (struct wifi_info){0};
	take();
	to->state = plan.state;
	/* a form waits for the thread: the reason is that of the try before it */
	if (!form_used || ((plan.state != W_SETUP) && (plan.state != W_ONLINE))) {
		to->reason = plan.reason;
	}
	(void)strcpy(to->ssid, form_used ? form.login.ssid : stored.ssid);
	to->scanning = scanning || scan_wanted;
	give();
	to->address = port->address();
	(void)snprintf(to->host, sizeof(to->host), "%s.local", identity_get()->host);
}

int wifi_thread_scan(void)
{
	int rc = -EBUSY;

	take();
	if (!scan_wanted && !scanning && ((plan.state == W_SETUP) || (plan.state == W_ONLINE))) {
		scan_wanted = true;
		rc = 0;
	}
	give();
	(void)post(WI_TICK); /* only to be soon */
	return rc;
}

/* A form is taken only in this state, and one at a time. */
static int take_form(const struct wifi_setup *s, enum wifi_state in, enum wifi_input input)
{
	int rc = -EBUSY;

	take();
	if ((plan.state == in) && !form_used) {
		rc = post(input);
		if (rc == 0) {
			form = *s;
			form_used = true;
		}
	}
	give();
	return rc;
}

int wifi_thread_setup(const struct wifi_login *l, const char *web_password)
{
	struct wifi_setup s = {.login = *l};
	int rc = -EINVAL;

	if ((wifi_record_check(l) == WF_GOOD) && web_password_ok(web_password)) {
		rc = wifi_store_prepare(&s, web_password);
	}
	rc = (rc == 0) ? take_form(&s, W_SETUP, WI_FORM) : rc;
	mbedtls_platform_zeroize(&s, sizeof(s));
	return rc;
}

int wifi_thread_change(const struct wifi_login *l)
{
	struct wifi_setup s = {.login = *l};
	int rc = (wifi_record_check(l) == WF_GOOD) ? take_form(&s, W_ONLINE, WI_CHANGE) : -EINVAL;

	mbedtls_platform_zeroize(&s, sizeof(s));
	return rc;
}

bool wifi_thread_button(void)
{
	bool again = false;

	take();
	switch (plan.state) {
	case W_IDLE: /* after a fault the plan ignores it */
	case W_SETUP:
		(void)post(WI_BUTTON);
		break;
	case W_TRY:
	case W_SAVE:
	case W_DONE:
		break;
	default:
		again = true;
		break;
	}
	give();
	return again;
}

int wifi_thread_setup_done(void)
{
	int rc;

	take();
	rc = (plan.state == W_DONE) ? post(WI_DONE) : -EBUSY;
	give();
	return rc;
}

/* ---- the thread ---- */

static bool report(const char *what, int rc)
{
	if ((rc != 0) && (rc != -EBUSY)) { /* busy: a wait after a fault that the log has */
		LOG_ERR("radio, %s: %d", what, rc);
	}
	return rc == 0;
}

static void drop_form(void)
{
	take();
	mbedtls_platform_zeroize(&form, sizeof(form));
	form_used = false;
	give();
}

static void open_dns(void)
{
	dns_ms = k_uptime_get_32();
	dns_on = report("name server", setup_dns_open(port->ap_iface()));
}

static void setup_network(bool on)
{
	const struct identity_public *id = identity_get();
	int rc;

	if (on == ap_on) {
		return; /* a phone that is on it must not lose it */
	}
	rc = port->ap(on ? id->ssid : NULL, on ? id->passphrase : NULL);
	(void)report("setup network", rc);
	ap_on = on && (rc == 0);
	if (ap_on) {
		open_dns();
		net_server_mode(NET_SETUP, port->ap_iface(), setup_net_address());
	} else {
		setup_dns_close();
		net_server_mode(NET_OFF, NULL, 0U);
	}
}

static void begin_scan(void)
{
	int rc;

	take();
	scan_wanted = false;
	scanning = true;
	scan_ms = k_uptime_get_32();
	net_count = 0U;
	give();
	rc = port->scan();
	(void)report("scan", rc);
	if (rc != 0) {
		take();
		scanning = false;
		give();
	}
}

/* A join that cannot start ends at the time limit of the plan. */
static void join(const struct wifi_login *l)
{
	attempt = (attempt == UINT32_MAX) ? 1U : (attempt + 1U);
	(void)report("join", port->join(l, attempt));
}

/* The step that waits for the form is over without a save. */
static void put_old_back(bool setup)
{
	if (saving) {
		saving = false;
		if (setup) {
			wifi_store_remove();
		} else {
			(void)wifi_store_save_network(&stored);
		}
	}
	drop_form();
}

static void do_step(struct wifi_step step);

static void save(void)
{
	bool setup = plan.state == W_SAVE;
	int rc = setup ? wifi_store_save_setup(&form) : wifi_store_save_network(&form.login);

	saving = rc == 0;
	if (rc != 0) {
		LOG_ERR("the network is not saved: %d", rc);
		do_step((struct wifi_step){WI_NOT_SAVED, WE_NONE});
	} else if (setup && ((net_ntohl(port->address()) & NET_MASK_24) == SETUP_NET)) {
		do_step((struct wifi_step){WI_SAME_NET, WE_NONE});
	} else {
		/* look_at_save goes on */
	}
}

static void serve(void)
{
	served = port->address();
	net_server_mode(NET_LAN, NULL, served);
	poll_thread_online(true, port->time_server());
}

static void act(enum wifi_action action)
{
	switch (action) {
	case WA_SETUP:
		put_old_back(true);
		(void)report("leave", port->join(NULL, 0U));
		setup_network(true);
		begin_scan();
		break;
	case WA_JOIN_NEW:
		online = false;
		poll_thread_online(false, 0U);
		if (!ap_on) {
			net_server_mode(NET_OFF, NULL, 0U);
		}
		join(&form.login);
		break;
	case WA_SAVE:
		save();
		break;
	case WA_JOIN:
		put_old_back(false);
		join(&stored);
		break;
	case WA_ONLINE:
		setup_network(false);
		serve();
		online = true;
		event_log_add(EV_JOINED);
		break;
	case WA_OFFLINE:
		setup_network(false);
		net_server_mode(NET_OFF, NULL, 0U);
		poll_thread_online(false, 0U);
		if (online) {
			event_log_add(EV_LOST);
		}
		online = false;
		break;
	case WA_STOP:
		setup_network(false);
		(void)report("off", port->off());
		break;
	default: /* WA_NONE */
		break;
	}
}

static void do_step(struct wifi_step step)
{
	enum wifi_state before;
	enum wifi_action action;

	take();
	before = plan.state;
	action = wifi_plan_step(&plan, step, k_uptime_get_32());
	if (plan.state != before) {
		LOG_INF("state %d, reason %d", (int)plan.state, (int)plan.reason);
	}
	give();
	act(action);
}

static void look_at_save(void)
{
	enum cfg_service_state state = cfg_service_state(CFG_SETTINGS);

	if (!saving || (state == CFG_PENDING)) {
		return;
	}
	if ((state == CFG_SAVED) || (state == CFG_FULL)) {
		saving = false;
		take();
		stored = form.login;
		give();
		drop_form();
		do_step((struct wifi_step){WI_SAVED, WE_NONE});
	} else {
		do_step((struct wifi_step){WI_NOT_SAVED, WE_NONE});
	}
}

/* An event that did not fit in the queue must not leave the device "online" for ever. The router
 * can also give another address while the link stays (P3 of plan 39). */
static void look_at_address(void)
{
	uint32_t address = port->address();

	if (((plan.state == W_ONLINE) || (plan.state == W_DONE)) && (address == 0U)) {
		do_step((struct wifi_step){WI_RADIO, WE_LOST});
	} else if (online && (address != served)) {
		LOG_INF("a new address");
		serve();
	} else {
		/* it is the same */
	}
}

static void look_at_scan(void)
{
	bool begin;

	take();
	scanning = scanning && ((k_uptime_get_32() - scan_ms) < SCAN_MS);
	begin = scan_wanted;
	give();
	if (begin) {
		begin_scan();
	}
}

static void take_message(void)
{
	struct message m = {{WI_TICK, WE_NONE}, 0U};
	uint32_t wait_ms = saving ? SAVE_LOOK_MS : TICK_MS;

	if (ap_on) {
		setup_dns_wait((k_msgq_num_used_get(&queue) == 0U) ? DNS_LOOK_MS : 0U);
		wait_ms = 0U;
	}
	(void)k_msgq_get(&queue, &m, K_MSEC(wait_ms));
	if ((m.attempt != 0U) && (m.attempt != attempt)) {
		return; /* late, of an old join */
	}
	if ((m.step.in == WI_RADIO) && (m.step.event == WE_SCAN_DONE)) {
		take();
		scanning = false;
		give();
	}
	do_step(m.step);
}

static void run(void *from, void *b, void *c)
{
	enum wifi_action action;

	ARG_UNUSED(b);
	ARG_UNUSED(c);
	take();
	action = wifi_plan_start(&plan, (enum wifi_start)POINTER_TO_UINT(from), k_uptime_get_32());
	give();
	supervision_alive(
	    SV_WIFI); /* it is watched from here, also in the first call of the radio */
	act(action);
	for (;;) {
		flow_thread_pattern_wifi(wifi_plan_pattern(&plan, k_uptime_get_32()));
		supervision_alive(SV_WIFI);
		take_message();
		port->pass();
		if (ap_on && !port->ap_there()) {
			setup_network(false); /* a fault of the radio; below it comes back */
		}
		look_at_save();
		look_at_address();
		look_at_scan();
		if ((plan.state == W_SETUP) && !ap_on) {
			setup_network(true); /* it failed: again */
		}
		if (ap_on && !dns_on && ((k_uptime_get_32() - dns_ms) >= DNS_AGAIN_MS)) {
			open_dns();
		}
	}
}

void wifi_thread_start(void)
{
	enum wifi_start from;

	/* as after a power-on; only a test starts the thread again */
	(void)k_msgq_purge(&queue);
	drop_form();
	scan_wanted = false;
	ap_on = false;
	online = false;
	saving = false;
	port = wifi_port_get();
#if defined(CONFIG_NET_HOSTNAME_DYNAMIC)
	(void)report("name", net_hostname_set(identity_get()->host, strlen(identity_get()->host)));
#endif
	from = wifi_store_load(&stored);
	if ((from == WB_EMPTY) && (identity_get()->passphrase[0] == '\0')) {
		from = WB_FAULT; /* no setup network without its passphrase */
	}
	LOG_INF("start %d", (int)from);
	(void)k_thread_create(&thread, stack, K_THREAD_STACK_SIZEOF(stack), run,
			      UINT_TO_POINTER((uint32_t)from), NULL, NULL,
			      CONFIG_LUMNAL_WIFI_PRIORITY, 0U, K_NO_WAIT);
	(void)k_thread_name_set(&thread, "wifi");
}
