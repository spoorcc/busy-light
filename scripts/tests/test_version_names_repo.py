# SPDX-License-Identifier: Apache-2.0
"""Plan 20 S3: the repository has no version label in a live name (process s.9 naming rule).

Replaces the plan 18 S2 leftover test; the lint's rule VN-05 covers its names.
"""

import check_version_names as cvn


def test_no_version_label_in_live_names() -> None:
    assert [f.render() for f in cvn.check(cvn.ROOT)] == []
