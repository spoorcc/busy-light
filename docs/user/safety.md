# Safety and Compliance Information

- **Status:** Draft -- placeholder, content to be written after requirements are approved
- **Applies to:** product revision TBD (hardware / mechanical / firmware)
- **Source requirements:** TBD

> Scope: Safety messages, intended use, foreseeable misuse, environmental limits, CE/UKCA and other markings, WEEE, contact for the manufacturer.

## Flashing light

> **WARNING:** Flashing light can cause seizures in people with photosensitive epilepsy. If you or a person near the light has this condition, do not use effects that blink, pulse or rotate. If a person feels unwell, disconnect the USB cable and get medical help.

The light limits its own effects to three flashes in one second. This limit applies to each flow, and you cannot set it to off.
The limit decreases the risk. It does not remove the risk, because flashing for more than five seconds can also cause a seizure.

- Use a steady colour for a state that stays for a long time.
- Set an end for a blink: use `count` or `expiry_ms`.

## Mounting

> **WARNING:** A light that falls can cause an injury. Pull the light lightly after it clicks on an accessory.

> **WARNING:** The accessories have small parts. Keep them away from small children.

- Hold the light with the other hand when you put the plug in.
- Do not pull the light by its cable.
- Do not put the monitor mount above a vent of the monitor.
