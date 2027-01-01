# Run the firmware on your PC

The firmware runs as a program on your PC. A page in your browser shows the 36 LEDs. You need no board.
The page shows the frames that the firmware sends to the LEDs, after the power limit.

You need Linux, a C compiler, CMake, Ninja, `dtc`, git and Python 3.12 or later.

## Set up the workspace

Do this one time, in the root of the repository.

1. Make a virtual environment:

   ```sh
   python3 -m venv .venv-sw
   ```

2. Start the environment:

   ```sh
   . .venv-sw/bin/activate
   ```

3. Install the build tool:

   ```sh
   pip install west
   ```

4. Get Zephyr:

   ```sh
   west init -l sw
   west update --narrow -o=--depth=1
   west packages pip --install
   ```

## Start the simulation

1. Build and start the firmware:

   ```sh
   scripts/sim_run.sh
   ```

2. Open `http://127.0.0.1:8081/` in a browser.
   The source offers less than 1.5 A. To start with a strong source, use `scripts/sim_run.sh -- --strong-charger`.

3. Set **Offers 1.5 A or more** to on. The ring becomes grey: the state is `unknown`.
4. Click **success**. The ring becomes green.
5. Push Ctrl+C in the terminal to stop the simulation.

## What the page shows

- **The LEDs.** The build reads the position, the angle and the data order of each LED from the board file. A change of the
  board file changes the page at the next build. The build stops if the board does not have 36 LEDs in one data chain.
- **The mark on an LED.** The mark is pad 1.
- **Flow.** The firmware runs one of its predefined flows. The buttons give a value directly to the flow. **Shown** tells
  which part of the firmware has the LEDs. **Flash limit** counts the frames that the flash limit held.
- **Push from the network.** The address, the token and the fingerprint of the push receiver, and a command that sends a message.
  This is the network code of the device, with TLS. A test frame stays on the light until you end it; the state shows after that.
- **Settings.** The firmware stores the chosen flow in its flash. **Saved** shows that the choice is there after a new start.
  The flash is the file `build-sim/flash.bin`. Delete this file to get a new device,
  with a new token and fingerprint.
- **Test frame.** One colour takes the place of the flow. Click **Back to the flow** to end it.
- **USB source.** These inputs are the three signals that the firmware reads from the supply circuit.
- **Brighten for the screen.** With the default USB source, the LED budget is 46.4 mA. All 36 LEDs in one colour then get
  the value 1 of 255. This option scales the colours on the page only.
  Colours that need two or three channels, for example grey, yellow and purple, stay dark on the full ring.

Only your PC can open the page, the setup page (8080) and the port of the push receiver (8443).

## Set up a new device

The simulation starts as a device that has a network. You can also start it as a new device.

1. Stop the simulation.
2. Delete `build-sim/flash.bin`. This removes the settings of the simulation.
3. Start it as a new device:

   ```sh
   scripts/sim_run.sh -- --new
   ```

4. Open `http://127.0.0.1:8080/` in a browser. This is the page that a phone shows in the setup network.
5. Select `Home`. The password is `correct horse`.
6. Make a password for the web interface, and finish the setup.

The networks are simulated. In the panel, **Wi-Fi** changes what each network does, for example refuse the password.

## Use the button

In the panel, hold **Hold down** with the mouse, a finger or the space bar. The function starts when you release it.

| Time | Function |
|---|---|
| Below 1 s | The light goes off or on |
| 5 to 10 s | Setup again: the device forgets its networks and the password of the web interface |
| 10 to 20 s | Factory reset: the device forgets everything but the password of its setup network |

- Wait 10 s after a start. A press that begins before that only writes the label line in the console, after 3 s.
- After a reset the program starts again and opens the setup page (8080).

## Open the web interface

1. Start the simulation.
2. In the panel, click **Open the web interface**.
3. The browser warns about the certificate, because the device made it itself. Compare the fingerprint, then continue.
4. Log in. The password is `simulation`, or the one that you made in the setup.

The address with the name of the device does not work on the PC. Use `https://127.0.0.1:8443/`.

## Send messages to the simulation

`scripts/push_state.py` sends a state, a level or a sign of life. It needs only Python.

```sh
export LUMNAL_TOKEN=<token of the page>
python3 scripts/push_state.py building --pin <fingerprint of the page>
python3 scripts/push_state.py success --pin <fingerprint of the page> --every 120
```

The token is not an option of the command, because other users of the computer can see the command line. You can keep it in a file (`--token-file`).

**Important:** The PC has no real random numbers here: two new simulations with the same seed have the same key. Never use a key of the simulation
to protect something.

## Check the simulation

`scripts/ci_sim.sh` runs all the checks. CI runs the same script. It installs its tools in `.venv-sw`.

| Part | Script | What it checks |
|------|--------|----------------|
| Layout | `scripts/tests/test_sim_led_layout.py` | The LED data against the text of the board file |
| Browser | `sw/app/sim_tests/test_sim.py` | The drawn LEDs (within 0.01 mm), the power limit, the inputs and the page |
| Push receiver | `sw/app/sim_tests/test_push.py` | Messages over TLS, the token, the limits, clients that stop, the certificate and old states |
| Button and resets | `sw/app/sim_tests/test_button.py` | The times of a press, both resets, a search of the flash file |
| Wi-Fi | `sw/app/sim_tests/test_wifi.py` | Join, loss and return with simulated networks |
| Radio mode | `sw/app/sim_tests/test_radio_mode.py` | The Wi-Fi mode with a strong and a weak source, the dark LEDs and the one restart when the source becomes weak |
| Setup | `sw/app/sim_tests/test_setup.py` | The setup page in a browser and by raw requests: a wrong password, an open network, refused requests, and never HTTP and HTTPS at the same time |
| Web interface | `sw/app/sim_tests/test_web.py`, `test_web_page.py` | The login, each setting, attacks, a new token, another network, and an open page beside ten messages; then the page in a browser at 320, 360 and 1100 px |
| Poll of Jenkins | `sw/app/sim_tests/test_poll.py` | Requests to a false Jenkins over TLS (`fake_jenkins.py`): results, certificates, slow servers, refused logins, a change during a poll, the token, and the section "Ask Jenkins" of the page |
| Real Jenkins, by hand | `sw/app/sim_tests/real_jenkins.py` | A real Jenkins on the PC with seven jobs: each result, each refusal, the end of a build, and a Jenkins that stops. It needs Java and the path of `jenkins.war`. The checks of each commit do not run it |
| ESP32-C3 | `scripts/sim_target.sh c3` | The image has no simulation code, and it starts one time in QEMU, also with stored settings. The push receiver and the poll of Jenkins compile, their RAM is in the limit, and the image has no poll. A second image has Wi-Fi with the closed libraries of Espressif; its size and its options are checked, and it does not run |
| ESP32-C6 | `scripts/sim_target.sh c6` | The same checks for the board with the ESP32-C6, and the pins agree with `hw/pins/u9-esp32-c6.json`. The image starts one time in QEMU |

## What the simulation does not show

- The colour and the brightness of a real LED.
- The LED data signal, the Wi-Fi radio and the timing of the chip.
- The speed of the TLS code: in the simulation, code takes no time.
- The time of an erase and of a write in the flash.
- The supply circuit. The page sets the signals of the circuit, but it does not calculate voltages.

QEMU does not have Wi-Fi, SPI or GPIO signals for these chips. It shows only that the image starts.
The reasons for these tools are in [ADR-0041](../decisions/ADR-0041-pc-simulation.md).
