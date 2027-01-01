/* SPDX-License-Identifier: Apache-2.0 */
/* One register on the ESP32-C6, with the bits of soc/esp32c6/register/soc/pcr_reg.h. */
#pragma once
#define PCR_ASSIST_CONF_REG CLK
#define PCR_ASSIST_CLK_EN   (1U << 0)
#define PCR_ASSIST_RST_EN   (1U << 1)
