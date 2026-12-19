# The Lumnal web interface: flow of the screens

This page shows how the screens of the Lumnal web interface connect. Use the live demo to click through them.

:::{important}
**Design prototype, not the device.** The screens show a design. No firmware exists. The requirements of the web
interface are [drafts](repo:docs/requirements/system.md) (SYS-014, SYS-015, SYS-016). Names and screens can change.
:::

## Live demo

Start on the flow of the screens. Click a frame to open a screen. Click **Flow** at the top to come back.

```{raw} html
<iframe class="live-demo" src="../_static/web/index.html#flow" title="Live demo: flow of the Lumnal web interface"
        loading="lazy" style="width:100%;height:700px;border:1px solid #d6d3c9;border-radius:12px;background:#f4f3ee"></iframe>
```

[Open the demo in a new tab](../_static/web/index.html#flow).

## The ring

The ring uses the two arches of the board. Each arch has 16 LEDs. A gap sits at the connector and another at the radio module.
The setup page and the web interface use the same LED positions. A connection error shows both arches in grey with a red gap.

## Screens and their next steps

| Screen | Purpose | Leads to | Requirement |
|---|---|---|---|
| Sign in | Enter the Lumnal web password | Status | SYS-016 |
| Status | Show the current state and the time of the last valid update | Sources, Appearance, Settings | SYS-015 |
| Sources | Choose where Lumnal gets the state | Jenkins job, Push from a server, Microsoft Teams | SYS-006, SYS-007, SYS-040 |
| Jenkins job | Enter the address, job, user name, API token and poll interval | Sources (after **Save**) | SYS-006, SYS-007 |
| Push from a server | Show the access token that a server uses | Sources | SYS-004, SYS-040 |
| Microsoft Teams | Sign-in code for Teams. Not available yet | Sources | SYS-055 (Draft) |
| Appearance | Set the colour and the pattern of each state | Status | SYS-002, SYS-061 |
| Settings | Set the device name and the brightness. Open **Advanced** for certificates | Status | SYS-015, SYS-039 |

## Route 1: Lumnal asks Jenkins

1. Sign in.
2. On **Status**, open **Sources**.
3. Tap **Jenkins job**.
4. Enter the address with `https://`. Lumnal shows a warning for `http://`.
5. Enter the job, the user name and the API token.
6. Set the poll interval. The default is 30 seconds.
7. Tap **Save**. Lumnal returns to **Sources**.

## Route 2: Jenkins tells Lumnal

1. On **Sources**, tap **Push from a server**.
2. Copy the access token. Store it as a secret on the server.
3. The server sends each state to Lumnal. See the [Jenkins guide](../how-to/connect-jenkins.md#route-2-jenkins-tells-lumnal).

## The ring follows the appearance

The **Status** screen shows the ring with the appearance of the current state.
A change on **Appearance** changes the ring at once.
**Reset to defaults** restores the appearance of SYS-061.

| State | Default colour | Default pattern |
|---|---|---|
| unknown | white, 20 % brightness | steady |
| building | blue | rotate |
| success | green | steady |
| unstable | yellow | steady |
| failure | red | blink at 1 Hz |
| aborted | purple | steady |

## What the demo does not show

- It does not show the device. The ring pattern of the device is not defined yet.

- It does not show the flow editor. The editor is the second increment of plan 30.

- It does not connect to Jenkins or Microsoft. All values are examples. The token is a demo value and is not a real token.

- The Microsoft Teams screen is a proposal. SYS-055 is not approved.
