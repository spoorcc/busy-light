/* SPDX-License-Identifier: Apache-2.0 */
#ifndef LUMNAL_WIFI_PORT_SIM_H
#define LUMNAL_WIFI_PORT_SIM_H

/* Before wifi_thread_start. A device without a network gets one, so that the user of the simulation
 * sees the light and not first the setup. Not with --new. */
void wifi_port_sim_set_up(void);

/* The panel changed a network: the link to it can be lost now. */
void wifi_port_sim_changed(void);

#endif /* LUMNAL_WIFI_PORT_SIM_H */
