/* SPDX-License-Identifier: Apache-2.0 */
/* The simulation panel in the browser (plan 32, SYS-037; native_sim only). */
#ifndef LUMNAL_SIM_PANEL_H
#define LUMNAL_SIM_PANEL_H

/*
 * Call after power_cap_zephyr_init and before power_cap_zephyr_run. Registers the frame hook and
 * starts the HTTP server on 127.0.0.1. Returns 0, or -errno when the port is not free.
 */
int sim_panel_start(void);

/* Directly after power_cap_zephyr_init: gives the inputs of the source their levels. */
void sim_panel_connect(void);

#endif /* LUMNAL_SIM_PANEL_H */
