# 2026-12-19: owner approval of the Jenkins requirements (recorded by the assistant)

Owner, in the working session: "approve the Jenkins requirements". Read as SYS-003 to SYS-007 (the requirements named for
Jenkins). Set to `Approved`:

| Id | Requirement | Change at approval |
|----|-------------|--------------------|
| SYS-003 | Push input | Statement: "HTTP POST" becomes "HTTPS POST ... (plain HTTP only in the provisioning access point, ADR-0008)", the wording accepted in plan 31 Q4 |
| SYS-004 | Push authentication | none |
| SYS-005 | Push robustness | none |
| SYS-006 | REST polling | none |
| SYS-007 | Jenkins preset | none |

Later on 2026-12-19, owner: "approve SYS-010", approved as written. Not approved (still Draft): SYS-031 (network time),
SYS-034 (transport protection), SYS-008. Plan 31 section 8 does not list them as gates for steps 1 to 3, but the poll adapter and the push transport
rely on them. Their approval is a separate owner decision.

The plan itself (plan 31) stays Draft. The Jenkins how-to page stays "Not available yet" until the bench test of TC-007 is
recorded (plan 31 section 8, step 4).
