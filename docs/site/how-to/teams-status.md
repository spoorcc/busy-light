# Show your Teams status

This guide shows how Lumnal could show your Microsoft Teams status to the people near you.
This is the busy light use case.

:::{important}
**Not available yet, and only an idea.** No requirement is approved. No hardware exists, and the firmware
cannot use Wi-Fi. Nobody has tried this route.
:::

## Choose how the status arrives

- **Lumnal asks Microsoft.** It needs access to the Internet and your sign-in.
- **A server pushes to Lumnal.** It needs a server that can read your status and reach Lumnal.

Both ways need no program on your computer.

## Let Lumnal ask Microsoft


1. You sign in one time, with a code that Lumnal shows.
2. Lumnal asks for your status at a fixed interval.
3. Lumnal turns the status into a state and shows it.

Lumnal has no cloud service of its own.

Microsoft offers your status through the
[Graph presence call](https://learn.microsoft.com/en-us/graph/api/presence-get).
It needs a work or school account. Personal accounts are not supported.

:::{warning}
Your organization can block this sign-in method, and
[Microsoft advises to block it](https://learn.microsoft.com/en-us/entra/identity/conditional-access/concept-authentication-flows).
Ask your administrator before you rely on it.
:::

### What you would do

1. Connect Lumnal to your network, as in the [Jenkins guide](connect-jenkins.md#connect-lumnal-to-your-network).

2. Ask your administrator to register Lumnal with the permission `Presence.Read`.

3. On the Lumnal web page, select Teams.

4. Open the Microsoft address that the page shows, on your phone or computer.

5. Enter the code that the page shows.

6. Sign in with your work account.

7. Choose a colour for each state on the Lumnal web page.

The [device sign-in of Microsoft](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-device-code)
describes the code and the address.

## Let a server push your status

Lumnal accepts a state from any sender that has its access token. Your organization could run such a server.

1. Copy the access token from the Lumnal web page to the server.

2. Let the server send the state when your status changes, as in the
   [Jenkins guide](connect-jenkins.md#let-jenkins-tell-lumnal). For example:

   ```json
   {"state": "failure"}
   ```

3. Let the server send the heartbeat at least every 5 minutes.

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

| Your Teams status | Lumnal state | Colour | Picture |
|---|---|---|---|
| Available | `success` | green | ![Available: green](../_art/status/teams-available.gif) |
| Busy | `failure` | red | ![Busy: red](../_art/status/teams-busy.gif) |
| Away | `unstable` | amber | ![Away: amber](../_art/status/teams-away.gif) |
| Offline | `unknown` | grey (proposal) | ![Offline: grey](../_art/status/teams-offline.gif) |

## Keep in mind

- Your light shows your status to everyone who can see it.
- When Lumnal asks Microsoft, it keeps a sign-in token. On a prototype, a person with the unit and a USB cable can read it.
- When the sign-in ends, Lumnal shows a connection error. Then you sign in again.
