# Show a Jenkins build on Lumnal

:::{important}
**Not available yet.** No hardware exists. The steps follow [draft requirements](repo:docs/requirements/system.md).
Try the [live web interface demo](../explanation/web-interface-flow.md).
:::

## Choose a route

::::{container} panel-row

:::{figure} ../_art/jenkins/00-ask.svg
:alt: Lumnal sends a question to the Jenkins server. The server sends the build state back.

**Ask.** Lumnal asks Jenkins. Jenkins does not change.
:::

:::{figure} ../_art/jenkins/00-tell.svg
:alt: The Jenkins server sends the build state to Lumnal. Lumnal does not ask.

**Tell.** Jenkins sends each state to Lumnal. You add steps to the job.
:::

::::

## Route 1: Lumnal asks Jenkins

**Screen path:** Sign in → Status → Sources → Jenkins job → Save → Sources. See [the flow of the screens](../explanation/web-interface-flow.md#route-1-lumnal-asks-jenkins).

::::{container} panel-row

:::{figure} ../_art/jenkins/a1-token.svg
:alt: A Jenkins server gives a key. The key stands for an API token.

Create an API token in Jenkins.
:::

:::{figure} ../_art/jenkins/a2-preset.svg
:alt: The Lumnal web page shows a list of presets. A finger taps the Jenkins preset.

Tap **Jenkins** under **Sources**. Lumnal opens the **Jenkins job** screen.
:::

:::{figure} ../_art/jenkins/a3-fields.svg
:alt: The Lumnal web page shows four fields: address, job, user name and API token.

Enter the address, the job, the user and the token.
:::

:::{figure} ../_art/jenkins/ax-https.svg
:alt: An open lock with a cross marks the http address. A closed lock with a tick marks the https address.

Use `https`. Lumnal shows **Use https** for `http`.
:::

:::{figure} ../_art/jenkins/a4-interval.svg
:alt: A clock shows 30 seconds, the default time between two questions.

Set **Seconds**, the poll interval. The default is 30.
:::

::::

Tap **Save**. Lumnal returns to **Sources**.

## Route 2: Jenkins tells Lumnal

**Screen path:** Sign in → Status → Sources → Push from a server → Sources. See [the flow of the screens](../explanation/web-interface-flow.md#route-2-jenkins-tells-lumnal).

:::{warning}
The token is a password. Store it as a secret in Jenkins, not in the job text.
:::

::::{container} panel-row

:::{figure} ../_art/jenkins/t1-token.svg
:alt: The key from the Lumnal web page goes into a secret store on the Jenkins server.

Tap **Push** under **Sources**. Tap **Copy**. Store the token as a Jenkins secret.
:::

:::{figure} ../_art/jenkins/t2-start.svg
:alt: The first step of a Jenkins job sends the state building to Lumnal.

Add a step at the start. Send `{"state": "building"}` by HTTPS `POST`.
:::

:::{figure} ../_art/jenkins/t3-end.svg
:alt: The last step of a Jenkins job sends the result of the build to Lumnal.

Add a step at the end. Send `success`, `unstable`, `failure` or `aborted`.
:::

:::{figure} ../_art/jenkins/t4-heartbeat.svg
:alt: The Jenkins server sends a short message to Lumnal more often than every 5 minutes.

Add a timer job. Send `{"heartbeat": true}` more often than every 5 minutes.
:::

::::

Tap **Done**. Lumnal returns to **Sources**.

The address of the push endpoint is not decided. This route has no script yet.

## The states

The colours and patterns are the defaults of [SYS-061](../reference/requirements/system.md#sys-061-predefined-flows). Change them on the **Appearance** screen. The demo shows the heading **Colours**.

| State | Jenkins result | Default |
|---|---|---|
| `unknown` | none | white, dim |
| `building` | running | blue, turning |
| `success` | `SUCCESS` | green |
| `unstable` | `UNSTABLE` | yellow |
| `failure` | `FAILURE` | red, blinking |
| `aborted` | `ABORTED` | purple |

::::{container} status-row

:::{figure} ../_art/status/jenkins-building.gif
:alt: Building: blue, turning

**Building**
:::

:::{figure} ../_art/status/jenkins-success.gif
:alt: Success: green, steady

**Success**
:::

:::{figure} ../_art/status/jenkins-unstable.gif
:alt: Unstable: yellow, steady

**Unstable**
:::

:::{figure} ../_art/status/jenkins-failure.gif
:alt: Failure: red, blinking

**Failure**
:::

:::{figure} ../_art/status/jenkins-aborted.gif
:alt: Aborted: purple, steady

**Aborted**
:::

::::

## Check

::::{container} panel-row

:::{figure} ../_art/jenkins/c1-start.svg
:alt: A finger starts a build of the Jenkins job.

Start a build.
:::

:::{figure} ../_art/jenkins/c2-building.svg
:alt: The ring of Lumnal shows the state building while the build runs.

The ring shows **building**.
:::

:::{figure} ../_art/jenkins/c3-result.svg
:alt: The ring of Lumnal shows the result when the build ends, marked with a tick.

The ring shows the result.
:::

:::{figure} ../_art/jenkins/cx-lost.svg
:alt: The ring of Lumnal shows a connection error when no news arrives. A cross marks the failure.

No news? The ring shows the connection error after three failed polls.
:::

::::

<!-- requirements:start -->

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [SYS-061](../reference/requirements/system.md#sys-061-predefined-flows) Predefined flows

<!-- requirements:end -->
