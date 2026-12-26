/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Runs on the PC side of the simulation, just before CONFIG_NATIVE_SIM_REBOOT starts the program
 * again: without this the ports of the old run stay open and the new one cannot use them.
 */
#include <fcntl.h>
#include <unistd.h>

#include <nsi_tasks.h>

#define FIRST 3 /* after the standard streams */
#define LAST 1024

static void close_at_restart(void)
{
	for (int fd = FIRST; fd < LAST; fd++) {
		(void)fcntl(fd, F_SETFD, FD_CLOEXEC); /* fails for a number that is not in use */
	}
}

NSI_TASK(close_at_restart, ON_EXIT_POST, 1);
