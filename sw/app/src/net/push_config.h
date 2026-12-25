/* SPDX-License-Identifier: Apache-2.0 */
/* Limits of the push receiver (SW-026, SYS-040; plan 36 section 5.3). Kconfig gives the values in
 * the firmware; the fallbacks are the same values for a host compile without Kconfig. */
#ifndef LUMNAL_PUSH_CONFIG_H
#define LUMNAL_PUSH_CONFIG_H

#ifndef CONFIG_LUMNAL_PUSH_REQUEST_MS
#define CONFIG_LUMNAL_PUSH_REQUEST_MS 3000
#endif
#ifndef CONFIG_LUMNAL_PUSH_RATE
#define CONFIG_LUMNAL_PUSH_RATE 10
#endif

#endif /* LUMNAL_PUSH_CONFIG_H */
