# Show your Teams status on Lumnal

This guide shows how to set up Lumnal to show your Microsoft Teams status on the ring. This is the busy light use case.

:::{important}
**Not available yet, and only a plan.** The requirement [SYS-055](repo:docs/requirements/system.md) is a draft.
No hardware exists, and the firmware cannot use Wi-Fi yet.

The steps show the intended design. Names and screens can change. Try the
[live web interface demo](../explanation/web-interface-flow.md) to see the screens.
:::

## What you need

- Lumnal, connected to your Wi-Fi network. See the [setup tutorial](../tutorials/set-up-lumnal.md).
- A phone or a computer with a web browser.
- A work or school Microsoft account. Personal accounts are not supported.
- About 10 minutes, and the help of your administrator.

No program on your computer is needed. Lumnal has no cloud service of its own.

## Choose how the status arrives

Lumnal supports two routes. Choose one.

::::{container} panel-row

:::{figure} ../_art/teams/00-ask.svg
:alt: Lumnal sends a question to Microsoft. Microsoft sends your Teams status back.

**Lumnal asks Microsoft.** Lumnal needs Internet access and your sign-in.
:::

:::{figure} ../_art/teams/00-tell.svg
:alt: A server sends your Teams status to Lumnal. Lumnal does not ask.

**A server pushes to Lumnal.** A server must read your status and reach Lumnal on your network.
:::

::::

## Route 1: Lumnal asks Microsoft

Lumnal reads your presence from Microsoft with the
[Graph presence call](https://learn.microsoft.com/en-us/graph/api/presence-get).
It signs in with the [device sign-in of Microsoft](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-device-code).

:::{warning}
Your organization can block this sign-in method. Microsoft advises to block it in some cases.
Ask your administrator before you rely on it.
:::

### Step 1: Ask your administrator to register Lumnal

::::{container} panel-row

:::{figure} ../_art/teams/a1-admin.svg
:alt: An administrator registers Lumnal with the permission Presence.Read, marked with a tick.

Ask your administrator to register Lumnal with the permission `Presence.Read`. Lumnal asks for no other permission.
:::

::::

### Step 2: Select Microsoft Teams

::::{container} panel-row

:::{figure} ../_art/teams/a2-teams.svg
:alt: The Lumnal web page shows a list. A finger taps Teams.

Open **Sources** in the Lumnal web interface. Tap **Microsoft Teams**.
:::

::::

### Step 3: Enter the sign-in code

::::{container} panel-row

:::{figure} ../_art/teams/a3-code.svg
:alt: The Lumnal web page shows a code. A phone shows the Microsoft address and a field for the code.

The Lumnal web page shows a code. Open the Microsoft sign-in address on your phone or computer. Enter the code.
:::

:::{figure} ../_art/teams/a4-signin.svg
:alt: A phone shows the work account sign-in of Microsoft. A closed lock marks the sign-in.

Sign in with your work account. You sign in one time. Lumnal keeps the sign-in.
:::

::::

The format of the code is not defined yet. The Lumnal web page shows the code in the same place.

### Step 4: Check the status

After the sign-in, Lumnal asks for your status at a fixed interval. When your availability changes, the ring changes
within 60 seconds. This interval is a draft value.

When the sign-in ends or Microsoft refuses it, the ring shows the connection error. Then sign in again.

## Route 2: A server pushes your status

A server that you control sends each change to Lumnal. Lumnal accepts a state from any sender that has the access
token. The server sends the state as in the [Jenkins guide](connect-jenkins.md#route-2-jenkins-tells-lumnal).

:::{warning}
The access token is a password. Store it as a secret on your server. Do not write it in plain text.
:::

::::{container} panel-row

:::{figure} ../_art/teams/b1-token.svg
:alt: The key from the Lumnal web page goes into a secret store on your server.

Open **Sources**, then **Push from a server**. Copy the access token. Store it as a secret on your server.
:::

:::{figure} ../_art/teams/b2-state.svg
:alt: Your server sends a state to Lumnal when your Teams status changes.

When your Teams status changes, send the state. For example: `{"state": "failure"}`.
:::

:::{figure} ../_art/teams/b3-heartbeat.svg
:alt: Your server sends a short message to Lumnal more often than every 5 minutes.

Send `{"heartbeat": true}` more often than every 5 minutes. Lumnal shows the stale indication after 5 minutes without a message.
:::

::::

Microsoft cannot send to Lumnal directly. Its
[change notifications](https://learn.microsoft.com/en-us/graph/change-notifications-delivery-webhooks)
need a public address. Lumnal is only on your local network. A server on your network must read your status instead.

## The states on the ring

Lumnal has no states for Teams. The Teams availability maps to the six states of Lumnal. This mapping is a proposal.

| Your Teams availability | Lumnal state | Default appearance |
|---|---|---|
| Available | `success` | green, steady |
| Busy, in a call, in a meeting, presenting, focusing, do not disturb | `failure` | red, blinking once per second |
| Away, be right back | `unstable` | yellow, steady |
| Offline, unknown | `unknown` | white, 20 % brightness |

The default appearance is the approved table of SYS-061. You can change it for each state under **Appearance**.
The pictures show the ring of 36 LEDs as a schematic, not the board.

::::{container} status-row

:::{figure} ../_art/status/teams-available.gif
:alt: Available: green, steady

**Available.** Green, steady.
:::

:::{figure} ../_art/status/teams-busy.gif
:alt: Busy: red, blinking

**Busy.** Red, blinking once per second.
:::

:::{figure} ../_art/status/teams-away.gif
:alt: Away: yellow, steady

**Away.** Yellow, steady.
:::

:::{figure} ../_art/status/teams-offline.gif
:alt: Offline: white, dimmed to 20 percent

**Offline.** White, dimmed to 20 %.
:::

::::

## Keep in mind

- Your light shows your status to everyone who can see it.
- When Lumnal asks Microsoft, it keeps a sign-in. Anyone with the unit and a USB cable could read stored data on a prototype.
- When the sign-in ends, the ring shows the connection error. Sign in again to continue.
