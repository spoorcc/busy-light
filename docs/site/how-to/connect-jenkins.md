# Show a Jenkins build on Lumnal

This guide shows how you will set up Lumnal as a build light for one Jenkins job.

:::{important}
**Not available yet.** You cannot do these steps today. No hardware exists, and the firmware cannot use Wi-Fi.
The steps follow [draft requirements](repo:docs/requirements/system.md). Names and screens can change.
:::

You need a Lumnal, a Wi-Fi network, a phone and a Jenkins job.

## Connect Lumnal to your network

Do the [setup tutorial](../tutorials/set-up-lumnal.md) first. Then come back to this page.

## Choose how the status arrives

::::{container} panel-row

:::{figure} ../_art/jenkins/00-ask.svg
:alt: Lumnal sends a question to the Jenkins server. The server sends the build state back.

**Lumnal asks Jenkins.** Use this when Lumnal can reach your Jenkins server. You change nothing in Jenkins jobs.
:::

:::{figure} ../_art/jenkins/00-tell.svg
:alt: The Jenkins server sends the build state to Lumnal. Lumnal does not ask.

**Jenkins tells Lumnal.** Use this for a faster change. You add a step to the job.
:::

::::

## Let Lumnal ask Jenkins

:::{warning}
With a plain `http` address, your user name and token cross the network in clear text. Use an `https` address.
:::

::::{container} panel-row

:::{figure} ../_art/jenkins/ax-https.svg
:alt: An open lock with a cross marks the http address. A closed lock with a tick marks the https address.

Use an `https` address. Do not use an `http` address.
:::

:::{figure} ../_art/jenkins/a1-token.svg
:alt: A Jenkins server gives a key. The key stands for an API token.

Create an API token for your user in Jenkins.
:::

:::{figure} ../_art/jenkins/a2-preset.svg
:alt: The Lumnal web page shows a list of presets. A finger taps the Jenkins preset.

On the Lumnal web page, select the Jenkins preset.
:::

:::{figure} ../_art/jenkins/a3-fields.svg
:alt: The Lumnal web page shows four fields: address, job, user name and API token.

Enter the address of your Jenkins server. Enter the job, your user name and the API token.
:::

:::{figure} ../_art/jenkins/a4-interval.svg
:alt: A clock shows 30 seconds, the default time between two questions.

Set how often Lumnal asks. The default is 30 seconds.
:::

::::

If your company signed the certificate of Jenkins, upload the company certificate to Lumnal first.

## Let Jenkins tell Lumnal

::::{container} panel-row

:::{figure} ../_art/jenkins/t1-token.svg
:alt: The key from the Lumnal web page goes into a secret store on the Jenkins server.

Copy the access token from the Lumnal web page. Store it as a secret in Jenkins.
:::

:::{figure} ../_art/jenkins/t2-start.svg
:alt: The first step of a Jenkins job sends the state building to Lumnal.

Add a step at the start of the job. It sends this body to Lumnal in an HTTPS `POST`: `{"state": "building"}`.
:::

:::{figure} ../_art/jenkins/t3-end.svg
:alt: The last step of a Jenkins job sends the result of the build to Lumnal.

Add a step at the end of the job. It sends `success`, `unstable`, `failure` or `aborted`.
:::

:::{figure} ../_art/jenkins/t4-heartbeat.svg
:alt: The Jenkins server sends a short message to Lumnal at least every 5 minutes.

Send `{"heartbeat": true}` at least every 5 minutes. Do this also when no build runs.
:::

::::

The address of the push page and the way to send the token are not decided.
So this guide has no script yet.

## See the states on the light

:::{important}
**A proposal.** The colours and patterns below are not yet a requirement.

They follow the Jenkins build states: blue is success, red is failure, yellow is unstable and grey is aborted.
A running build turns, as the Jenkins running icon does: one turn every 1.7 seconds. The Jenkins design library gives no hex values, so the colours are a choice of this project.

The pictures show the ring of 36 LEDs as a schematic, not the board.
:::

::::{container} status-row

:::{figure} ../_art/status/jenkins-building.gif
:alt: Running: blue, turning

**Running.** State `building`. Blue, turning.
:::

:::{figure} ../_art/status/jenkins-success.gif
:alt: Success: blue, steady

**Success.** State `success`. Blue, steady.
:::

:::{figure} ../_art/status/jenkins-unstable.gif
:alt: Unstable: yellow, steady

**Unstable.** State `unstable`. Yellow, steady.
:::

:::{figure} ../_art/status/jenkins-failure.gif
:alt: Failure: red, steady

**Failure.** State `failure`. Red, steady.
:::

:::{figure} ../_art/status/jenkins-aborted.gif
:alt: Aborted: grey, steady

**Aborted.** State `aborted`. Grey, steady.
:::

::::

## Check the light

::::{container} panel-row

:::{figure} ../_art/jenkins/c1-start.svg
:alt: A finger starts a build of the Jenkins job.

Start a build. Choose a colour for each state on the Lumnal web page first.
:::

:::{figure} ../_art/jenkins/c2-building.svg
:alt: The ring of Lumnal shows the state building while the build runs.

While the build runs, the ring shows the state `building`.
:::

:::{figure} ../_art/jenkins/c3-result.svg
:alt: The ring of Lumnal shows the result when the build ends, marked with a tick.

When the build ends, the ring shows the result.
:::

:::{figure} ../_art/jenkins/cx-lost.svg
:alt: The ring of Lumnal shows a connection error when no news arrives. A cross marks the failure.

No news? Lumnal shows a connection error. It does not keep an old green ring.
:::

::::
