# Show your Teams status

This guide shows how Lumnal could show your Microsoft Teams status to the people near you.
This is the busy light use case.

:::{important}
**Not available yet, and only an idea.** No requirement is approved. No hardware exists, and the firmware
cannot use Wi-Fi. Nobody has tried this route.
:::

Do the [setup tutorial](../tutorials/set-up-lumnal.md) first. Both routes need no program on your computer.

## Choose how the status arrives

::::{container} panel-row

:::{figure} ../_art/teams/00-ask.svg
:alt: Lumnal sends a question to Microsoft. Microsoft sends your Teams status back.

**Lumnal asks Microsoft.** It needs access to the Internet and your sign-in.
:::

:::{figure} ../_art/teams/00-tell.svg
:alt: A server sends your Teams status to Lumnal. Lumnal does not ask.

**A server pushes to Lumnal.** It needs a server that can read your status and reach Lumnal.
:::

::::

## Let Lumnal ask Microsoft

Lumnal has no cloud service of its own. Microsoft offers your status through the
[Graph presence call](https://learn.microsoft.com/en-us/graph/api/presence-get).
It needs a work or school account. Personal accounts are not supported.

:::{warning}
Your organization can block this sign-in method, and
[Microsoft advises to block it](https://learn.microsoft.com/en-us/entra/identity/conditional-access/concept-authentication-flows).
Ask your administrator before you rely on it.
:::

::::{container} panel-row

:::{figure} ../_art/teams/a1-admin.svg
:alt: An administrator registers Lumnal with the permission Presence.Read, marked with a tick.

Ask your administrator to register Lumnal with the permission `Presence.Read`.
:::

:::{figure} ../_art/teams/a2-teams.svg
:alt: The Lumnal web page shows a list. A finger taps Teams.

On the Lumnal web page, select Teams.
:::

:::{figure} ../_art/teams/a3-code.svg
:alt: The Lumnal web page shows a code. A phone shows the Microsoft address and a field for the code.

Open the Microsoft address that the page shows, on your phone or computer. Enter the code that the page shows.
:::

:::{figure} ../_art/teams/a4-signin.svg
:alt: A phone shows the work account sign-in of Microsoft. A closed lock marks the sign-in.

Sign in with your work account. You sign in one time.
:::

:::{figure} ../_art/teams/a5-colours.svg
:alt: Four colours, one for each Teams state. A finger taps a colour for Lumnal.

Choose a colour for each state on the Lumnal web page. Lumnal then asks for your status at a fixed interval.
:::

::::

The [device sign-in of Microsoft](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-device-code)
describes the code and the address.

## Let a server push your status

Lumnal accepts a state from any sender that has its access token. Your organization could run such a server.

::::{container} panel-row

:::{figure} ../_art/teams/b1-token.svg
:alt: The key from the Lumnal web page goes into a secret store on your server.

Copy the access token from the Lumnal web page to the server.
:::

:::{figure} ../_art/teams/b2-state.svg
:alt: Your server sends a state to Lumnal when your Teams status changes.

Let the server send the state when your status changes, as in the [Jenkins guide](connect-jenkins.md#let-jenkins-tell-lumnal). For example: `{"state": "failure"}`.
:::

:::{figure} ../_art/teams/b3-heartbeat.svg
:alt: Your server sends a short message to Lumnal at least every 5 minutes.

Let the server send the heartbeat at least every 5 minutes.
:::

::::

Microsoft cannot send to Lumnal directly. Its
[notifications](https://learn.microsoft.com/en-us/graph/change-notifications-delivery-webhooks)
need a public address, and Lumnal is only on your local network.

## The suggested states

Lumnal has no states for Teams. This idea uses its build states:

| Your Teams status | Lumnal state | Suggested colour |
|---|---|---|
| Available | `success` | green |
| Busy, in a call or meeting, presenting, focusing, do not disturb | `failure` | red |
| Away, be right back | `unstable` | amber |
| Offline, unknown | `unknown` | your choice |

### How the suggested colours look

:::{important}
**A proposal.** The colours are the suggestion of this page, not a requirement, and the Teams status has no
animation. The pictures show the ring of 36 LEDs as a schematic, not the board.
:::

::::{container} status-row

:::{figure} ../_art/status/teams-available.gif
:alt: Available: green

**Available.** State `success`. Green.
:::

:::{figure} ../_art/status/teams-busy.gif
:alt: Busy: red

**Busy.** State `failure`. Red.
:::

:::{figure} ../_art/status/teams-away.gif
:alt: Away: amber

**Away.** State `unstable`. Amber.
:::

:::{figure} ../_art/status/teams-offline.gif
:alt: Offline: grey

**Offline.** State `unknown`. Grey (proposal).
:::

::::

## Keep in mind

- Your light shows your status to everyone who can see it.
- When Lumnal asks Microsoft, it keeps a sign-in token. On a prototype, a person with the unit and a USB cable can read it.
- When the sign-in ends, Lumnal shows a connection error. Then you sign in again.
