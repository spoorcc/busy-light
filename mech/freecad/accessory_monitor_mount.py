# SPDX-License-Identifier: Apache-2.0
"""Accessory 3: monitor mount (MECH-018, MECH-007; plan 37 section 4.7, rows M4, M6 and M10)."""

import sys

sys.path.insert(0, "mech/analysis")
sys.path.insert(0, "mech/freecad")
import accessory_checks as ck  # noqa: E402
import accessory_geometry as ag  # noqa: E402
import accessory_params as a  # noqa: E402
import housing_params as p  # noqa: E402
import shapes as sh  # noqa: E402
import usb_side as usb  # noqa: E402

MIN_BEND = 10.0
MAX_COVER = 5.0  # MECH-018, mm of the front of the monitor
MIN_ABOVE = 3.0
CABLE_FROM_MM = 15.0  # the drawn path does not suit a thinner monitor


def cable_path(jaw_y):
    q0 = ag.place_on_monitor(
        sh.cyl(0.01, 0.01, (p.J1_MOUTH_X + 5.2, 0, p.USB_ZC - 14.5))
    ).BoundBox.Center
    x, y = ag.HOOK_AT[0], ag.HOOK_AT[1] + jaw_y
    return [
        (q0.x, q0.y, q0.z),
        (q0.x, q0.y + 4.0, q0.z),
        (27.0, y - 7.0, 20.0),
        (x + 0.1, y, 3.4),
        (x, y, -2.4),
        (x - 0.2, y - 1.0, -14.0),
        (x, y - 4.0, -60.0),
    ]


def main():
    unit = ck.housing()
    head, front, jaw = ag.monitor_head(), ag.monitor_front(), ag.monitor_jaw()
    ck.check_on_base("monitor_head", head, unit["base"])
    placed = ag.place_on_monitor(ag.locked(head))
    unit = {n: ag.place_on_monitor(s) for n, s in unit.items()}
    unit["plug"] = ag.place_on_monitor(usb.plug())
    unit["angled plug"] = ag.place_on_monitor(usb.angled_plug())
    ck.clear("head and front part", placed, front)
    for name, s in unit.items():
        ck.clear(f"{name} and head", s, placed)
        ck.clear(f"{name} and front part", s, front)
    ck.blocked("pull of the neck", sh.moved(placed, z=0.5), front)
    for name, dy in (("forward", -0.4), ("backward", 0.4)):
        ck.blocked(f"neck {name}", sh.moved(placed, y=dy), front)
    n0 = a.TOOTH_Y[0] + a.TOOTH_DEPTH + 0.05 - a.SPRING_PAWL_Y
    for gap in a.nominal_jaw_gaps():
        # nearest place where the pawl is in a tooth
        k = round((gap - n0) / a.TOOTH_PITCH)
        y = n0 + k * a.TOOTH_PITCH - 0.02
        s = sh.moved(jaw, y=y)
        for name, t in (("front part", front), ("head", placed), ("base", unit["base"])):
            ck.clear(f"jaw at {y:.1f} mm and {name}", s, t)
        ck.blocked(f"jaw at {y:.1f} mm, to the rear", sh.moved(s, y=0.4), front)
        thick = y - 0.05
        monitor = sh.box((-60, 0.02, -60), (60, thick, -0.02))
        for name, t in (("jaw", s), ("front part", front), ("base", unit["base"])):
            ck.clear(f"monitor of {thick:.1f} mm and {name}", monitor, t)
        pipe, bend = ag.cable(cable_path(y), a.CABLE_D)
        print(f"monitor_mount: jaw at {y:.1f} mm clear and locked")
        if y < CABLE_FROM_MM:
            print("monitor_mount: cable path not checked for this thin monitor")
            continue
        for name, t in (("jaw", s), ("front part", front), ("base", unit["base"])):
            ck.clear(f"cable and {name}", pipe, t)
        print(f"monitor_mount: cable of {a.CABLE_D} mm has a free path, bend radius {bend:.0f} mm")
        assert bend >= MIN_BEND, "the drawn cable is too sharp"
        if a.MON_T[0] < y < a.MON_T[1]:
            pipe.exportBrep(ck.BUILD + "/monitor_cable.brep")
    # the box of FreeCAD is loose on curved edges, so a thin slab finds the lower end
    cover = next(
        d / 100
        for d in range(0, 2000)
        if sh.overlap(front, sh.box((-60, -20, -90), (60, 0, -d / 100))) < ck.LIMIT_MM3
    )
    above = unit["base"].BoundBox.ZMin
    print(f"monitor_mount: covers {cover:.2f} mm of the front, light {above:.2f} mm above the edge")
    assert cover <= MAX_COVER, "the lip covers too much"
    assert above >= MIN_ABOVE, "the light is too low"
    ck.export(
        "monitor_mount",
        {"monitor_head": head, "monitor_front": front, "monitor_jaw": jaw},
    )


main()
