# Personal data and privacy

- **Status:** Draft. Not reviewed. Design state only: **no product firmware exists.**
- **Date:** 2026-12-24   **Written by:** the assistant   **Owner / approver:** Ben Spoor
- **Legal basis:** RED Art. 3(3)(e) with Delegated Regulation (EU) 2022/30 (read); CRA Annex I Part I (2)(g) (read); Data Act (EU) 2023/2854 Art. 3 (read). GDPR (EU) 2016/679 was **not read** *(verify)*.
- **Answers:** the open inventory of issue #61. Assets (A-nn), threats (C-nn) and mechanisms (M-nn) are in the two other documents of this folder.

## 1. Data inventory

"Personal" means that the item can point to a living person.

| ID | Item | Personal | Purpose | Where, and how long | Who can see it | Deleted by | Asset |
|----|------|----------|---------|---------------------|----------------|------------|-------|
| D-01 | Name and password of the Wi-Fi network | Name: sometimes | Connection | Settings, until reset | Nobody; not shown again | Reset | A-01 |
| D-02 | User name for a source | **Yes** | Sign-in at Jenkins | Credential slot, until reset | The source; the signed-in user | Reset | A-02 |
| D-03 | Password or token for a source | Points to an account | Sign-in at the source | Credential slot, until reset | The source only | Reset | A-02 |
| D-04 | Teams account and its token | **Yes** | Sign-in at Microsoft | Settings, until sign-out or reset | Microsoft | Sign-out, reset | A-02, A-14 |
| D-05 | Teams presence | **Yes** | Show the state | Memory only, until the next value | **All persons in the room**, by the light | Next value, power off | A-14 |
| D-06 | Author of a flow | **Yes, if filled in** | Credit in a shared flow | With the flow | Each person who gets the file | Delete the flow | A-14 |
| D-07 | Addresses, job names and paths of a source | Sometimes | Get the state | With the flow | Signed-in user; reader of an exported flow | Delete the flow, reset | A-11 |
| D-08 | Name of the unit | Sometimes, if it holds a person's name | Find the unit in the network | Settings, until reset | **All devices in the home network** | Reset | A-17 |
| D-09 | Hardware address and IP address of the unit | In some cases | Network function | The chip; memory | Home network; router; each server that it calls | Not possible for the hardware address | A-17 |
| D-10 | Security event log | **Yes:** time and address of a sign-in | Find an attack | Design open (issue #54) | Signed-in user | Reset | A-15 |
| D-11 | Web password | Points to the user | Sign-in | Hash only, until reset | Nobody | Reset | A-05 |

**The manufacturer gets none of these.** The design has no telemetry and no Lumnal service. A later update server would see the IP address of each unit (issue #53).

## 2. Who else gets data

| Receiver | What it gets | Chosen by | Can the user avoid it |
|----------|--------------|-----------|------------------------|
| The source, for example Jenkins | D-02, D-03, D-09 and the time of each poll | User | Yes: push instead of poll |
| Microsoft | D-04, D-09 | User | Yes: Teams is optional |
| Time server | D-09 | **Manufacturer, as a default** | Yes, if the address can be changed (SYS-031) |
| Name server | Names of the hosts that the unit calls | Network of the user | Through the network |
| Other devices in the network | D-08, D-09 | Default | Name can be changed |
| Persons in the room | D-05 | User | Yes: other colours, less detail |

## 3. Roles

This is a working position. A lawyer confirms it (issue #66).

| Use | Who decides about the data | What follows for the product |
|-----|----------------------------|------------------------------|
| A person uses the unit at home | The person | Private use |
| A person shows their own presence at work | The person or the employer | Text in the manual |
| **An employer puts units at desks of staff** | The employer | The employer needs a legal basis and must inform the staff. Presence can become monitoring |
| Support by the manufacturer | Manufacturer, for the data in the message | Rules for support mail; not written |

**Presence is the sensitive point.** One value is harmless. A record of values shows when a person works, pauses and leaves. For this reason the unit must not keep a history.

## 4. Requirements against the inventory

| Principle | How the design does it | Requirements | Gap |
|-----------|------------------------|--------------|-----|
| Only necessary data | Presence is the only permission at Microsoft | SYS-055 | -- |
| No history | Not stated before today | SYS-081 (Draft) | Approve SYS-081 |
| Nothing in the clear | No credential over plain HTTP; TLS | SYS-079, SYS-034 | -- |
| Nothing in an export | No credential, no unit name, no Wi-Fi name | SYS-059 | Addresses stay in the file; the page warns |
| Neutral names | The default name of the unit holds no person | SYS-042, SYS-081 (Draft) | Approve SYS-081 |
| Deletion | One reset removes all, except the unit passphrase | SYS-041 | Proof of the erase method |
| Access for the user | All settings and the state are in the web interface | SYS-014, SYS-015 | Check against Data Act Art. 3(1) |
| Information | Which data, where, who sees it | SYS-070 | Text M22 of the label and information list |

## 5. Threats to privacy

| Threat | Effect on a person | Where it is treated |
|--------|--------------------|---------------------|
| C-25 A visitor sees the presence | Others know that a person is away | Accepted by the owner (2026-12-24) |
| C-11 Data stays on a sold unit | The next owner gets D-01 to D-04 | M-17, M-10 |
| C-06 A person in the network reads traffic | D-02 to D-05 become known | M-05, M-06 |
| C-21 A log or export holds a secret | D-02, D-03 and D-10 leave the unit | M-18, M-19 |
| A colleague or employer collects the states over time | A profile of the working day | Outside the unit: a person can always look. The unit keeps no history (SYS-081) |

## 6. Selection from EN 18031-2

EN 18031-2 adds the mechanisms LGM, DLM and UNM to those of part 1. The text was not read (issue #52).

| Mechanism | Data concerned | State |
|-----------|----------------|-------|
| Access control and authentication | D-01 to D-08, D-10, D-11 | M-02, M-03 |
| Secure storage | D-01 to D-04, D-11 | M-10; off on prototypes |
| Secure communication | D-02 to D-05 | M-05, M-06 |
| Logging | D-10 | Open, issue #54 |
| Deletion | all | M-17 |
| Notice to the user | D-10 and changes of access | Open, issue #54 |

## 7. Points for the owner

1. Approve or change SYS-081: no history, neutral default name, no hidden receiver.
2. Confirm that the manufacturer gets no data, also not through support or an update server.
3. State the size of the company. The Data Act has an exemption for small ones under conditions.
4. Decide if the manual tells employers what to consider. **Recommendation: yes, one short paragraph.**

All four are part of issue #61.
