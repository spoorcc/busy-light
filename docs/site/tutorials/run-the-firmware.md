# Run the Lumnal firmware on your PC

You start the firmware as a program on your PC, and you control its LEDs from a browser. You need no hardware.

You need Linux, a C compiler, CMake, Ninja, `dtc`, git and Python 3.12 or later. Keep 10 GB of disk space free.

## Get the code

1. Get the repository:

   ```sh
   git clone https://github.com/spoorcc/busy-light
   cd busy-light
   ```

2. Make a Python environment and start it:

   ```sh
   python3 -m venv .venv-sw
   . .venv-sw/bin/activate
   ```

3. Install the build tool:

   ```sh
   pip install west
   ```

4. Get Zephyr, the operating system of the firmware. This downloads several gigabytes:

   ```sh
   west init -l sw
   west update --narrow -o=--depth=1
   west packages pip --install
   ```

## Start the firmware

1. Build and start it:

   ```sh
   scripts/sim_run.sh
   ```

2. Wait until the terminal shows `simulation panel: http://127.0.0.1:8081/`.
3. Open `http://127.0.0.1:8081/` in a browser. You see the 36 LEDs at their places on the board. They look dark.

The LEDs look dark because the firmware thinks that the USB source is weak. It limits the light to stay below 500 mA.

## Change the light

1. Set **Offers 1.5 A or more** to on. The ring becomes grey. This is the state `unknown`.
2. Click **building**. Blue light turns round the ring.
3. Click **success**. The ring becomes green.
4. Click **failure**. The ring blinks red.

These buttons give the state directly to the firmware.

## Send a real message

A build server sends its state over the network. You do the same from a second terminal. The message is encrypted, as on the device.

1. Find **Push from the network** on the page.
2. Click **Copy the command**.
3. Open a second terminal in the same folder.
4. Paste the command and push Enter. The ring becomes green.
5. Change `success` to `failure` in the command. Run it again. The ring blinks red.

The token shows that you may send. The fingerprint shows that the answer comes from this firmware and not from another program.
The firmware makes both at its first start and keeps them.

## Ask your Jenkins server

Skip this part if you do not have a Jenkins server that uses `https`.

:::{important}
Make a Jenkins user that can only read, and use its API token. The firmware keeps the token in the file `build-sim/flash.bin`. The file is not encrypted.
:::

1. Sign in to Jenkins as the user that can only read.
2. Make an API token on the security page of this user. Copy it.
3. Ask the administrator of the server for the certificate of the authority, as one file.
4. Select **Jenkins build** in the first list of the simulation page.
5. Find **Ask Jenkins** on the page.
6. Enter the address of the job, for example `https://jenkins.example.com/job/app`.
7. Enter the user and the token.
8. Select the certificate file.
9. Click **Save**. After some seconds, **Last answer** shows the state of the job, and the ring shows its colour.
10. Start a build in Jenkins. Blue light turns round the ring in less than 1 minute.

If the answer is an error, the page shows what to do. After 3 refused logins the firmware does not ask again until you save the connection.
This prevents that your company locks the account.

If you replace the token or remove the connection, also withdraw the old token in Jenkins.

## Show a level

1. Select **Level gauge** in the first list.
2. Move **Level** to 75. Three quarters of the ring become green.

## See that the settings stay

1. Push Ctrl+C in the terminal. The firmware stops.
2. Run `scripts/sim_run.sh` again.
3. Load the page again. The terminal shows `flow level-gauge`: the firmware kept your choice.

## If something goes wrong

| What you see | What to do |
|---|---|
| `sim_run: no west workspace` | Start the environment again: `. .venv-sw/bin/activate`. Then do step 4 of "Get the code". |
| The page does not open | Look at the terminal. The build must be complete. |
| `push_state: no answer` | Start the firmware. Then run the command again. |
| `push_state: the token is wrong` | Load the page again. Copy the command again. |
| **Ask Jenkins** shows "Certificate from another authority" | Select the certificate of the authority, not that of another server. |
| **Ask Jenkins** shows "No secure connection" | The server must permit TLS 1.3 or TLS 1.2. |
| The LEDs stay dark | Set **Offers 1.5 A or more** to on. |

## Next step

Read [Run the firmware on your PC](repo:docs/contributing/simulation.md) for each control on the page and for what the simulation does not show.
