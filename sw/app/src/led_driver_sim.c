/* SPDX-License-Identifier: Apache-2.0 */
/* LED driver of the PC simulation (plan 32, SYS-037): gives each sent frame to the panel. */
#include "led_driver.h"
#include "sim/sim_state.h"

void led_driver_send(const struct led_rgb *frame, uint16_t n_led)
{
	sim_state_put_frame(frame, n_led);
}
