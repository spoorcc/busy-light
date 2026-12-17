# Show a Jenkins build on Lumnal

This guide shows how you will set up Lumnal as a build light for one Jenkins job.

:::{important}
**Not available yet.** You cannot do these steps today. No hardware exists, and the firmware cannot use Wi-Fi.
The steps follow [draft requirements](repo:docs/requirements/system.md). Names and screens can change.
:::

You need a Lumnal, a Wi-Fi network, a phone and a Jenkins job.

## Connect Lumnal to your network

1. Connect Lumnal to a USB-C supply.

2. Hold the button for 3 seconds. Lumnal starts its own Wi-Fi network.

3. Join that network with your phone. Use the password of your unit.

4. Open the Lumnal web page.

5. Enter the name and password of your Wi-Fi network.

6. Set a password for the web page. Use at least 10 characters.

7. Write down the certificate fingerprint that the page shows.

After this, your browser warns you about the certificate of Lumnal.
Compare the fingerprint in the browser with your note.

## Choose how the status arrives

- **Lumnal asks Jenkins.** Use this when Lumnal can reach your Jenkins server. You change nothing in Jenkins jobs.
- **Jenkins tells Lumnal.** Use this when you want a faster change. You add a step to the job.

## Let Lumnal ask Jenkins

:::{warning}
With a plain `http` address, your user name and token cross the network in clear text. Use an `https` address.
:::

1. Create an API token for your user in Jenkins.

2. On the Lumnal web page, select the Jenkins preset.

3. Enter the address of your Jenkins server.

4. Enter the job, your user name and the API token.

5. Set how often Lumnal asks. The default is 30 seconds.

If your company signed the certificate of Jenkins, upload the company certificate to Lumnal first.

## Let Jenkins tell Lumnal

1. Copy the access token from the Lumnal web page.

2. Store the token as a secret in Jenkins.

3. Add a step at the start of the job. It sends this body to Lumnal in an HTTPS `POST`:

   ```json
   {"state": "building"}
   ```

4. Add a step at the end of the job. It sends `success`, `unstable`, `failure` or `aborted`.

5. Send this body at least every 5 minutes, also when no build runs:

   ```json
   {"heartbeat": true}
   ```

The address of the push page and the way to send the token are not decided.
So this guide has no script yet.

## See the states on the light

:::{important}
**A proposal.** The colours and patterns below are not yet a requirement.

They follow the Jenkins build states: blue is success, red is failure, yellow is unstable and grey is aborted.
A running build turns, as the Jenkins running icon does: one turn every 1.7 seconds. The Jenkins design library gives no hex values, so the colours are a choice of this project.

The pictures show the ring of 36 LEDs as a schematic, not the board.
:::

| Jenkins result | Lumnal state | Colour | Pattern | Picture |
|---|---|---|---|---|
| Running | `building` | blue | turn | ![Running: blue, turning](../_art/status/jenkins-building.gif) |
| Success | `success` | blue | steady | ![Success: blue, steady](../_art/status/jenkins-success.gif) |
| Unstable | `unstable` | yellow | steady | ![Unstable: yellow, steady](../_art/status/jenkins-unstable.gif) |
| Failure | `failure` | red | steady | ![Failure: red, steady](../_art/status/jenkins-failure.gif) |
| Aborted | `aborted` | grey | steady | ![Aborted: grey, steady](../_art/status/jenkins-aborted.gif) |

## Check the light

1. Choose a colour for each state on the Lumnal web page.

2. Start a build. The ring shows the state `building`.

3. Wait for the end of the build. The ring shows the result.

If Lumnal does not get news, it shows a connection error. It does not keep an old green ring.
