# 2026-12-17: plan 28 amendment 2, user how-to guides and board callouts

Owner request and the answer "Preview pages" are recorded in plan 28, amendment 2. Done in this session:

- Two how-to previews (Jenkins, Teams status). Neither function exists.
- Callout figures replace the two pin tables of the reference pages.
- SYS-055 and TC-350 drafted. SYS-055 waits for the owner.
- Owner: "No lumnal should not be dependent on a PC program, it should fetch status or have it pushed". The first
  draft used a PC program. It was replaced: the device fetches the Teams status itself.
- Owner: "But teams could also push it". The guide and SYS-055 now have both routes.

Open:

- `needs.md` says that following a Teams status has no requirement (approved wording, D98). A draft requirement now
  exists. The owner decides whether that text changes with an approval of SYS-055.
- SYS-055 needs Internet access. Assumption A3 says LAN only, no cloud service.
- The push address and the token header of SYS-040 are not specified, so the Jenkins guide has no script.
- The sign-in of SYS-055 needs an ADR before any code.
