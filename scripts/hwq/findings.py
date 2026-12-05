# SPDX-License-Identifier: Apache-2.0
"""Findings, waivers and rule results of the quality gate (plan 12)."""

from __future__ import annotations

from dataclasses import dataclass, field

PASS = "PASS"
FAIL = "FAIL"
NOT_RUN = "NOT RUN"


class RuleNotRunError(Exception):
    """A rule cannot run on this input; the message says why. The gate reports NOT RUN."""


class WaiverError(ValueError):
    """A waiver names a deviation that does not exist."""


@dataclass(frozen=True)
class Finding:
    rule: str
    where: str
    message: str


@dataclass(frozen=True)
class Waiver:
    rule: str
    where: str
    dev: str
    reason: str


@dataclass
class RuleResult:
    rule: str
    status: str
    findings: list[Finding] = field(default_factory=list)
    waived: list[Finding] = field(default_factory=list)
    note: str = ""

    @property
    def count(self) -> int:
        return len(self.findings)


def apply_waivers(
    findings: list[Finding], waivers: list[Waiver], known_dev_ids: set[str] | dict[str, str]
) -> tuple[list[Finding], list[Finding]]:
    """Split findings into (open, waived). A waiver matches on equal `rule` and `where`
    (`Finding.where`, character for character).

    Raises `WaiverError` when a waiver names a `DEV-nnn` that is not in `known_dev_ids` (the
    approved deviations), or has no reason. When `known_dev_ids` is a dict (DEV id to the text of
    its entry), the entry must also name the waived rule ID.
    """
    for w in waivers:
        if w.dev not in known_dev_ids:
            raise WaiverError(
                f"waiver of {w.rule} at {w.where} names {w.dev}, which is not an approved "
                "deviation in the register"
            )
        if isinstance(known_dev_ids, dict) and w.rule not in known_dev_ids[w.dev]:
            raise WaiverError(
                f"waiver of {w.rule} at {w.where} names {w.dev}, "
                f"but that entry does not name {w.rule}"
            )
        if not w.reason.strip():
            raise WaiverError(f"waiver of {w.rule} at {w.where} has no reason")
    keys = {(w.rule, w.where) for w in waivers}
    open_: list[Finding] = []
    waived: list[Finding] = []
    for f in findings:
        (waived if (f.rule, f.where) in keys else open_).append(f)
    return open_, waived
