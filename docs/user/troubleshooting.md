# Troubleshooting

- **Status:** Draft (assistant, 2026-12-26). Not tested on a device or by a person (TC-397), only in the PC simulation
- **Applies to:** firmware with Wi-Fi, not released. Hardware and mechanical revision: TBD
- **Source requirements:** SYS-003, SYS-010, SYS-012, SYS-017, SYS-018, SYS-029, SYS-041

The [User Guide](user-guide.md) has the table of the ring patterns.

| What you see | Cause | Action |
|---|---|---|
| The setup page does not open | The phone did not open it by itself | Open `http://192.168.4.1` in a browser |
| The phone cannot join the setup network | Another phone is in it, or the password is wrong | Disconnect the other phone. Compare the password with the label |
| The setup network is gone | Lumnal stops it after 10 minutes | Hold the button for 5 seconds |
| The setup page says that the password is wrong | The Wi-Fi password is not correct | Select **Try again** and enter it again |
| The setup page does not show your network | The network is too far away, or it uses 5 GHz only | Put Lumnal nearer. Lumnal needs a network on 2.4 GHz |
| The browser shows a warning | Lumnal makes its own certificate | Compare the fingerprint before you continue. See [Installation](installation.md) |
| The address with `.local` opens after 5 s on a Linux computer | The computer also asks for an IPv6 address, and Lumnal has none | Open the address with numbers from the setup page |
| The address with `.local` does not open | Some phones do not support this type of address | Open the address with numbers from the setup page |
| The page asks you to wait | There were too many wrong passwords | Wait 60 seconds |
| You forgot the Lumnal password | Lumnal cannot show it | Hold the button for 5 seconds and do the setup again |
| Two amber LEDs at the top and two at the bottom | Lumnal lost its network. It tries again by itself | Make sure that your router works. If its password changed, do the setup again |
| The same pattern comes back after each start | Lumnal has a fault in its memory | Do a factory reset. If the pattern stays, do not use this device |
| The ring does not change when a build starts | The Jenkins server cannot reach Lumnal, or the push token is old | Read the lines with `Lumnal` in the log of Jenkins. See [Show a Jenkins build on Lumnal](../site/how-to/connect-jenkins.md#for-all-jobs-with-a-plugin) |
| The ring shows that the state is old | Lumnal had no message for 5 minutes | Set **Schedule time** of the plugin to 2 minutes. Make sure that Jenkins runs |
| The page **Jenkins** says that the server uses old encryption | The server has a short key, or old software | Give the server a new certificate or an update. If you cannot, see [Permit old encryption](../site/how-to/connect-jenkins.md#permit-old-encryption) |
| Jenkins cannot send messages after a factory reset | Lumnal has a new push token and a new fingerprint | Make a push token. Change the credential and the fingerprint in Jenkins |
| The page **Firmware** refuses a file | The file is damaged, or it is not for your Lumnal | Get the file again. See [Update the firmware](../site/how-to/update-the-firmware.md#what-lumnal-does-with-a-bad-file) |
| The page **Firmware** says that the new firmware does not run | The new firmware had a fault, and Lumnal installed the old one again | Do not install the same file again. Ask the person who made it |
| The light stays dim after an update | Lumnal had 3 faults in 10 minutes | Remove the power and connect it again |
| You lost the label | The password of the setup network is only on the label and in Lumnal | Connect Lumnal to a computer with a USB cable. Within 10 seconds of the start, hold the button for 3 seconds. Lumnal writes the password on the USB console |
