# SPDX-License-Identifier: Apache-2.0
"""One netlist fixture per profile (plan 08 section S): the tests read it through `netlist_path`."""

from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
NETLISTS = {"r46": DATA / "full.net", "r58": DATA / "full-r58.net"}


def netlist_path(profile=None):
    """Path of the netlist of `profile` (None: the active P1_PROFILE of mech_outline)."""
    if profile is None:
        import mech_outline

        profile = mech_outline.P1_PROFILE
    if profile not in NETLISTS:
        raise ValueError("no netlist for profile %r: use one of %s" % (profile, sorted(NETLISTS)))
    return NETLISTS[profile]
