# Show your Teams status on Lumnal

:::{important}
**Not available yet.** The requirement [SYS-055](repo:docs/requirements/system.md) is a draft. The steps show the
intended design. Try the [live web interface demo](../explanation/web-interface-flow.md).
:::

## Choose a route

::::{container} panel-row

:::{figure} ../_art/teams/00-ask.svg
:alt: Lumnal sends a question to Microsoft. Microsoft sends your Teams status back.

**Ask.** Lumnal asks Microsoft. It needs your work account.
:::

:::{figure} ../_art/teams/00-tell.svg
:alt: A server sends your Teams status to Lumnal. Lumnal does not ask.

**Tell.** A server on your network sends your status.
:::

::::

## Route 1: Lumnal asks Microsoft

**Screen path:** Sign in → Status → Sources → Microsoft Teams. See [the flow of the screens](../explanation/web-interface-flow.md#screens-and-their-next-steps).

::::{container} screen-flow

:::{figure} ../_art/flow/03-sources.png
:alt: The Sources screen with three tiles: Jenkins, Push and Teams. The Teams tile is marked Later.

Tap **Teams**. The tile is marked **Later**: not available yet.
:::

:::{figure} ../_art/flow/06-microsoft-teams.png
:alt: The Microsoft Teams screen with an empty code field and a dimmed Sign in button.

The **Sign in** button is dimmed. Teams sign-in is not available yet.
:::

::::

:::{warning}
Your organization can block this sign-in. Ask your administrator first.
:::

::::{container} panel-row

:::{figure} ../_art/teams/a1-admin.svg
:alt: An administrator registers Lumnal with the permission Presence.Read, marked with a tick.

Ask your administrator to allow `Presence.Read`. Lumnal needs no other permission.
:::

:::{figure} ../_art/teams/a2-teams.svg
:alt: The Lumnal web page shows a list. A finger taps Teams.

Tap **Teams** under **Sources**. Lumnal opens the **Microsoft Teams** screen.
:::

:::{figure} ../_art/teams/a3-code.svg
:alt: The Lumnal web page shows a code. A phone shows the Microsoft address and a field for the code.

Open the Microsoft address. Enter the code from the Lumnal web page.
:::

:::{figure} ../_art/teams/a4-signin.svg
:alt: A phone shows the work account sign-in of Microsoft. A closed lock marks the sign-in.

Sign in with your work account. You sign in one time.
:::

::::

## Route 2: A server tells Lumnal

**Screen path:** Sign in → Status → Sources → Push from a server → Sources. See [the flow of the screens](../explanation/web-interface-flow.md#screens-and-their-next-steps).

::::{container} screen-flow

:::{figure} ../_art/flow/03-sources.png
:alt: The Sources screen with three tiles: Jenkins, Push and Teams.

Tap **Push**.
:::

:::{figure} ../_art/flow/05-push-from-a-server.png
:alt: The Push screen with a masked token, Show and Copy buttons, and a Done button.

Tap **Copy**. Tap **Done**. Lumnal returns to **Sources**.
:::

::::

:::{warning}
The token is a password. Store it as a secret on your server.
:::

::::{container} panel-row

:::{figure} ../_art/teams/b1-token.svg
:alt: The key from the Lumnal web page goes into a secret store on your server.

Tap **Push** under **Sources**. Tap **Copy**. Store the token on your server.
:::

:::{figure} ../_art/teams/b2-state.svg
:alt: Your server sends a state to Lumnal when your Teams status changes.

When your status changes, send the state. For example: `{"state": "failure"}`.
:::

:::{figure} ../_art/teams/b3-heartbeat.svg
:alt: Your server sends a short message to Lumnal more often than every 5 minutes.

Send `{"heartbeat": true}` more often than every 5 minutes.
:::

::::

Tap **Done**. Lumnal returns to **Sources**.

Microsoft cannot send to Lumnal directly. Its
[change notifications](https://learn.microsoft.com/en-us/graph/change-notifications-delivery-webhooks)
need a public address. Lumnal is only on your local network.

## The states

This mapping is a proposal. The colours are the defaults of [SYS-061](../reference/requirements/system.md#sys-061-predefined-flows). Change them on the **Appearance** screen. The demo shows the heading **Colours**.

| Teams availability | State | Default |
|---|---|---|
| Available | `success` | green |
| Busy, in a call, in a meeting, do not disturb | `failure` | red, blinking |
| Away | `unstable` | yellow |
| Offline, unknown | `unknown` | white, dim |

::::{container} status-row

:::{figure} ../_art/status/teams-available.gif
:alt: Available: green, steady

**Available**
:::

:::{figure} ../_art/status/teams-busy.gif
:alt: Busy: red, blinking

**Busy**
:::

:::{figure} ../_art/status/teams-away.gif
:alt: Away: yellow, steady

**Away**
:::

:::{figure} ../_art/status/teams-offline.gif
:alt: Offline: white, dimmed to 20 percent

**Offline**
:::

::::

## Keep in mind

- Your light shows your status to everyone who can see it.
- Lumnal keeps the sign-in. Sign in again when the connection is lost.

<!-- requirements:start -->

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [SYS-055](../reference/requirements/system.md#sys-055-teams-status-on-the-ring) Teams status on the ring
- [SYS-061](../reference/requirements/system.md#sys-061-predefined-flows) Predefined flows

<!-- requirements:end -->
