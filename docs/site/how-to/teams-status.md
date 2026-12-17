# Show your Teams status

This guide shows how Lumnal could show your Microsoft Teams status to the people near you.
This is the busy light use case.

:::{important}
**Not available yet, and only an idea.** No program for Teams exists, and no requirement is approved.
No hardware exists, and the firmware cannot use Wi-Fi. Nobody has tried this route.
:::

## How it could work

Lumnal does not sign in to Teams. A program on your computer does this:

1. It asks Microsoft for your own status.
2. It turns the status into a Lumnal state.
3. It sends the state to Lumnal over your network.

Microsoft offers your status through the
[Graph presence call](https://learn.microsoft.com/en-us/graph/api/presence-get).
It needs a work or school account. Personal accounts are not supported.

## What you would do

1. Connect Lumnal to your network, as in the [Jenkins guide](connect-jenkins.md#connect-lumnal-to-your-network).

2. Register the program for your organization. It needs the permission `Presence.Read`.
   Your administrator may have to allow this.

3. Copy the access token from the Lumnal web page into the program.

4. Start the program and sign in with your work account.

5. Choose a colour for each state on the Lumnal web page.

## The suggested states

Lumnal has no states for Teams. This idea uses its build states:

| Your Teams status | Lumnal state | Suggested colour |
|---|---|---|
| Available | `success` | green |
| Busy, in a call or meeting, presenting, focusing, do not disturb | `failure` | red |
| Away, be right back | `unstable` | amber |
| Offline, unknown | `unknown` | your choice |

## Keep in mind

- Your light shows your status to everyone who can see it.
- The program must send the state at least every 5 minutes, or Lumnal shows an error.
- The light stops changing when your computer sleeps. Lumnal then shows the error.
