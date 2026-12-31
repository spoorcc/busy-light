/* SPDX-License-Identifier: Apache-2.0 */
#pragma once
#include <stdint.h>
enum fake_reg { ENA, CLR, RLS, SP_MIN, SP_MAX, SP_PC, CLK, RST, REGS };
extern uint32_t fake_regs[REGS];
#define REG_WRITE(r, v)	  (fake_regs[r] = (v))
#define REG_READ(r)	  (fake_regs[r])
#define REG_SET_BIT(r, b) (fake_regs[r] |= (b))
#define REG_CLR_BIT(r, b) (fake_regs[r] &= ~(b))
#define ASSIST_DEBUG_CORE_0_INTR_ENA_REG     ENA
#define ASSIST_DEBUG_CORE_0_INTR_CLR_REG     CLR
#define ASSIST_DEBUG_CORE_0_INTR_RLS_REG     RLS
#define ASSIST_DEBUG_CORE_0_SP_MIN_REG	     SP_MIN
#define ASSIST_DEBUG_CORE_0_SP_MAX_REG	     SP_MAX
#define ASSIST_DEBUG_CORE_0_SP_PC_REG	     SP_PC
#define ASSIST_DEBUG_CORE_0_SP_SPILL_MIN_ENA (1U << 8)
