/* SPDX-License-Identifier: Apache-2.0 */
/*
 * What the Wi-Fi thread does next (SW-030, SYS-012, SYS-018; ADR-0039; plan 39 section 4.2): the
 * table of states, without a radio, a thread or a clock. Pure C.
 */
#ifndef LUMNAL_WIFI_PLAN_H
#define LUMNAL_WIFI_PLAN_H

#include <stdbool.h>
#include <stdint.h>

#include "device_pattern.h"

#define WIFI_SETUP_MS 600000U /* the setup network without a form or a button press */
#define WIFI_JOIN_MS 30000U   /* from the start of a join to an address */
#define WIFI_SAVE_MS 10000U
#define WIFI_DONE_MS 300000U /* the setup network stays, so that the phone sees the result */
#define WIFI_LOST_MS 30000U  /* then the ring shows the loss */

enum wifi_event {
	WE_NONE,
	WE_SCAN_DONE,
	WE_AP_UP,
	WE_JOINED,
	WE_REFUSED,
	WE_NOT_FOUND,
	WE_ADDRESS,
	WE_LOST
};

enum wifi_state {
	W_IDLE,
	W_SETUP,
	W_TRY,
	W_SAVE,
	W_DONE,
	W_JOIN,
	W_ONLINE,
	W_LOST,
	W_CHANGE,
	W_CHANGE_SAVE
};

/* What the settings had at the start. */
enum wifi_start { WB_EMPTY, WB_CONFIGURED, WB_FAULT };

enum wifi_input {
	WI_TICK,
	WI_RADIO, /* with the event */
	WI_FORM,
	WI_DONE,
	WI_CHANGE,
	WI_BUTTON,
	WI_SAVED,
	WI_NOT_SAVED,
	WI_SAME_NET /* the new network has the addresses of the setup network */
};

enum wifi_action {
	WA_NONE,
	WA_SETUP,    /* the access point is on, the station is off */
	WA_JOIN_NEW, /* join the network that waits for its save */
	WA_SAVE,
	WA_JOIN, /* join the stored network */
	WA_ONLINE,
	WA_OFFLINE,
	WA_STOP /* the radio is off */
};

enum wifi_reason { WR_NONE, WR_REFUSED, WR_NOT_FOUND, WR_NO_ADDRESS, WR_TIMEOUT, WR_NOT_SAVED };

struct wifi_step {
	enum wifi_input in;
	enum wifi_event event; /* counts only with WI_RADIO */
};

struct wifi_plan {
	uint32_t now_ms; /* of the last step */
	enum wifi_state state;
	enum wifi_reason reason;
	uint32_t since_ms; /* the start of the time limit of the state */
	uint32_t lost_ms;
	uint8_t tries; /* since the loss */
	bool fault;
	bool was_lost; /* a join after a loss */
	bool joined;
	bool link_lost; /* in the present join */
	bool same_net;
};

enum wifi_action wifi_plan_start(struct wifi_plan *p, enum wifi_start from, uint32_t now_ms);

/* At least one time in a second with WI_TICK. */
enum wifi_action wifi_plan_step(struct wifi_plan *p, struct wifi_step step, uint32_t now_ms);

enum device_pattern wifi_plan_pattern(const struct wifi_plan *p, uint32_t now_ms);

#endif /* LUMNAL_WIFI_PLAN_H */
