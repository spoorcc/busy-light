# Show your Teams status

This guide shows how Lumnal could show your Microsoft Teams status to the people near you.
This is the busy light use case.

:::{important}
**Not available yet, and only an idea.** No requirement is approved. No hardware exists, and the firmware
cannot use Wi-Fi. Nobody has tried this route.
:::

## How it could work

Lumnal asks Microsoft for your status itself. You need no program on your computer.

1. You sign in one time, with a code that Lumnal shows.
2. Lumnal asks for your status at a fixed interval.
3. Lumnal turns the status into a state and shows it.

Lumnal needs access to the Internet for this. Lumnal has no cloud service of its own.

Microsoft offers your status through the
[Graph presence call](https://learn.microsoft.com/en-us/graph/api/presence-get).
It needs a work or school account. Personal accounts are not supported.

:::{warning}
Your organization can block this sign-in method, and
[Microsoft advises to block it](https://learn.microsoft.com/en-us/entra/identity/conditional-access/concept-authentication-flows).
Ask your administrator before you rely on it.
:::

## What you would do

1. Connect Lumnal to your network, as in the [Jenkins guide](connect-jenkins.md#connect-lumnal-to-your-network).

2. Ask your administrator to register Lumnal with the permission `Presence.Read`.

3. On the Lumnal web page, select Teams.

4. Open the Microsoft address that the page shows, on your phone or computer.

5. Enter the code that the page shows.

6. Sign in with your work account.

7. Choose a colour for each state on the Lumnal web page.

The [device sign-in of Microsoft](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-device-code)
describes the code and the address.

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
- Lumnal keeps a sign-in token. On a prototype, a person with the unit and a USB cable can read it.
- When the sign-in ends, Lumnal shows a connection error. Then you sign in again.
