# Set up Lumnal on your Wi-Fi network

:::{important}
**Preview: not available yet.** No hardware or firmware exists. The pictures show a design prototype of the setup
page, not a device. The steps follow [draft requirements](repo:docs/requirements/system.md) and can change.
:::

In this tutorial you connect Lumnal to your Wi-Fi network. You use your phone. You do not need an app or a computer.
Allow a few minutes.

## What you need

- Lumnal and a USB-C power supply.
- The label that came with Lumnal.
- The password of your Wi-Fi network.
- A phone with a camera and a web browser.

:::{note}
**NOTE:** The label shows the password of the setup network. Keep the label private until setup is done.
:::

## The steps in short

![Seven steps in a row. They are: power Lumnal, join the setup network, choose your Wi-Fi network, enter the Wi-Fi password, create the web password, and wait. Then you note the address and tap Done. If the connection fails, you go back to the Wi-Fi password or to the choice of network.](../../diagrams/generated/mermaid/user-setup-journey.svg)

*Figure: the seven steps and the way back after a failed connection. Source: [user-setup-journey.mmd](repo:docs/diagrams/mermaid/user-setup-journey.mmd).*

## The setup screens

Every setup screen has the same parts. The logo and the word LUMNAL are at the top. The ring in the middle shows
the setup state. The text below it says what to do next.

The ring shows a rainbow that dims slightly and brightens again, slowly, about 0.3 times each second. This is the
setup pattern. A red gap in the ring means the connection failed.

::::{container} screen-row

:::{figure} ../_prototype/setup/screens/01-choose-network.png
:alt: Setup page, 1 of 3. The Lumnal logo is at the top. Below the ring, a list of Wi-Fi networks: Example Home is selected and filled. A Continue button is at the bottom.

**Setup 1 of 3: choose your Wi-Fi network.** Ring: rainbow, slow dim. Tap a network, then tap **Continue**.
:::

:::{figure} ../_prototype/setup/screens/02-wifi-password.png
:alt: Setup page, 2 of 3. A field for the Wi-Fi password, a Show button, and a Continue button.

**Setup 2 of 3: enter the Wi-Fi password.** Ring: rainbow, slow dim. Type the password, then tap **Continue**.
:::

:::{figure} ../_prototype/setup/screens/03-web-password.png
:alt: Setup page, 3 of 3. A field for the Lumnal web password, a note that Lumnal cannot show it again, and a Connect Lumnal button.

**Setup 3 of 3: create the Lumnal web password.** Ring: rainbow, slow dim. Type the password, then tap **Connect Lumnal**.
:::

:::{figure} ../_prototype/setup/screens/04-connecting.png
:alt: Setup page, connecting to Example Home. The rainbow ring is shown on an orange field.

**Connecting.** Ring: rainbow, slow dim. Lumnal tests the connection. Wait.
:::

:::{figure} ../_prototype/setup/screens/05-could-not-connect.png
:alt: Setup page, not connected. The ring has a red gap. Lumnal could not join Example Home. A Try again button is at the bottom.

**Not connected.** Ring: red gap. The connection failed. Your entries are kept. Check the Wi-Fi password, then tap **Try again**.
:::

:::{figure} ../_prototype/setup/screens/06-ready.png
:alt: Setup page, connected. The rainbow ring is shown on a deep teal background. The address of Lumnal is shown in a panel, and a Done button is at the bottom.

**Lumnal is connected.** Ring: rainbow, slow dim, on a deep teal background. Note the address, then tap **Done**.
:::

::::

The ring on the setup page is a picture. The pattern of the ring on Lumnal itself is not defined yet.

## Step 1: Power Lumnal

1. Connect Lumnal to the USB-C power supply.

2. Wait until the ring shows the setup pattern.

**Expected result:** Lumnal starts its own setup network. It does this when no Wi-Fi network is saved.

## Step 2: Join the setup network

![Your phone joins the setup network of Lumnal and gets the setup page. Lumnal joins your Wi-Fi network and sends the address to your phone. Lumnal then stops the setup network, and your phone switches back to your Wi-Fi network and opens the address.](../../diagrams/generated/plantuml/user-setup-networks.svg)

*Figure: which network your phone uses. Source: [user-setup-networks.puml](repo:docs/diagrams/plantuml/user-setup-networks.puml).*

1. Open the camera on your phone.

2. Point the camera at the QR code on the label.

3. Tap the name of the setup network on your phone.

4. Enter the setup password from the label, if your phone asks for it.

5. Wait for the setup page to open in your browser.

If the setup page does not open, open the address printed on the label in your browser.

**Expected result:** The setup page shows the list of Wi-Fi networks.

## Step 3: Choose your Wi-Fi network

1. Tap the name of your Wi-Fi network.

2. If your network is not in the list, tap **Other network**. Type the name of your network.

3. Tap **Continue**.

**Expected result:** The setup page asks for the Wi-Fi password.

## Step 4: Enter the Wi-Fi password

1. Type the password of your Wi-Fi network.

2. Tap **Show** to check the password.

3. Tap **Continue**.

## Step 5: Create the Lumnal web password

1. Type a Lumnal web password. Use at least 10 characters.

2. Store the Lumnal web password in a safe place.

3. Tap **Connect Lumnal**.

The Lumnal web password is not the password on the label. Lumnal stores only a protected form of it. Lumnal cannot show
it again.

## Step 6: Wait while Lumnal connects

1. Keep the setup page open.

**Expected result:** The setup page shows that Lumnal is connecting. This can take a moment.

## If Lumnal cannot connect

If the setup page shows a red gap in the ring, the Wi-Fi password is wrong or the network is not reachable.

1. Check the Wi-Fi password. Upper-case and lower-case letters are different.

2. Tap **Try again**.

3. If the problem stays, tap **Choose another network**.

## Step 7: Finish setup

1. Note the address shown on the page.

2. Tap **Done**.

3. Switch your phone back to your Wi-Fi network.

4. Open the address in your browser.

5. Enter the Lumnal web password when the browser asks for it.

**Expected result:** The Lumnal web interface opens on your Wi-Fi network. Lumnal has stopped the setup network.

Your browser may show a warning about the certificate the first time you open the address. This is expected. Lumnal
makes its own certificate. Compare the fingerprint that the web interface shows with the fingerprint in your browser.

## If something goes wrong

![Five problems with their actions. Network not listed: wait for the setup pattern, then check again. Page does not open: open the address on the label. Page closes after 10 minutes without a completed setup: hold the button for 5 seconds. Label lost: a USB cable is needed, and the procedure is to be defined. Web password forgotten: hold the button for 5 seconds, then set up again; this clears the web password and the Wi-Fi settings.](../../diagrams/generated/mermaid/user-setup-troubleshooting.svg)

*Figure: what to do for each problem. Source: [user-setup-troubleshooting.mmd](repo:docs/diagrams/mermaid/user-setup-troubleshooting.mmd).*

## Next step

Connect Lumnal to a build server or a chat service: [Show a Jenkins build on Lumnal](../how-to/connect-jenkins.md).
You can upload your own certificate later, under **Advanced** in the Lumnal web interface.
