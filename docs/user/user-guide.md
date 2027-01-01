# User Guide

- **Status:** Draft (assistant, 2026-12-26). Not tested on a device or by a person (TC-397), only in the PC simulation
- **Applies to:** firmware with Wi-Fi, not released. Hardware and mechanical revision: TBD
- **Source requirements:** SYS-003, SYS-004, SYS-007, SYS-010, SYS-014 to SYS-018, SYS-034, SYS-039, SYS-041

Before you use this guide, do the [setup](installation.md).

## What the ring shows about Lumnal itself

These patterns are about the device. The status of your work comes from the flow that you select.

| Ring | Meaning | What you do |
|---|---|---|
| One white LED at the top | Lumnal starts | Wait |
| One white LED at the top and one at the bottom | Lumnal is not set up, and the setup network is off | Press the button for 5 seconds |
| Rainbow on the full ring, slowly dim and bright | The setup network is on | Do the [setup](installation.md) |
| The same, with a dark gap at the bottom and a red LED in it | Lumnal could not join the network | Read the reason on the setup page |
| A white arc that turns | Lumnal connects to the network | Wait |
| Full ring, steady white | Lumnal is connected during setup | Select **Finish** on the setup page |
| Two amber LEDs at the top and two at the bottom, steady | Lumnal lost its network, or it has a fault in its memory | See [Troubleshooting](troubleshooting.md) |
| Each second LED red, steady | You hold the button long enough for a factory reset | Release to reset, or hold on to cancel |

## Use the button

The function starts when you **release** the button.

| Hold the button | Function |
|---|---|
| Less than 1 second | The light goes off or on |
| 1 to 5 seconds | Nothing |
| 5 to 10 seconds | Set up again. The ring shows the rainbow |
| 10 to 20 seconds | Factory reset. The ring shows each second LED in red |
| More than 20 seconds | Nothing |

After a restart, the light is always on.

## Set up Lumnal again

Do this procedure when you forgot the Lumnal password, or when you move Lumnal to another place.
Lumnal forgets the Wi-Fi network and the Lumnal password. It keeps the Jenkins connection, the push token, its name and the flow.

1. Hold the button until the ring shows the rainbow (5 seconds).
2. Release the button.

   Expected result: Lumnal starts again and shows the rainbow.
3. Do the [setup](installation.md).

## Do a factory reset

> **CAUTION:** A factory reset removes all your settings, passwords and tokens. You cannot get them back.

Do this procedure before you give Lumnal to another person.

1. Hold the button until each second LED is red (10 seconds).
2. Release the button.

   Expected result: Lumnal starts again and shows the rainbow. The password on the label stays the same.
3. If you used Jenkins, remove the token of Lumnal in Jenkins.
4. If you used the plugin, remove the line for this Lumnal from its script.

You can also do a factory reset on the page **Name and password** of the web interface.

## Use the web interface

Open the address of Lumnal in a browser and enter the Lumnal password.
After five wrong passwords, a new browser must wait 60 seconds. A browser that you used before can still log in.

| Page | What you can do |
|---|---|
| **Light** | Switch the light, set the maximum brightness, and select the flow |
| **Jenkins** | Connect Lumnal to a job on a Jenkins server |
| **Messages from a server** | Make a push token, so that a server can change the light |
| **Wi-Fi** | Change to another network |
| **Name and password** | Change the name or the password, or do a factory reset |
| **Address and events** | Read the address, the fingerprint and the last events |

## Make a push token

A server needs the push token to change the light.

> **NOTE:** The old push token stops at once. Change it in all servers that use it.

1. Open **Messages from a server**.
2. Select **Make a new token**.

   Expected result: the page shows a command with the new push token.
3. Select **Copy the command**.

   > **NOTE:** Lumnal shows the push token only one time.
4. Store the push token in your server. Do not put it in a file that other people can read.

> **NOTE:** Lumnal can refuse a message when many messages arrive at the same time. Set your server to send a refused message again.

## Show the builds of a Jenkins server

Lumnal can show Jenkins builds in two ways. Select the one that you need:

| What you want to see | What to do |
|---|---|
| One job, or one branch of a pipeline | Use the page **Jenkins** of the web interface |
| The builds of one build agent, or all jobs of a team | Install a plugin on the Jenkins server |

The plugin sends the messages for all jobs. You do not change a job or a Jenkinsfile.

**Before you start:** ask the administrator of the Jenkins server. Only an administrator can install the plugin.

1. Open **Light**.
2. Select the flow `default-status`.
3. [Make a push token](#make-a-push-token).
4. Do the steps of [Show a Jenkins build on Lumnal](../site/how-to/connect-jenkins.md#for-all-jobs-with-a-plugin).
5. Start a build.

   Expected result: the ring shows a blue arc that turns. When the build ends, the ring shows the result.

| Ring | Result of the build |
|---|---|
| Blue, turns | The build runs |
| Green, steady | Success |
| Yellow, steady | Unstable |
| Red, blinks | Failure |
| Purple, steady | Aborted |
| White, dim | Not known |

**If it does not work:** see [Troubleshooting](troubleshooting.md).

## Change the Wi-Fi network

1. Open **Wi-Fi**.
2. Select the new network.
3. Enter its password.
4. Select **Change the network**.
5. Connect the phone or computer to the new network.
6. Open the address of Lumnal again.

   Expected result: the web interface opens.

**If it does not work:** connect to the old network. Lumnal goes back to it when it cannot join the new one.

## Update the firmware

Do the steps of [Update the firmware](../site/how-to/update-the-firmware.md). Your settings stay.
