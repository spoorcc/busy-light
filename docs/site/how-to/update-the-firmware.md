# Update the firmware

:::{important}
**Not available yet.** No hardware exists. These steps were run on a development board, not on Lumnal.
:::

Install a new firmware from the web interface. Your settings, your network and your Lumnal password stay.

**Time:** 3 minutes. **Tools:** a phone or a computer in the same network as Lumnal. **Before you start:** get the firmware file and your Lumnal password.

:::{warning}
This firmware is a test version. Each person can make a firmware file that it accepts. Install only a file from a person that you trust.
:::

## Install a firmware file

:::{caution}
Do not remove the power during the update. Lumnal is made to continue after a loss of power, but tests with real power cuts are not done yet.
:::

1. Log in to the web interface.
2. Select **Firmware**.

   Expected result: the page shows the version that runs, with 8 digits behind it.
3. Select **Firmware file**, and select the file. Its name ends with `.bin`.
4. Enter your Lumnal password.
5. Select **Install the firmware**.

   Expected result: the ring shows 8 steady white points, and the page shows the progress. This takes about 1 minute.
6. Keep the page open until it shows the login.

   Expected result: Lumnal starts again. It has no connection for about 25 seconds.
7. Log in again.

   Expected result: the page says that Lumnal tries this firmware.
8. Wait 30 seconds.

   Expected result: the message goes away, and the page shows the new version. **Address and events** shows **New firmware installed**.

:::{note}
The light shows no new state during the update. The button does nothing until the new firmware stays.
:::

## What Lumnal does with a bad file

Lumnal checks the file before it uses it. The page shows the reason if Lumnal refuses the file, and the old firmware continues.

| Message on the page | What you can do |
|---|---|
| This is not a firmware file, or it is damaged. | Get the file again |
| The file is damaged. Get it again. | Get the file again |
| The file has no valid signature. | Do not use this file. Ask the person who made it |
| This firmware is not for Lumnal. | Select another file |
| This firmware is for other hardware. | Get the file for your Lumnal |
| This firmware is too old. It cannot read your settings. | Use a newer file |
| This file is too large for Lumnal. | Select another file |
| Lumnal already has this firmware. | Do nothing |
| The update took too long. Try again near your router. | Move Lumnal nearer to the router. Try again |

## What Lumnal does with a firmware that does not work

A new firmware must work for 20 seconds without a fault. If it does not, Lumnal installs the old firmware again. This takes about 1 minute, and you do nothing.

The page **Firmware** then says that the new firmware does not run. Your settings stay.

- After such a fault, the light can show the default flow. Remove the power and connect it again to see your flow.
- After 3 of these faults in 10 minutes, the light stays at its lowest level. Remove the power and connect it again.

:::{caution}
Lumnal keeps a firmware that has worked for 20 seconds. If a fault comes later, Lumnal does not go back by itself. Install another file. If the web interface does not stay open, only a USB cable and a computer can repair Lumnal.
:::

## If it does not work

| What you see | What to do |
|---|---|
| The page has no connection for more than 2 minutes | Make sure that your router works. Then open the page again |
| The page says that Lumnal cannot begin an update now | Wait 1 minute and try again |
| You closed the page during the upload | Wait 1 minute. Start again with step 1 |

See also [Troubleshooting](repo:docs/user/troubleshooting.md).
