# Installation and Setup

- **Status:** Draft (assistant, 2026-12-26). Not tested on a device or by a person (TC-397), only in the PC simulation
- **Applies to:** firmware with Wi-Fi, not released. Hardware and mechanical revision: TBD
- **Source requirements:** SYS-012, SYS-013, SYS-016, SYS-034, SYS-039, SYS-042 (design: plan 39)

## Set up Lumnal on your Wi-Fi network

Do this procedure the first time that you use Lumnal, and after each reset.

**Time:** TBD (not measured).
**Tools and parts:** Lumnal, USB-C power supply, label, and a phone or computer with Wi-Fi.
**Before you start:** find the password of your Wi-Fi network.

> **NOTE:** The label shows the password of the setup network. Keep the label private.

1. Connect Lumnal to the power supply.

   Expected result: the full ring shows the colours of the rainbow and goes slowly from dim to bright.
2. Open the Wi-Fi settings of your phone.
3. Select the network `Lumnal-` with the same six characters as on the label.
4. Enter the password from the label.

   Expected result: the setup page opens. If it does not open, open `http://192.168.4.1` in a browser.
5. Select your Wi-Fi network.
6. Enter the password of your Wi-Fi network.
7. Make a password for Lumnal. Use 10 characters or more.

   > **NOTE:** Store this password safely. Lumnal cannot show it again.
8. Select **Connect Lumnal**.

   Expected result: after at most 30 seconds, the page shows **Lumnal is connected**, an address and a fingerprint.
9. Make a picture of this page.
10. Select **Finish**.

    Expected result: the setup network stops.
11. Connect the phone to your own Wi-Fi network.

**If it does not work:** see [Troubleshooting](troubleshooting.md).

## Open the web interface for the first time

**Before you start:** connect the phone or computer to the same network as Lumnal

> **CAUTION:** Compare the fingerprint before you enter the password. A different fingerprint can belong to another device that reads your password.

1. Open the address from the setup page in a browser.

   Expected result: the browser shows a warning, because Lumnal makes its own certificate.
2. Show the certificate in the browser.
3. Compare its SHA-256 fingerprint with the one in your picture.
4. If the fingerprints are different, close the page. Do not enter the password.
5. If the fingerprints are the same, continue to the page.
6. Enter the Lumnal password.

   Expected result: the page shows the settings of Lumnal.
