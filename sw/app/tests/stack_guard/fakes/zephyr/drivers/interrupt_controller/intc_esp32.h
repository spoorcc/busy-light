/* SPDX-License-Identifier: Apache-2.0 */
#pragma once
#define ESP_INTR_FLAG_LEVEL3 (1 << 3)
#define ESP_INTR_FLAG_EDGE   (1 << 9)
#define ESP_INTR_FLAG_IRAM   (1 << 10)
typedef void *intr_handle_t;
int esp_intr_alloc(int source, int flags, void (*handler)(void *), void *arg, intr_handle_t *handle);
int esp_intr_get_intno(intr_handle_t handle);
