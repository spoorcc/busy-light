# Set up Lumnal on your Wi-Fi network

:::{important}
**Preview: you cannot do this yet.** No hardware exists. The firmware has the setup page, and it was tested on a PC with a simulated radio.
The pictures show a design prototype: some words on the real page are different. Try the real page: [Run the firmware on your PC](run-the-firmware.md).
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

Connect Lumnal to the USB-C power supply. Wait until the full ring shows the colours of the rainbow.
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

Tap your Wi-Fi network. Not in the list? Tap **My network is not in the list**. Tap **Continue**.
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

Keep the setup page open until it shows **Lumnal is connected**.
:::

:::{figure} ../_art/setup/08-done.svg
:alt: The setup page shows that Lumnal is connected, with its address and a Done button.

Make a picture of the page: it has the address and the fingerprint. Tap **Finish**.
:::

:::{figure} ../_art/setup/09-back.svg
:alt: The phone switches back to your Wi-Fi network and opens the address of Lumnal.

Switch your phone back to your Wi-Fi network. Open the address. Enter the Lumnal web password.
:::

::::

**Done.** The Lumnal web interface opens on your Wi-Fi network. Lumnal has stopped the setup network.

Your browser can warn about the certificate the first time. This is expected, because Lumnal makes its own certificate.
Before you enter the password, compare the certificate fingerprint in your browser with the one from the setup page.

## If something goes wrong

::::{container} panel-row

:::{figure} ../_art/setup/x1-failed.svg
:alt: The setup page shows that Lumnal is not connected. A cross marks the failure.

Red gap in the ring on the setup page? Check the Wi-Fi password. Tap **Try again**. Still no? Tap **Choose another network**.
:::

:::{figure} ../_art/setup/x2-hold.svg
:alt: A finger presses the button of Lumnal for 5 seconds.

Setup page closed before the end? Hold the button for 5 seconds, then scan the label again.
:::

::::

**The setup network is gone.** Lumnal stops it after 10 minutes without a completed setup. Hold the button for 5 seconds to start it again.

**You forgot the web password.** On a Lumnal that is already set up, the same press of 5 seconds clears the web password and
the Wi-Fi settings. Then set up Lumnal again.
Jenkins, the push token and the name stay ([ADR-0039](repo:docs/decisions/ADR-0039-web-password-recovery.md)).

**You lost the label.** Connect Lumnal to a computer with a USB cable. Within 10 seconds of the start, hold the button for 3 seconds.
Lumnal writes the password of the setup network on the USB console.

The [user guide](repo:docs/user/user-guide.md) has all patterns of the ring.

## Next step

Connect Lumnal to a build server or a chat service: [Show a Jenkins build on Lumnal](../how-to/connect-jenkins.md).
