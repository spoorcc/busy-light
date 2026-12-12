# SPDX-License-Identifier: Apache-2.0
"""Plan 20 S2: the repository has no board-profile parameter and no read of P1_PROFILE or P1.

The only exemptions are the other meanings of "profile" (plan 20 F3), the refusal of a set
P1_PROFILE and its test, and the golden and scope tools (scripts/profile_scope.py).
"""

import profile_scope as ps


def test_the_profile_machinery_is_gone() -> None:
    found = ps.scan(ps.ROOT)
    assert [f.render() for f in found] == []
