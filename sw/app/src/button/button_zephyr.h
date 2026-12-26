/* SPDX-License-Identifier: Apache-2.0 */
/* The pin of the button and what its functions do (SYS-017; plan 39 section 4.7). */
#ifndef LUMNAL_BUTTON_ZEPHYR_H
#define LUMNAL_BUTTON_ZEPHYR_H

#include <stdint.h>

/* 0 or a negative errno: the device works without its button. */
int button_zephyr_init(void);
/* In each pass of the main loop. */
void button_zephyr_step(uint32_t now_ms);

#endif /* LUMNAL_BUTTON_ZEPHYR_H */
