# 29 -- Friction-free setup of Lumnal on a Wi-Fi network (design doc)

- **Status:** Draft. Not reviewed. Nothing here is approved; the owner decides the open points in section 8.
- **Date:** 2026-12-17  **Owner:** Ben Spoor
- **Area:** sw (setup web page, design only) and docs (site tutorial, preview)
- **Requirements addressed:** NEED-001, NEED-002, NEED-016, SYS-012, SYS-013, SYS-014, SYS-016, SYS-034, SYS-035, SYS-039
- **Decision record:** ADR-0006 (accepted; this plan works inside it). No new ADR is needed for the screens. Section 8 items that change ADR-0006 need one.
- **EGM review record:** not run. The owner did not ask for goldfish subagents in this session.
- **Deliverables:** `docs/site/_prototype/setup/` (clickable design prototype), `scripts/build_setup_screens.sh` (renders the screens to `docs/site/_art/setup/`), `docs/site/tutorials/set-up-lumnal.md` (preview tutorial).

## 1. Problem

A new Lumnal has no screen and no Wi-Fi settings. Today the path is written only as ADR-0006 and as draft requirements.
Nobody has yet written it as the steps a non-technical person would follow on a phone. The goal of this plan is the
shortest path from "plugged in" to "on my Wi-Fi", with every decision the user makes shown on one screen, and no secret
lost on the way. Secrets stay protected as ADR-0006 and SYS-013 require.

## 2. Constraints (from approved or accepted records, and draft requirements)

| ID | Constraint | Source |
|----|------------|--------|
| C1 | The setup network starts by itself when no Wi-Fi settings are saved. Otherwise it starts on a long press. | SYS-012, ADR-0006 item 1 |
| C2 | The setup network uses WPA2-PSK with a passphrase printed on the label, and a Wi-Fi QR code on the label. | ADR-0006 items 2, 3 |
| C3 | The setup page is plain HTTP over that WPA2 link. | ADR-0006 item 6, ADR-0008 |
| C4 | The web password is chosen in setup, stored as a salted hash, at least [10] characters, and differs from the setup passphrase. | SYS-039, SYS-016, ADR-0006 |
| C5 | No app. The setup network has no Internet, so the setup page must work offline. | NEED-001, NEED-016, SYS-014 |
| C6 | Usable on a 360 px wide phone screen. | SYS-014 |
| C7 | The setup page never shows a stored credential or key. | SYS-012 |
| C8 | One client at a time on the setup network (driver limit, ADR-0006 item 1). | ADR-0006 |
| C9 | No page states what the repository cannot show. The tutorial is therefore a labelled preview. | plan 28, C1 |

**Assumptions not yet measured:** phones open the setup page on their own after joining (captive portal, spike 7.1);
the device can run the setup network and a test join at the same time (spike 7.1; ADR-0006 item 9 has a fallback).
If either fails, the flow changes at the step named in section 4.

## 3. Proposed flow

```mermaid
flowchart TD
  A[Power Lumnal] --> B{Wi-Fi settings saved?}
  B -- Yes --> Z[Normal use]
  B -- No --> C[Setup network starts]
  C --> D[Scan the QR code on the label and join]
  D --> E{Setup page opens by itself?}
  E -- Yes --> F[Step 1: choose the Wi-Fi network]
  E -- No --> E2[Open the address printed on the label] --> F
  F --> G[Step 2: Wi-Fi password] --> G2[Step 3: Lumnal web password]
  G2 --> H[Connecting: the device tests the join]
  H -- Fails --> I[Not connected: entries kept] --> G
  H -- Works --> J[Connected: note the address, tap Done]
  J --> K[Phone back to the Wi-Fi network]
  K --> L[Open the address, sign in with the web password]
```

*Figure: proposed setup flow. Facts from SYS-012, SYS-039 and ADR-0006. Captive-portal behaviour is an assumption (C5 above).*

The user makes **three choices** (network, Wi-Fi password, Lumnal web password) and **one scan**. Everything else is waiting, reading or going back.

## 4. Friction points and the response

| Friction for the user | Response in this design | Left over |
|-----------------------|-------------------------|-----------|
| Typing a long random setup passphrase | Scan the QR code on the label. The typed passphrase stays as fallback. | A lost label means a USB recovery (ADR-0006 item 7). |
| The phone warns "no Internet" and the setup page does not appear | The setup page answers the captive-portal check. The address on the label is the fallback. | Depends on spike 7.1. Phones differ. |
| Typing the network name wrongly | Networks the device can see are listed by name. "Other network" is the fallback. | Hidden networks need typing. |
| Two passwords to enter | Two separate screens, one password each (decision O1). | One more screen. |
| A wrong Wi-Fi password | The device tests the join. The page returns with the entries kept, so nothing is typed twice. | The password must be retyped if it is wrong. |
| Not knowing whether it works | The connecting screen says what is happening. The page stays open. | None. |
| The phone must go back to its own Wi-Fi | The connected screen says so and shows the address first. The steps say to note the address and tap Done. | **Largest remaining step.** It follows from the setup network and the Wi-Fi network not sharing one radio on some stacks (ADR-0006). Revisit if spike 7.1 shows both at once. |
| Browser certificate warning at first open | The connected screen explains it and names the fingerprint check (SYS-034, NEED-018). | Accepted by the owner (NEED-018 clarification). |
| Forgotten web password | Physical reset (decision O4, ADR-0039 proposed): the password is stored only as a hash (SYS-039), so it cannot be shown again. | Gesture conflict with the setup long press is open (ADR-0039, open point 1). Physical access gives control. |

## 5. Alternatives considered (for the setup path)

| Option | For | Against | Verdict |
|--------|-----|---------|---------|
| A. Automatic setup network, QR join, setup page, two screens (section 3) | Fewest decisions; no app; uses the label as designed | Depends on captive-portal behaviour; more code (DNS answer) | **Recommended** |
| B. Manual: type the network name and passphrase, then open the address | No captive-portal code | Typing errors; more steps; the label must be read exactly | Kept as the fallback path in A |
| C. Always require a long press before setup | Explicit start | Adds a step on the first use with no security gain: the setup network is already protected by the label | Rejected |
| D. Companion app | Smoother phone integration | Fails NEED-016 and ADR-0006 | Rejected |
| E. One long form, with certificate upload on the first page | One page | Long form for every user; certificate upload is rarely needed | Rejected; upload moved to decision O6 |

## 6. Screens (prototype)

The screens are in `docs/site/_prototype/setup/` and rendered by `scripts/build_setup_screens.sh`:

1. Choose the Wi-Fi network (setup 1 of 3). 2. Enter the Wi-Fi password (setup 2 of 3). 3. Create the Lumnal web password (setup 3 of 3).
4. Connecting. 5. Not connected, entries kept. 6. Connected, with the address and the note to switch back.

Design rules used: one primary button per screen; the key fact first; plain words (no "access point" or "SSID" in the page);
colour is never the only state cue (text and a mark accompany each state); no external fonts or scripts (plan 28, C5);
colours from `docs/design.md`. Each state has its own full-bleed colour field (sunrise amber, deep teal, vermilion, red, deep field for connected), and the ring sits on a matte dark disc with a scale of ticks, so it reads on every field. The type is technical: Inter for text, monospace for labels and readouts, hairline borders and small radii. The ring is the hero of each screen. It shows the setup pattern of decision O2: a rainbow around the full ring that dims slightly and brightens again at 0.3 Hz. A red gap at the top left shows a failed join. The pattern is an illustration until a software requirement approves it.

The prototype has a walk-through mode for review only: `index.html?demo=fail` or `?demo=ok` moves on from the connecting
screen. The pictures are taken without the query.

## 7. Proposed requirement and terminology changes (not approved)

- **SYS-012 (proposed addition):** the device answers the captive-portal check of a phone with the setup page. Acceptance:
  a test phone of each type opens the page without typing the address (TC-012, spike 7.1).
- **SYS-039 (proposed addition, decision O4, ADR-0039):** a physical reset clears the web password and the Wi-Fi settings and keeps the setup passphrase.
- **Glossary (proposed terms, `docs/user/glossary.md`):** *setup network* (the Wi-Fi network the device creates for setup),
  *setup page* (the web page of the setup network), *setup password* (the passphrase on the label), *Lumnal web password*
  (set in setup, used later). Each term gets one meaning. "Wi-Fi password" always means the home network.
- Draft requirement text for SW (the setup states and the connecting result) is to be written with `write-requirements` once
  the owner has answered section 8.

## 8. Decisions

### 8.1 Owner decisions (2026-12-17, working session)

| ID | Question | Owner decision | Follow-up |
|----|----------|----------------|-----------|
| O1 | Both passwords on one screen, or one per screen? | **Separate screens:** Wi-Fi password, then Lumnal web password. | Prototype and tutorial updated (setup 1 to 3 of 3). |
| O2 | Ring pattern for the setup states | **Rainbow across the full ring with a slight dim over the whole ring at 0.3 Hz.** | Interpreted as one pattern for all setup states. The red gap stays for a failed join. Needs a software requirement. |
| O3 | Address on the label | **Text only.** No second QR code. | None. |
| O4 | Recovery for a forgotten web password | **Physical reset.** | ADR-0039 (Proposed). Same 5-second press as setup, with the meaning set by the device state: vanilla device starts setup, configured device resets (owner, 2026-12-17). Needs SYS-012 and ADR-0006 item 1 amended. |
| O5 | Setup timeout and long press | **Long press of 5 seconds. Setup network stops after 10 minutes without a completed setup.** The web password minimum stays bracketed: [10] characters, not decided. | Tutorial and Jenkins guide updated to 5 seconds. SYS-012 and SYS-039 keep brackets until approved. |
| O6 | Certificate upload | **Under Advanced, in the web interface.** | Amends ADR-0006 item 10. Needs an amendment record. Not in the setup path. |

### 8.2 Open after the decisions

- SYS-012 and ADR-0006 item 1 amendments for the state-dependent press (ADR-0039, open point 1). Not yet written.
- Commit of the work to a branch (owner has not answered).
- Status of this plan: Draft until the owner approves it. The decisions above are recorded, not approved as requirements.

## 9. Verification plan

- Usability: the tutorial is executed verbatim by a person who did not write it, on the real device, on two phone types
  (one iOS, one Android), and each failure is recorded as a `TC-nnn` entry (`docs/standards/writing.md` section 4).
  This cannot run before hardware exists.
- Captive portal and setup network with station: spike 7.1 (ADR-0002, ADR-0006).
- SYS-013 checks (unique passphrase, no radio leak): TC-013, unchanged.
- Screens: the prototype renders are regenerated by `scripts/build_setup_screens.sh`. They are design pictures, not evidence.

## 10. Status and what was not run

- Not run: the goldfish review; a phone test of any kind; a captive-portal test; a usability test; any firmware. The prototype
  is static HTML with a small script. It does not connect to anything.
- Not checked: the contrast of the ring-state marks against the light background (`docs/design.md` section 2.3 says graphic
  marks need 3:1; the amber marks are below that and need text beside them, which they have).
- Risk register: add "users stop at the certificate warning" and "forgotten web password has no recovery path" (until O4 is decided).
