# Plan 40, annex: requirement texts to approve

- **Status:** Approved (D135). The texts are now in `docs/requirements/`, and only those count. Record: `docs/journal/2026-12-31-owner-approval-plan-40.md`
- **Values:** in square brackets until a board shows that they work.

## Changes of present requirements

### Change of SW-004 (Draft): image confirmation and forced restart
- **Statement:** A new image shall confirm itself only after the main loop, the watchdog, the web server and a local health check have run without fault for [20] s, and shall restart itself if it has not confirmed within [25] s of its first start.
- **Change:** 20 and 25 in the place of 30 and 45. The old values give up to 70 s with a hang and an image of the maximum size. ADR-0007 has 30 s in square brackets.
- **More acceptance criteria:** a firmware from USB, which has no way back, does not restart because of this rule. "Local health check" is the list of plan 40, section 4.4. The current cap stays DEFAULT until the confirmation. A version that joins the network late still confirms itself.
- **Verified by:** TC-104

### Change of SW-024 (Approved): no flash erase during operation
- **Added statement:** "During a firmware update, the firmware can erase the slot of the new image, only while the cap is DEFAULT and the ring shows the steady update picture."
- **Changed acceptance criterion:** "No erase after the first pass of the operating loop, except in the slot of the new image during an update. Such an erase stops the processor for at most [500] ms."
- **Reason:** at the DEFAULT cap a weaker USB source needs no reaction (SW-006). The watchdog has 8 s.
- **Verified by:** TC-372

### Change of SYS-018 (Approved): patterns of the ring
- **Change:** "update in progress" is again in the list. This ends the exception of D123. The picture shows also when the light is off.

### Change of SW-036 (Approved): list of events
- **Added statement:** the events of firmware updates: started, installed, went back, refused, cancelled.

## New requirements

### Text A, now SW-039: permission for an update
- **Statement:** The firmware shall accept the parts of a firmware image only from the session in which the user entered the web password for this update.
- **Rationale:** Until a private key exists, this is the main protection against foreign firmware (D131, D132).
- **Parent:** SYS-029, SYS-016
- **Acceptance criteria:** Without a session, with a wrong origin, token or password, or from another session, no byte is written and the running upload goes on. The end of the session ends the upload.
- **Verification method:** Test. **Category:** Security. **Regulatory:** CRA Annex I Part I (2) *(verify)*. **Priority:** Must

### Text B, now SW-040: check before the first start
- **Statement:** The firmware shall mark a new image for its first start only if its hash, its signature, its product, its hardware and its stored-data format are correct.
- **Rationale:** The user sees the reason at once. A foreign program or a version that would erase the settings does not start.
- **Parent:** SYS-029, SW-033
- **Acceptance criteria:** Each wrong property alone gives a refusal with its own reason, and the running firmware goes on. A data format that is lower than the present one is wrong.
- **Verification method:** Test. **Category:** Security. **Regulatory:** CRA Annex I Part I (2) *(verify)*. **Priority:** Must

### Text C, now SW-041: stored data before the confirmation
- **Statement:** An image that is not confirmed shall write stored data only in the format of the previous image.
- **Rationale:** The previous image must read all settings after the way back.
- **Parent:** SYS-029, SYS-019
- **Acceptance criteria:** Each setting is changed in an image that is not confirmed. After the way back, the previous image reads all of them.
- **Verification method:** Test. **Category:** Reliability. **Regulatory:** none. **Priority:** Must

### Text D, now SW-042: no reset before the confirmation
- **Statement:** An image that is not confirmed shall refuse a factory reset and a setup reset.
- **Rationale:** A way back in the middle of a reset has no defined result.
- **Parent:** SYS-029, SYS-041
- **Acceptance criteria:** The web page gets a refusal, and the button has no effect, until the confirmation. An update does not start while a reset is not complete.
- **Verification method:** Test. **Category:** Reliability. **Regulatory:** none. **Priority:** Must

### Text E, now SW-043: result of an update
- **Statement:** The device shall show a user with a session the result of the last update, also after a restart and a power loss.
- **Rationale:** Without this, a way back looks like a successful update.
- **Parent:** SYS-029, SYS-016
- **Acceptance criteria:** After an installed update and after each kind of way back, the page shows the right result and the hash of the running image. A later restart gives no new event.
- **Verification method:** Test. **Category:** Auditability. **Regulatory:** none. **Priority:** Must

### Text F, now SW-044: no published key in a release
- **Statement:** The build with the option for a release shall fail if the update key is a key that MCUboot publishes.
- **Rationale:** With such a key everyone can sign firmware (D132 is only for tests).
- **Parent:** SYS-029, SYS-043
- **Acceptance criteria:** The check fails for each published key, and passes for a new key. CI runs both. The option is `LUMNAL_RELEASE`; the release process comes later.
- **Verification method:** Test. **Category:** Security. **Regulatory:** CRA Annex I Part I (2) *(verify)*. **Priority:** Must
