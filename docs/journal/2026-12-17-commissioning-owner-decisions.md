# 2026-12-17 Owner decisions for the setup flow (plan 29)

**Owner answers (working session):** O1 separate screens; O2 rainbow across the full ring with a slight dim over the whole
ring at 0.3 Hz; O3 text only; O4 physical reset; O5 5-second long press and 10-minute timeout; O6 certificate upload under
Advanced.

## What was done
- Prototype: six screens, with Wi-Fi password and Lumnal web password on separate screens (setup 1 to 3 of 3). The ring
  shows the O2 pattern with the red gap for a failed join. Pictures in `docs/site/_art/setup/` regenerated.
- Tutorial `docs/site/tutorials/set-up-lumnal.md` rewritten for seven steps; 5-second long press; 10-minute timeout.
- `docs/site/how-to/connect-jenkins.md`: the long press is 5 seconds, to match O5.
- `docs/decisions/ADR-0039-web-password-recovery.md` drafted as Proposed (O4).
- Plan 29 section 8 records the answers.
- Changelog entry updated.

## Interpretations (check them)
- O2 is read as one pattern for all setup states. The red gap is kept for a failed join, because a pattern alone cannot show failure.
- O5 long press is applied to the setup network start. The forgotten-password reset in O4 is described as a long press too.

## Open
- **Gesture conflict resolved in direction (owner, 2026-12-17):** one 5-second press, meaning set by device state. Vanilla device: setup. Configured device: reset. Requires SYS-012 and ADR-0006 item 1 amendments (ADR-0039, open point 1).
- The web password minimum stays bracketed ([10] characters).
- O6 needs an amendment to ADR-0006 item 10.
- Commit of the work: not decided.

## Not run
- No firmware, no phone test, no usability test. The Sphinx build with `-W` and the style and traceability checks were run; see the session output.
