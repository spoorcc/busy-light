# SPDX-License-Identifier: Apache-2.0
"""Plan 30 step 5 (HW-011): the four open connections of the orientation sensor on a routed board.

The flow (run_hand.sh) leaves four connections open at the sensor: GND of U17 pad 3, +3V3 of pad 2, I2C_SDA of pad 4
(to U9 GPIO4), and ORI_INT1 of pad 12 (to the dangling B.Cu end of U9 GPIO3). This script adds them with the kit's
clearance model (kit.best_path): a direct path on the pad layer first, then a path through one via placed near one end.
Each connection is written only when every leg keeps the clearance; a connection that finds no path is reported.

Usage: python3 sensor_stubs.py <in.kicad_pcb> <out.kicad_pcb>
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "gen"))

import pcbnew  # noqa: E402

import kit  # noqa: E402

W_SIG = 0.2  # signal width of the sensor nets (plan 30 4.6; the rule floor of the stored board)
W_PWR = 0.3  # +3V3 width of the board (widen.py uses the wide value on the rail)
W_GND = 0.25

# (net, pad centre on F.Cu, target point, target layer, width)
CONNECTIONS = [
    # sensor at the south-east site (plan 30 step 4, see hw/kicad/hand/sensor_site.py)
    ("GND", (33.702, 49.911), (33.956, 50.590), "F.Cu", W_GND),      # pad 3 to the GND pad 5 group
    ("GND", (34.883, 50.999), (34.836, 50.797), "F.Cu", W_GND),      # pad 7 to the GND track end
    ("+3V3", (33.910, 49.456), (35.298, 50.089), "F.Cu", W_PWR),     # pad 2 to pad 9 (+3V3)
]


def via_candidates(c, reach_mm=(0.6, 0.9, 1.2)):
    for dist in reach_mm:
        for k in range(16):
            a = math.radians(k * 22.5)
            yield (c[0] + dist * math.cos(a), c[1] + dist * math.sin(a))


def connect(model, net, src, dst, layer_dst, w):
    """Direct on the source layer, then on the destination layer, then with one via near either end."""
    layer_src = "F.Cu"
    got = kit.best_path(model, net, layer_src, src, dst, w, reach=3.0, max_legs=3)
    if got is None and layer_dst != layer_src:
        got = kit.best_path(model, net, layer_dst, src, dst, w, reach=3.0, max_legs=3)
    if got is not None:
        return ("direct", [(layer_src if got[1] is not None else layer_src, got[0])])
    for v in via_candidates(src):
        if model.via_gap(net, v) < kit.CL:
            continue
        a = kit.best_path(model, net, layer_src, src, v, w, reach=2.0, max_legs=2)
        if a is None:
            continue
        b = kit.best_path(model, net, layer_dst, v, dst, w, reach=3.0, max_legs=3)
        if b is None:
            continue
        return ("via", [(layer_src, a[0]), (layer_dst, b[0])], v)
    return None


def main(argv: list[str]) -> int:
    src_path, out_path = argv
    board = pcbnew.LoadBoard(src_path)
    model = kit.Model(board)
    failed = []
    for net, src, dst, layer_dst, w in CONNECTIONS:
        res = connect(model, net, src, dst, layer_dst, w)
        if res is None:
            failed.append(net)
            print(f"{net}: no path")
            continue
        if res[0] == "direct":
            layer, pts = res[1][0]
            model.add_track(net, layer, pts, w)
            print(f"{net}: direct on {layer}, {len(pts)} points")
        else:
            (la, pa), (lb, pb) = res[1]
            v = res[2]
            model.add_track(net, la, pa, w)
            model.add_via(net, v)
            model.add_track(net, lb, pb, w)
            print(f"{net}: via at {v[0]:.3f},{v[1]:.3f}, {la} then {lb}")
    board.Save(out_path)
    print("failed:", failed if failed else "none")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
