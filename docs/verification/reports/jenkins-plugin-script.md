# Jenkins plugin script: run with a real Jenkins, 2026-12-31

- **Status:** Draft (record of the assistant, no review). **Test case:** TC-398, steps 1 and 2.
- **Traces:** SYS-003, SYS-004, SYS-033, SYS-034.
- **Result:** `scripts/lumnal_jenkins.groovy` sends the state of builds without a change to a job. A small HTTPS server stood in for Lumnal. **No message went to a real Lumnal.**

## Setup

| Item | Value |
|---|---|
| Jenkins | 2.596, new and empty, on one PC. Java 27 with `--enable-future-java`; Jenkins does not support Java 27 yet |
| Plugin | Groovy Events Listener 2.343.v249ca_4a_d56b_8, released 2026-12-08. No security warning in the update centre of Jenkins on 2026-12-31 |
| Build agent | One, `runner-1`, with one executor |
| In place of Lumnal | Two HTTPS servers with a certificate of their own. They check the address and the token |
| Script | As stored. Only the addresses, fingerprints and IDs differ. A third line had a credential that does not exist |
| Schedule time | 1 minute, to make the run short. The guide says 2 minutes |

## Results

No job had a step for Lumnal.

| Build | Light for the agent `runner-1` | Light for the jobs `team-a/.*` |
|---|---|---|
| Pipeline on the agent, good | `building`, `success` | Nothing |
| Pipeline on the agent, with an error | `building`, `failure` | Nothing |
| Pipeline with an error after the part on the agent | `building`, `failure` | Nothing |
| Freestyle job on the agent | `building`, `success` | Nothing |
| Pipeline on the agent, unstable | `building`, `unstable` | Nothing |
| Pipeline on the agent, stopped by a user | `building`, `aborted` | Nothing |
| Pipeline on the controller, with an error | Nothing | Nothing |
| Pipeline `team-a/app` on the controller, with an error | Nothing | `building`, `failure` |

| Check | Result |
|---|---|
| Repeat | Both lights got their last state again at the next scheduled time. Before the first build they got a sign of life |
| Wrong fingerprint | No message arrived, and the log has `another fingerprint` |
| Light that is off | Builds took 2.1 s and 3.1 s, as long as their own steps. The log has 3 tries for each state |
| Credential that does not exist | A line in the log. The other lights were not affected |
| Button **Test Groovy Code** | The code of the button completed without an error (called from a script, not in a browser) |

## Not run

- A real Lumnal, and a person who follows the guide (TC-398 step 3).
- The setup through the pages of Jenkins. The test set the values with a script, so the names of the buttons come from the source of the plugin and from memory.
- An agent with more than one executor, a multibranch pipeline, and a restart of Jenkins during a build.
- Older versions of Jenkins. The plugin needs 2.555.3 or later.
- An automatic run in CI. Only the checks of the text run there (`scripts/tests/test_lumnal_jenkins.py`).
