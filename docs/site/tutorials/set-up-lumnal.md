# Set up Lumnal on your Wi-Fi network

:::{important}
**Preview: not available yet.** No hardware or firmware exists. The pictures show a design prototype of the setup
page, not a device. The steps follow [draft requirements](repo:docs/requirements/system.md) and can change.
:::

Use your phone. You do not need an app or a computer. Allow a few minutes.

```{figure} ../_art/setup/00-parts.svg
:alt: The parts you need: Lumnal, a USB-C power supply, the label, your Wi-Fi password and a phone.
:class: parts

What you need.
```

:::{note}
**NOTE:** The label shows the password of the setup network. Keep the label private until setup is done.
:::

::::{container} panel-row

:::{figure} ../_art/setup/01-plug.svg
:alt: A USB-C power supply is connected to the connector of Lumnal. The LED ring is lit.

Connect Lumnal to the USB-C power supply. Wait until the ring shows the setup pattern.
:::

:::{figure} ../_art/setup/02-scan.svg
:alt: A phone camera points at the QR code on the label.

Point the phone camera at the QR code on the label.
:::

:::{figure} ../_art/setup/03-join.svg
:alt: The phone joins the setup network of Lumnal, shown by a Wi-Fi symbol and a tick.

Tap the name of the setup network. Enter the password from the label, if asked. If the setup page does not open, open the address on the label.
:::

:::{figure} ../_art/setup/04-choose.svg
:alt: Setup page 1 of 3 on a phone: the list of Wi-Fi networks.

Tap your Wi-Fi network. Not in the list? Tap **Other network**. Tap **Continue**.
:::

:::{figure} ../_art/setup/05-wifi-password.svg
:alt: Setup page 2 of 3 on a phone: the field for the Wi-Fi password.

Type the Wi-Fi password. Tap **Continue**.
:::

:::{figure} ../_art/setup/06-web-password.svg
:alt: Setup page 3 of 3 on a phone: the field for the Lumnal web password. It needs 10 or more characters.

Type a new Lumnal web password, 10 or more characters. Store it safely: Lumnal cannot show it again. Tap **Connect Lumnal**.
:::

:::{figure} ../_art/setup/07-wait.svg
:alt: The setup page shows that Lumnal is connecting.

Keep the setup page open. Wait.
:::

:::{figure} ../_art/setup/08-done.svg
:alt: The setup page shows that Lumnal is connected, with its address and a Done button.

Note the address. Tap **Done**.
:::

:::{figure} ../_art/setup/09-back.svg
:alt: The phone switches back to your Wi-Fi network and opens the address of Lumnal.

Switch your phone back to your Wi-Fi network. Open the address. Enter the Lumnal web password.
:::

::::

**Done.** The Lumnal web interface opens on your Wi-Fi network. Lumnal has stopped the setup network.

Your browser may warn about the certificate the first time. This is expected. Lumnal makes its own certificate.
Compare the fingerprint that the web interface shows with the fingerprint in your browser.

## If something goes wrong

::::{container} panel-row

:::{figure} ../_art/setup/x1-failed.svg
:alt: The setup page shows that Lumnal is not connected. A cross marks the failure.

Red gap in the ring on the setup page? Check the Wi-Fi password. Tap **Try again**. Still no? Tap **Choose another network**.
:::

:::{figure} ../_art/setup/x2-hold.svg
:alt: A finger presses the button of Lumnal for 5 seconds.

Setup page closed? Hold the button for 5 seconds. Forgot the web password? The same press clears the web password and the Wi-Fi settings. Set up again.
:::

::::

You lost the label? Only a USB cable and the physical Lumnal can read the setup password.
[Procedure to be defined.]

On the setup page, a rainbow ring is the setup pattern and a red gap means the connection failed. The ring pictures on this page do not show the pattern of Lumnal. That pattern is not defined yet.

## Next step

Connect Lumnal to a build server or a chat service: [Show a Jenkins build on Lumnal](../how-to/connect-jenkins.md).
You can upload your own certificate later, under **Advanced** in the Lumnal web interface.
