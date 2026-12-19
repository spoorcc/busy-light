# Show a Jenkins build on Lumnal

This guide shows how to set up Lumnal to show the state of one Jenkins job on the ring.

:::{important}
**Not available yet.** No hardware exists, and the firmware cannot use Wi-Fi yet. The steps follow
[draft requirements](repo:docs/requirements/system.md) and the
[live web interface demo](../explanation/web-interface-flow.md). Names and screens can change.
:::

## What you need

- Lumnal, connected to your Wi-Fi network. See the [setup tutorial](../tutorials/set-up-lumnal.md).
- A phone or a computer with a web browser.
- A Jenkins job and a Jenkins user name that may read the job.
- About 15 minutes.

## Choose how the state arrives

Lumnal supports two routes. Choose one.

::::{container} panel-row

:::{figure} ../_art/jenkins/00-ask.svg
:alt: Lumnal sends a question to the Jenkins server. The server sends the build state back.

**Lumnal asks Jenkins.** Use this route when Lumnal can reach your Jenkins server. You do not change the job.
:::

:::{figure} ../_art/jenkins/00-tell.svg
:alt: The Jenkins server sends the build state to Lumnal. Lumnal does not ask.

**Jenkins tells Lumnal.** Use this route for a faster change. You add steps to the job.
:::

::::

## Route 1: Lumnal asks Jenkins

Lumnal reads the last build of the job at a fixed interval. It uses the Jenkins JSON API of the job.

:::{warning}
With a plain `http` address, your user name and API token cross the network in clear text.
Use an `https` address.
:::

::::{container} panel-row

:::{figure} ../_art/jenkins/ax-https.svg
:alt: An open lock with a cross marks the http address. A closed lock with a tick marks the https address.

Use an `https` address. Do not use an `http` address.
:::

::::

### Step 1: Create an API token

::::{container} panel-row

:::{figure} ../_art/jenkins/a1-token.svg
:alt: A Jenkins server gives a key. The key stands for an API token.

Create an API token for your Jenkins user. Copy the token. Jenkins shows it one time.
:::

::::

### Step 2: Select the Jenkins preset

::::{container} panel-row

:::{figure} ../_art/jenkins/a2-preset.svg
:alt: The Lumnal web page shows a list of presets. A finger taps the Jenkins preset.

Open **Sources** in the Lumnal web interface. Tap **Jenkins job**.
:::

::::

### Step 3: Enter the job details

::::{container} panel-row

:::{figure} ../_art/jenkins/a3-fields.svg
:alt: The Lumnal web page shows four fields: address, job, user name and API token.

Enter the address of your Jenkins server. Use `https://`.
Enter the job name, your user name and the API token.
:::

::::

Lumnal shows a warning if the address starts with `http://`. Change it to `https://` before you save.

If your company uses its own certificate for Jenkins, upload that certificate first. Open **Advanced**, then
**Certificates**.

### Step 4: Set the poll interval

::::{container} panel-row

:::{figure} ../_art/jenkins/a4-interval.svg
:alt: A clock shows 30 seconds, the default time between two questions.

Set **Poll interval**. The default is 30 seconds. You can set 5 to 300 seconds.
:::

::::

### Step 5: Save

Tap **Save**. Within one poll interval, the ring shows the state of the last build.

## Route 2: Jenkins tells Lumnal

Jenkins sends each state to Lumnal. Lumnal does not ask. This route needs a push address and a way to send the
access token. Neither is decided yet, so this route has no script.

:::{warning}
The access token is a password. Do not write it in plain text in a job. Store it as a secret in Jenkins.
:::

::::{container} panel-row

:::{figure} ../_art/jenkins/t1-token.svg
:alt: The key from the Lumnal web page goes into a secret store on the Jenkins server.

Open **Sources**, then **Push from a server**. Copy the access token. Store it as a secret in Jenkins.
:::

:::{figure} ../_art/jenkins/t2-start.svg
:alt: The first step of a Jenkins job sends the state building to Lumnal.

Add a step at the start of the job. Send an HTTPS `POST` with this body: `{"state": "building"}`.
:::

:::{figure} ../_art/jenkins/t3-end.svg
:alt: The last step of a Jenkins job sends the result of the build to Lumnal.

Add a step at the end of the job. Send the result as the state: `success`, `unstable`, `failure` or `aborted`.
:::

:::{figure} ../_art/jenkins/t4-heartbeat.svg
:alt: The Jenkins server sends a short message to Lumnal more often than every 5 minutes.

Add a job that runs on a timer. Send `{"heartbeat": true}` more often than every 5 minutes. Do this also when no build runs.
:::

::::

Lumnal shows the stale indication when it receives no message for 5 minutes. A heartbeat keeps the ring current
when no build runs.

## The states on the ring

:::{important}
**Default appearance.** The colours and patterns below are the defaults of the approved requirement SYS-061.
You can change them for each state under **Appearance** in the Lumnal web interface.
The pictures show the ring of 36 LEDs as a schematic, not the board.
:::

| Ring state | Jenkins result | Default appearance | Meaning |
|---|---|---|---|
| `unknown` | none | white, 20 % brightness | Lumnal has no state yet |
| `building` | none, build running | blue, turning | The build runs |
| `success` | `SUCCESS` | green, steady | The build passed |
| `unstable` | `UNSTABLE` | yellow, steady | The build passed with warnings |
| `failure` | `FAILURE` | red, blinking once per second | The build failed |
| `aborted` | `ABORTED` | purple, steady | Someone stopped the build |

::::{container} status-row

:::{figure} ../_art/status/jenkins-building.gif
:alt: Building: blue, turning

**Building.** Blue, turning.
:::

:::{figure} ../_art/status/jenkins-success.gif
:alt: Success: green, steady

**Success.** Green, steady.
:::

:::{figure} ../_art/status/jenkins-unstable.gif
:alt: Unstable: yellow, steady

**Unstable.** Yellow, steady.
:::

:::{figure} ../_art/status/jenkins-failure.gif
:alt: Failure: red, blinking

**Failure.** Red, blinking once per second.
:::

:::{figure} ../_art/status/jenkins-aborted.gif
:alt: Aborted: purple, steady

**Aborted.** Purple, steady.
:::

::::

## Check the light

::::{container} panel-row

:::{figure} ../_art/jenkins/c1-start.svg
:alt: A finger starts a build of the Jenkins job.

Start a build of the job in Jenkins.
:::

:::{figure} ../_art/jenkins/c2-building.svg
:alt: The ring of Lumnal shows the state building while the build runs.

While the build runs, the ring shows `building`.
:::

:::{figure} ../_art/jenkins/c3-result.svg
:alt: The ring of Lumnal shows the result when the build ends, marked with a tick.

When the build ends, the ring shows the result.
:::

:::{figure} ../_art/jenkins/cx-lost.svg
:alt: The ring of Lumnal shows a connection error when no news arrives. A cross marks the failure.

No news? The ring shows the connection error after three failed polls. It does not keep an old green ring.
:::

::::

If the ring shows the connection error, open **Status** in the Lumnal web interface. It shows the time of the last valid
update and the reason.
