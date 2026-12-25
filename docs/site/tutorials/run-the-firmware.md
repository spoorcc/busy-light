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
3. Open a second terminal in the folder `busy-light`.
4. Paste the command and push Enter. The ring becomes green.
5. Change `success` to `failure` in the command. Run it again. The ring blinks red.

The token shows that you may send. The fingerprint shows that the answer comes from this firmware and not from another program.
The firmware makes both at its first start and keeps them.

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
| The LEDs stay dark | Set **Offers 1.5 A or more** to on. |

## Next step

Read [Run the firmware on your PC](repo:docs/contributing/simulation.md) for each control on the page and for what the simulation does not show.
