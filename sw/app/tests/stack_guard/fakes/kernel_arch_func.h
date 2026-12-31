/* SPDX-License-Identifier: Apache-2.0 */
#pragma once
#include_next <kernel_arch_func.h>
struct arch_esf;
void z_riscv_custom_stack_guard_init(void);
void z_riscv_custom_stack_guard_disable(void);
void z_riscv_custom_stack_guard_enable(struct k_thread *thread);
bool z_riscv_custom_stack_guard_is_fault(struct arch_esf *esf);
void z_riscv_fatal_error(unsigned int reason, const struct arch_esf *esf);
