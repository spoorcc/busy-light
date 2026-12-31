# Show a Jenkins build on Lumnal

:::{important}
**Not available yet.** No hardware exists. The firmware does this on a PC only, with a simulated radio. The pictures show a design prototype, and some screens of the real page are different.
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

**Tell.** Jenkins sends each state to Lumnal, for all jobs or for one job.
:::

::::

| What you want to see | Route | What changes in Jenkins |
|---|---|---|
| One job, or one branch of a pipeline | [Route 1](#route-1-lumnal-asks-jenkins) | Nothing |
| The builds of one build agent | [Route 2, for all jobs](#for-all-jobs-with-a-plugin) | One plugin. No job changes |
| All jobs of a team | [Route 2, for all jobs](#for-all-jobs-with-a-plugin) | One plugin. No job changes |
| One job, and the job can change | [Route 2, for one job](#for-one-job-with-steps-in-the-job) | Two steps and a timer job |

## Route 1: Lumnal asks Jenkins

**Screen path:** Sign in → Status → Sources → Jenkins → Save → Sources. See [the flow of the screens](../explanation/web-interface-flow.md#route-1-lumnal-asks-jenkins).

::::{container} screen-flow

:::{figure} ../_art/flow/01-sign-in.png
:alt: The Sign in screen. One field for the Lumnal web password and a Sign in button.

Sign in with the Lumnal web password.
:::

:::{figure} ../_art/flow/02-status.png
:alt: The Status screen. A Sources button is at the bottom.

On **Status**, tap **Sources**.
:::

:::{figure} ../_art/flow/03-sources.png
:alt: The Sources screen with three tiles: Jenkins, Push and Teams.

Tap **Jenkins**.
:::

:::{figure} ../_art/flow/04-jenkins-job.png
:alt: The Jenkins job screen with fields for address, job, user, token and time between checks, and a Save button.

Fill in the fields. Tap **Save**. Lumnal returns to **Sources**.
:::

::::

::::{container} panel-row

:::{figure} ../_art/jenkins/a1-token.svg
:alt: A Jenkins server gives a key. The key stands for an API token.

Create an API token in Jenkins.
:::

:::{figure} ../_art/jenkins/a3-fields.svg
:alt: The Lumnal web page shows four fields: address, job, user name and API token.

Enter the address, the job, the user and the API token.
:::

:::{figure} ../_art/jenkins/ax-https.svg
:alt: An open lock with a cross marks the http address. A closed lock with a tick marks the https address.

Use `https`. Lumnal shows **Use https** for `http`.
:::

:::{figure} ../_art/jenkins/a4-interval.svg
:alt: A clock shows 30 seconds, an example of the time between two questions.

Set **Check every (seconds)**, from 10 to 3600. The example uses 30.
:::

::::

:::{important}
Make a Jenkins user that can only read, and use the API token of that user. A person who has your Lumnal in their hands can read the token. Withdraw the
token in Jenkins when you replace it, remove it or lose the device.
:::

Lumnal also needs the certificate of the authority that signed the certificate of your server. One file has at most 1480 bytes in the DER form.

Jenkins must permit TLS 1.3 or TLS 1.2. An RSA key in its certificates must have 3000 bits or more. The address must be that of one job. For a job in a folder, copy the complete address from your browser.
This is not tested with folders, pipelines or a server with single sign-on.

If a poll fails, look at the reason:

| Reason | What to do |
|---|---|
| No time of day | Check the time server. Lumnal needs the time to check the certificate. |
| Server name not found, no connection, answer too late | Check the address, the server and the network. |
| Certificate from another authority, for another name, or not valid today | Select the correct certificate, use the name in the certificate, or ask for a new certificate. |
| Old encryption | Give the server a new certificate or an update. If you cannot, see below. |
| Key too short | Give the server a new certificate. Lumnal never permits an RSA key below 2048 bits. |
| Login refused | Check the user and the token. After 3 refused logins, Lumnal stops until you save again. |
| No permission, job not found | Give the user permission to read the job. Check the address. |
| Sent to another address | Enter the final address. Lumnal does not follow it, so your token stays with your server. |
| Not a job | Enter the address of a job, not that of a folder, a list or one build. |

### Permit old encryption

:::{warning}
Old encryption gives less protection to your Jenkins token. Renew the certificate or update the server if you can.
:::

Lumnal refuses a server that has an RSA key below 3000 bits. It also refuses TLS 1.2 without Extended Master Secret. You can permit both for one server:

1. Open the page **Jenkins** of the web interface.
2. Read the reason. Continue only if it says that the server uses old encryption.
3. Select **Permit old encryption for this server**.
4. Select **Save**.

Lumnal then shows **Old encryption is permitted for this server**. If you enter another server, Lumnal ends the permission.

:::{tip}
You can do this now with [the firmware on your PC](../tutorials/run-the-firmware.md#ask-your-jenkins-server).
:::

## Route 2: Jenkins tells Lumnal

**Screen path:** Sign in → Status → Sources → Push → Done → Sources. See [the flow of the screens](../explanation/web-interface-flow.md#route-2-jenkins-tells-lumnal).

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
The token is a password. Store it as a secret in Jenkins, not in the job text.
:::

### For all jobs, with a plugin

The Jenkins plugin [Groovy Events Listener](https://plugins.jenkins.io/groovy-events-listener-plugin) runs one script for all jobs. No job and no Jenkinsfile changes.

**Time:** 15 minutes. **Before you start:** you must be an administrator of Jenkins 2.555.3 or later. The Jenkins server must reach the address of Lumnal. The build agent does not send the messages.
In the web interface of Lumnal, open **Light** and select the flow `default-status`.

:::{warning}
The plugin runs the script with all the rights of Jenkins. Read the script before you use it. An administrator can read the token.
:::

1. In Jenkins, open **Manage Jenkins**, then **Plugins**.
2. Install **Groovy Events Listener** and **Plain Credentials**.
3. In the web interface of Lumnal, open **Messages from a server**.
4. Select **Make a new token**.

   Expected result: Lumnal shows a command. It has the fingerprint after `sha256//` and the token after `Bearer`.
5. In Jenkins, open **Manage Jenkins**, then **Credentials**.
6. In the **System** store, add a credential of the kind **Secret text** with the token.
7. Give the credential the ID `lumnal-1`.
8. Open **Manage Jenkins**, then **System**.
9. Find the section **Groovy Events Listener Plugin**.
10. Copy the text of [`lumnal_jenkins.groovy`](repo:scripts/lumnal_jenkins.groovy) into **Groovy Code**.
11. Change the lines below `def lights` for your Lumnal. Remove the lines that you do not use.
12. Select **Advanced**.
13. Set **Schedule time** to `2`.
14. Select **Save**.

    Expected result: after 2 minutes, the log of Jenkins has no line with `Lumnal`. Start a build: the ring shows **building**.

Use one line for each Lumnal:

| Field | Value |
|---|---|
| `url` | The address of Lumnal, for example `https://192.168.1.50` |
| `pin` | The text after `sha256//` in the command, without the quotation mark |
| `credential` | The ID of the credential with the token |
| `agent` | The name of a build agent. Lumnal shows the last build that used this agent |
| `job` | A pattern for the full names of the jobs. Use it in place of `agent` |

This line is for a Lumnal beside the build agent `runner-1`. The light holds the last result until the next build starts:

```groovy
[url: 'https://192.168.1.50', pin: '…', credential: 'lumnal-1', agent: 'runner-1'],
```

This line is for a Lumnal on the desk of a team. It shows all jobs in the folder `team-a`:

```groovy
[url: 'https://192.168.1.51', pin: '…', credential: 'lumnal-2', job: 'team-a/.*'],
```

If more than one job fits the pattern, Lumnal shows the last change. A new build can hide the failure of another job.
If an agent runs more than one build at the same time, Lumnal shows the build that started last.

The script sends the state again at each scheduled time. This corrects a lost message, and Lumnal does not show that the state is old.
After a restart of Jenkins, it sends only a sign of life until the next build.

**If it does not work:** open **Manage Jenkins**, then **System Log**, and find the lines with `Lumnal`.

| Line in the log | What to do |
|---|---|
| `no credential of the kind Secret text` | Compare the ID in the script with the ID of the credential. Use the **System** store. |
| `another fingerprint` | Copy the fingerprint again. It changes after a factory reset. |
| `answer 401` | Make a new token, and change the credential. |
| `answer 409` | Select a flow for messages in Lumnal, for example `default-status`. |
| `answer 429`, `answer 503` or `Connection refused` | Lumnal is busy. The script tries 3 times. |
| `timed out` or `No route to host` | Make sure that Lumnal is on, and that the Jenkins server can reach it. |

:::{note}
This was tested on a PC with Jenkins 2.596, version 2.343 of the plugin and a server in place of Lumnal. It was not tested with a real Lumnal. See the
[test report](repo:docs/verification/reports/jenkins-plugin-script.md).
:::

### For one job, with steps in the job

::::{container} panel-row

:::{figure} ../_art/jenkins/t1-token.svg
:alt: The key from the Lumnal web page goes into a secret store on the Jenkins server.

Store the token as a Jenkins secret.
:::

:::{figure} ../_art/jenkins/t2-start.svg
:alt: The first step of a Jenkins job sends the state building to Lumnal.

Add a step at the start. Send `{"state": "building"}` by HTTPS `POST`.
:::

:::{figure} ../_art/jenkins/t3-end.svg
:alt: The last step of a Jenkins job sends the result of the build to Lumnal.

Add a step at the end. Send `success`, `unstable`, `failure` or `aborted`.
:::

:::{figure} ../_art/jenkins/t4-repeat.svg
:alt: The Jenkins server repeats the present state to Lumnal every 2 minutes.

Add a timer job. Send the present state again every 2 minutes.
:::

::::

Lumnal answers each message with a code:

| Code | Meaning | What to do |
|---|---|---|
| 200 | Lumnal accepted the message | Nothing. |
| 400 | The message is wrong, or no flow knows the state | Send one field, with a state of the table below. |
| 401 | The token is missing or wrong | Copy the token again. |
| 409 | The flow has no push input | Choose another flow. |
| 413 | The message is larger than 1 KiB | Send only the state. |
| 429, 503 | Lumnal is busy | Wait 1 second. Send the message again. |

A message can get lost. Repeat the state: then the light is correct again after 2 minutes. After 5 minutes without a message, the ring
shows that the state is old.

The address of the messages is `https://<address of Lumnal>/api/v1/push`. The script [`push_state.py`](repo:scripts/push_state.py) sends
them. It checks the fingerprint of Lumnal before it sends the token.

:::{tip}
You can send real messages now to [the firmware on your PC](../tutorials/run-the-firmware.md#send-a-real-message).
:::

## The states

The colours and patterns are the defaults of [SYS-061](../reference/requirements/system.md#sys-061-predefined-flows). Change them on the **Colours** screen.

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

Route 1: after three failed polls, the ring shows the connection error. Route 2: after 5 minutes without a message, the ring shows that the state is old.
:::

::::

<!-- requirements:start -->

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [SYS-061](../reference/requirements/system.md#sys-061-predefined-flows) Predefined flows

<!-- requirements:end -->
