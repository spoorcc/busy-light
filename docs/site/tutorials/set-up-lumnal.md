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

## How the setup screens work

Every setup screen has the same parts. The logo and the word LUMNAL are at the top. The ring in the middle shows
the setup state. The text below it says what to do next.

The ring shows a rainbow that dims slightly and brightens again, slowly, about 0.3 times each second. This is the
setup pattern. A red gap in the ring means the connection failed.

| Screen | Ring | What it means | What you do |
|--------|------|---------------|-------------|
| Setup 1 of 3: choose your Wi-Fi network | Rainbow, slow dim | Choose your network | Tap a network, then tap **Continue** |
| Setup 2 of 3: enter the Wi-Fi password | Rainbow, slow dim | Enter the password of your Wi-Fi network | Type the password, then tap **Continue** |
| Setup 3 of 3: create the Lumnal web password | Rainbow, slow dim | Create the password for Lumnal | Type the password, then tap **Connect Lumnal** |
| Connecting | Rainbow, slow dim | Lumnal tests the connection | Wait |
| Not connected | Red gap in the ring | The connection failed. Your entries are kept | Check the Wi-Fi password, then tap **Try again** |
| Lumnal is connected | Rainbow, slow dim, on a deep teal background | Setup is complete | Note the address, then tap **Done** |

The ring on the setup page is a picture. The pattern of the ring on Lumnal itself is not defined yet.

## Step 1: Power Lumnal

1. Connect Lumnal to the USB-C power supply.

2. Wait until the ring shows the setup pattern.

**Expected result:** Lumnal starts its own setup network. It does this when no Wi-Fi network is saved.

## Step 2: Join the setup network

1. Open the camera on your phone.

2. Point the camera at the QR code on the label.

3. Tap the name of the setup network on your phone.

4. Enter the setup password from the label, if your phone asks for it.

5. Wait for the setup page to open in your browser.

If the setup page does not open, open the address printed on the label in your browser.

**Expected result:** The setup page shows the list of Wi-Fi networks.

```{figure} ../_prototype/setup/screens/01-choose-network.png
:alt: Setup page, 1 of 3. The Lumnal logo is at the top. Below the ring, a list of Wi-Fi networks: Example Home is selected and filled. A Continue button is at the bottom.
:width: 300px

Setup 1 of 3: choose your Wi-Fi network.
```

## Step 3: Choose your Wi-Fi network

1. Tap the name of your Wi-Fi network.

2. If your network is not in the list, tap **Other network**. Type the name of your network.

3. Tap **Continue**.

**Expected result:** The setup page asks for the Wi-Fi password.

## Step 4: Enter the Wi-Fi password

1. Type the password of your Wi-Fi network.

2. Tap **Show** to check the password.

3. Tap **Continue**.

```{figure} ../_prototype/setup/screens/02-wifi-password.png
:alt: Setup page, 2 of 3. A field for the Wi-Fi password, a Show button, and a Continue button.
:width: 300px

Setup 2 of 3: enter the Wi-Fi password.
```

## Step 5: Create the Lumnal web password

1. Type a Lumnal web password. Use at least 10 characters.

2. Store the Lumnal web password in a safe place.

3. Tap **Connect Lumnal**.

The Lumnal web password is not the password on the label. Lumnal stores only a protected form of it. Lumnal cannot show
it again.

```{figure} ../_prototype/setup/screens/03-web-password.png
:alt: Setup page, 3 of 3. A field for the Lumnal web password, a note that Lumnal cannot show it again, and a Connect Lumnal button.
:width: 300px

Setup 3 of 3: create the Lumnal web password.
```

## Step 6: Wait while Lumnal connects

1. Keep the setup page open.

**Expected result:** The setup page shows that Lumnal is connecting. This can take a moment.

```{figure} ../_prototype/setup/screens/04-connecting.png
:alt: Setup page, connecting to Example Home. The rainbow ring is shown on an orange field.
:width: 300px

Lumnal tests the connection to your Wi-Fi network.
```

## If Lumnal cannot connect

If the setup page shows a red gap in the ring, the Wi-Fi password is wrong or the network is not reachable.

```{figure} ../_prototype/setup/screens/05-could-not-connect.png
:alt: Setup page, not connected. The ring has a red gap. Lumnal could not join Example Home. A Try again button is at the bottom.
:width: 300px

The connection failed. Your entries stay on the page.
```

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

```{figure} ../_prototype/setup/screens/06-ready.png
:alt: Setup page, connected. The rainbow ring is shown on a deep teal background. The address of Lumnal is shown in a panel, and a Done button is at the bottom.
:width: 300px

Lumnal is connected. Note the address, then tap **Done**.
```

Your browser may show a warning about the certificate the first time you open the address. This is expected. Lumnal
makes its own certificate. Compare the fingerprint that the web interface shows with the fingerprint in your browser.

## If something goes wrong

| What you see | What to do |
|--------------|------------|
| The setup network is not in the list on your phone. | Wait until the ring shows the setup pattern. Then check the list again. |
| The setup page does not open. | Open the address printed on the label in your browser. |
| The setup page closes before you finish. | Lumnal stops the setup network after 10 minutes without a completed setup. Press and hold the button for 5 seconds to start it again. |
| You lost the label. | The setup password can be read only with a USB cable and the physical Lumnal. [Procedure to be defined.] |
| You forgot the Lumnal web password. | Press and hold the button for 5 seconds with Lumnal in your hand. Lumnal clears the web password and the Wi-Fi settings. Set up Lumnal again. |

## Next step

Connect Lumnal to a build server or a chat service: [Show a Jenkins build on Lumnal](../how-to/connect-jenkins.md).
You can upload your own certificate later, under **Advanced** in the Lumnal web interface.
