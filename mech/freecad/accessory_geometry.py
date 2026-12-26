# SPDX-License-Identifier: Apache-2.0
"""Shapes of the accessories (library for the accessory_*.py generators and coupons.py).

Traces to MECH-007, MECH-017, MECH-018, MECH-019 (ADR-0045, plan 37 sections 4.3 to 4.8).
Accessory frame: mating face at z 0, body below, lugs up, in the entry position; a turn of
BAY_TURN_DEG locks it. The stand and the monitor mount have their own frames (accessory_params).
Each part prints without supports: slopes of 45 degrees, bridges of at most 13 mm. Exceptions are
in plan 37 (notes of the implementation).
"""

import math
import sys

import Part

sys.path.insert(0, "mech/analysis")
sys.path.insert(0, "mech/freecad")
import accessory_params as a  # noqa: E402
import bayonet_geometry as bg  # noqa: E402
import housing_params as p  # noqa: E402
import shapes as sh  # noqa: E402

V = sh.V
X_AXIS, Y_AXIS = V(1, 0, 0), V(0, 1, 0)
TURN = p.BAY_TURN_DEG
NEAR = 1e-2
POD_REAR = 9.5  # behind the slot of the monitor mount


def _is_circle_at(edge, z):
    return len(edge.Vertexes) == 1 and abs(edge.CenterOfMass.z - z) < NEAR


def _vertical(edge, length=1.0):
    return abs(edge.Vertexes[0].Z - edge.Vertexes[-1].Z) > length


def locked(shape):
    return bg.turned(shape, TURN)


def _lugs():
    return bg.accessory_ring(r_inner=a.RING_R_IN, r_outer=22.0, thick=1.0)


def _arrow(r_tip):
    """Arrow in the mating face at the angle of the connector (0 degrees when locked)."""
    r0, z = r_tip - a.ARROW_L, -a.ARROW_DEPTH
    pts = [(r0, -a.ARROW_W / 2, z), (r_tip, 0, z), (r0, a.ARROW_W / 2, z)]
    return sh.rot_z(sh.prism(pts, (0, 0, 1)), -TURN)


def screw_ring():
    r_out, t = p.D_OUT / 2, a.RING_T
    body = sh.cyl(r_out, t, (0, 0, -t)).cut(sh.cyl(a.RING_R_IN, t + 2, (0, 0, -t - 1)))
    body = bg.with_finger(body.fuse(_lugs()), t, r_out, r_out + a.SCREW_PAD_OUT)
    r_hole, r_head = a.SCREW_HOLE_D / 2, a.SCREW_HEAD_D / 2
    for k in a.SCREW_DEG:
        q = math.radians(k - TURN)
        x, y = a.SCREW_R * math.cos(q), a.SCREW_R * math.sin(q)
        depth = r_head - r_hole  # 90 degrees
        body = body.cut(sh.cyl(r_hole, 20, (x, y, -10)))
        body = body.cut(Part.makeCone(r_hole, r_head, depth, V(x, y, -0.3 - depth)))
        body = body.cut(sh.cyl(r_head, 3, (x, y, -0.31)))
    return body.cut(_arrow(r_out - 0.15)).removeSplitter()


def _click_edge(half_w, x, grow=0.0):
    """Ridge on the mating face, across an arm that points to +X."""
    h = a.CLICK_H + grow
    pts = [(x - h, -half_w, 0), (x, -half_w, h), (x + h, -half_w, 0)]
    return sh.prism(pts, (0, 2 * half_w, 0))


ARM_DEG = -90.0 - TURN  # the arm points down (-90) in the lock position


def stand_head():
    t, r = a.RING_T, a.STAND_HEAD_R
    body = sh.cyl(r, t, (0, 0, -t))
    half = a.ARM_W / 2
    arm = sh.box((0, -half, -t), (a.ARM_END, half, 0)).fuse(_click_edge(half, _arm_click_x()))
    body = body.fuse(sh.rot_z(arm, ARM_DEG)).cut(sh.cyl(a.RING_R_IN, 20, (0, 0, -10)))
    body = bg.with_finger(body.fuse(_lugs()), t, r, a.HEAD_PAD_R)
    return body.cut(_arrow(r - 0.4)).removeSplitter()


def _arm_click_x():
    return a.ARM_END - a.ARM_CLICK


def place_on_stand(shape):
    """Housing frame to stand frame: the arm (-Y) goes down into the plate, the face looks to -Y."""
    s = shape.copy()
    s.rotate(V(0, 0, 0), X_AXIS, a.TILT_DEG)
    th, mid = math.radians(a.TILT_DEG), a.RING_T / 2
    y = -a.ARM_END * math.cos(th) + mid * math.sin(th)
    z = -a.ARM_END * math.sin(th) - mid * math.cos(th)
    s.translate(V(0, a.PLATE_ARM_Y - y, a.PLATE_ARM_Z - z))
    return s


def _arm_slot():
    q, half = a.JOINT_PLAY, a.ARM_W / 2 + a.JOINT_PLAY
    s = sh.box((26.0, -half, -a.RING_T - q), (a.ARM_END + q, half, q))
    s = s.fuse(sh.moved(_click_edge(half, _arm_click_x(), 0.05), z=q))
    return place_on_stand(sh.rot_z(s, -90.0))


def _revolved(points):
    """Solid of revolution about Z from (r, z) points."""
    pts = [V(r, 0, z) for r, z in points]
    return Part.Face(Part.makePolygon([*pts, pts[0]])).revolve(V(0, 0, 0), sh.Z, 360)


def turning_plate():
    b, rn, rr = a.PLATE_Z, a.PLATE_NECK_R, a.PLATE_RIM_R
    z_cone = b + 1.5
    z_edge = z_cone + a.PLATE_R - rn
    top = b + a.PLATE_H
    s = _revolved(
        [
            (0, b),
            (rr - 0.5, b),
            (rr, b + 0.5),
            (rr, b + 0.8),
            (rn, b + 0.8),
            (rn, z_cone),
            (a.PLATE_R, z_edge),
            (a.PLATE_R, top),
            (0, top),
        ]
    )
    s = sh.rounded(s, 2.0, lambda e: _is_circle_at(e, top))
    s = s.fuse(sh.radial_box((rn - 0.3, rr - 0.1), a.CLIP_KEY_W, (b + 0.7, z_cone), 270.0))
    s = s.cut(sh.cyl(a.HOLE_R, 40, (0, a.HOLE_Y, -5))).removeSplitter()
    s = sh.rounded(
        s, 2.0, lambda e: _is_circle_at(e, top) and abs(e.CenterOfMass.y - a.HOLE_Y) < NEAR
    )
    low = Part.makeCone(a.HOLE_R + 1.0, a.HOLE_R, 1.0, V(0, a.HOLE_Y, b))
    return s.cut(low).cut(_arm_slot()).removeSplitter()


def clip_ring():
    """Open ring in the groove of the plate, put on from below. Its tooth ends the turn."""
    b = a.PLATE_Z
    ro, ri = a.CLIP_R, a.CLIP_R_IN
    s = _revolved(
        [
            (a.PLATE_RIM_R + 0.2, b + 0.1),
            (ro, b + 0.1),
            (ro, b + 1.7),
            (ro - 0.3, b + 2.0),
            (ri + 0.5, b + 2.0),
            (ri, b + 1.5),
            (ri, b + 0.9),
            (a.PLATE_RIM_R + 0.2, b + 0.9),
        ]
    )
    s = s.fuse(bg.sector(a.TOOTH_R, ro - 0.3, (1.0, b + 0.1), 90.0 - a.TOOTH_DEG / 2, a.TOOTH_DEG))
    slit = sh.radial_box((ri - 1, ro + 1), a.CLIP_KEY_W + 0.4, (b - 1, b + 3), 270.0)
    return s.cut(slit).removeSplitter()


def foot():
    b, rt = a.PLATE_Z, a.THROAT_R
    z_throat = b + 1.5 + a.PLATE_RIM_R - a.PLATE_NECK_R
    s = sh.cyl(a.FOOT_R, a.FOOT_H)
    s = sh.rounded(s, 4.0, lambda e: _is_circle_at(e, a.FOOT_H))
    up = a.FOOT_H - z_throat
    s = s.cut(Part.makeCone(rt, rt + up + 0.1, up + 0.1, V(0, 0, z_throat)))
    down = a.RECESS_R - rt
    s = s.cut(Part.makeCone(a.RECESS_R, rt, down, V(0, 0, z_throat - down)))
    s = s.cut(sh.cyl(a.RECESS_R, z_throat - down + 1, (0, 0, -1)))
    s = s.cut(sh.cyl(rt, 0.4, (0, 0, z_throat - 0.2)))
    span = 360.0 - 2 * a.TURN_DEG - a.TOOTH_DEG
    block = bg.sector(a.RECESS_R + 0.2, a.CLIP_R + 0.2, (b + 1.0, 0.0), 270.0 - span / 2, span)
    s = s.fuse(block)
    s = s.cut(sh.cyl(a.TPU_R[1], a.TPU_RECESS).cut(sh.cyl(a.TPU_R[0], 2, (0, 0, -0.5))))
    r = a.CHANNEL_R
    s = s.cut(sh.box((-r, 20, -1), (r, 60, 2.5))).cut(sh.cyl(r, 40, (0, 20, 2.5), Y_AXIS))
    for side in (-1, 1):
        s = s.fuse(
            sh.cyl(a.CHANNEL_NOSE_R, 5, (side * a.CHANNEL_NOSE_X, 38, a.CHANNEL_NOSE_R), Y_AXIS)
        )
    return s.removeSplitter()


def non_slip_ring():
    """TPU ring in the recess of the foot, with a gap at the cable channel; z -0.8 to 0.8."""
    e = a.TPU_EXCESS / 2
    s = sh.cyl(a.TPU_R[1] + e, a.TPU_T, (0, 0, -a.PAD_PROUD))
    s = s.cut(sh.cyl(a.TPU_R[0] - e, 9, (0, 0, -3)))
    return s.cut(sh.box((-a.CHANNEL_R - 1, 20, -3), (a.CHANNEL_R + 1, 60, 3)))


# ---- monitor mount
def _drop(r_disc, length, half_w, thick, y_neck):
    """Disc that flows with hollow curves into a neck to -Y."""
    r = (half_w**2 + y_neck**2 - r_disc**2) / (2 * (r_disc - half_w))
    cx, k = half_w + r, r_disc / (r_disc + r)
    tx, ty = cx * k, -y_neck * k
    half = math.atan2(y_neck - y_neck * k, cx - tx) / 2
    mx, my = cx - r * math.cos(half), -y_neck + r * math.sin(half)

    def arc(p0, p1, p2):
        return Part.Arc(V(*p0, 0), V(*p1, 0), V(*p2, 0)).toShape()

    def line(p0, p1):
        return Part.makeLine(V(*p0, 0), V(*p1, 0))

    h, yn, le = half_w, -y_neck, -length
    edges = [
        arc((tx, ty), (0, r_disc), (-tx, ty)),
        arc((-tx, ty), (-mx, my), (-h, yn)),
        line((-h, yn), (-h, le)),
        line((-h, le), (h, le)),
        line((h, le), (h, yn)),
        arc((h, yn), (mx, my), (tx, ty)),
    ]
    return Part.Face(Part.Wire(edges)).extrude(V(0, 0, thick))


def _monitor_head_body():
    t = a.RING_T
    return sh.moved(_drop(a.MON_HEAD_R, a.NECK_END, a.NECK_HALF_W, t, 31.0), z=-t)


def monitor_head():
    t = a.RING_T
    s = _monitor_head_body()
    s = sh.rounded(
        s,
        1.0,
        lambda e: (
            all(abs(v.Z + t) < NEAR for v in e.Vertexes)
            and max(v.Y for v in e.Vertexes) > -a.NECK_END + NEAR
        ),
    )
    half = a.NECK_HALF_W
    edge = sh.rot_z(_click_edge(half, a.NECK_END - a.NECK_CLICK), -90.0)
    q = a.NECK_SLIT / 2
    slit = sh.box((-q, -a.NECK_END - 1, -t - 1), (q, -(a.MON_AXIS_Z - a.POD_H) + 0.3, 2))
    s = sh.rot_z(s.fuse(edge).cut(slit), -TURN)
    s = s.cut(sh.cyl(a.RING_R_IN, 20, (0, 0, -10))).fuse(_lugs())
    s = bg.with_finger(s, t, a.MON_HEAD_R, a.HEAD_PAD_R)
    return s.cut(_arrow(a.MON_HEAD_R - 0.4)).removeSplitter()


def place_on_monitor(shape):
    s = shape.copy()
    s.rotate(V(0, 0, 0), X_AXIS, 90)
    s.translate(V(0, a.MON_BACK_Y, a.MON_AXIS_Z))
    return s


def _crescent():
    ri, ro = a.CRESCENT_R
    rm, w, half = (ri + ro) / 2, (ro - ri) / 2, a.CRESCENT_HALF_DEG
    s = bg.sector(ro, ri, (a.CRESCENT_T, 0), -90 - half, 2 * half)
    for side in (-1, 1):
        q = math.radians(-90 + side * half)
        s = s.fuse(sh.cyl(w, a.CRESCENT_T, (rm * math.cos(q), rm * math.sin(q), 0)))
    s = s.removeSplitter()
    s = sh.rounded(s, 1.0, lambda e: abs(e.CenterOfMass.z - a.CRESCENT_T) < NEAR)
    s.rotate(V(0, 0, 0), X_AXIS, 90)  # rounded side to the front (-Y), back at y 0
    return sh.moved(s, z=a.MON_AXIS_Z)


def _teeth():
    """Saw teeth in the underside of the tongue: they stop a move of the jaw to the rear."""
    out = []
    n = round((a.TOOTH_Y[1] - a.TOOTH_Y[0]) / a.TOOTH_PITCH)
    d, w = a.TOOTH_DEPTH, a.TOOTH_HALF_W
    for i in range(n):
        y = a.TOOTH_Y[0] + i * a.TOOTH_PITCH
        pts = [(-w, y, -0.05), (-w, y + d + 0.05, -0.05), (-w, y + d + 0.05, d), (-w, y + d, d)]
        out.append(sh.prism(pts, (2 * w, 0, 0)))
    return Part.makeCompound(out)


def _slot_rib():
    """Rib across the slot: it halves the bridge of the rear wall in the print."""
    y0, y1 = a.MON_BACK_Y - a.JOINT_PLAY - 0.1, a.MON_BACK_Y + a.RING_T + a.JOINT_PLAY + 0.1
    z0, z1 = a.FLOOR_T - 0.1, a.FRONT_WALL_H - 0.3
    pts = [(-1.0, y0, z0), (-1.0, y1, z0), (-1.0, y1, z1 + y1 - y0), (-1.0, y0, z1)]
    return sh.prism(pts, (2.0, 0, 0))


def monitor_front():
    hx, y0 = a.POD_HALF_X, a.POD_Y
    # wall in front of the neck: its slope follows the circle of the light
    wall = sh.box((-hx, -0.05, 0), (hx, y0 + 0.2, a.FRONT_WALL_H))
    r0, r1 = a.CRESCENT_R[0], p.D_OUT / 2 + 0.3
    inner = Part.makeCone(r0, r1, r0 - r1, V(0, 0, a.MON_AXIS_Z), Y_AXIS)
    inner = inner.fuse(sh.cyl(r0, 1.0, (0, -1.0, a.MON_AXIS_Z), Y_AXIS))
    inner = inner.fuse(sh.cyl(r1, y0, (0, 0, a.MON_AXIS_Z), Y_AXIS))
    # domed pod behind the light
    e = Part.Ellipse(V(0, 0, 0), hx, a.POD_DEPTH).toShape()
    pod = sh.moved(Part.Face(Part.Wire(e)).extrude(V(0, 0, a.POD_H)), y=y0)
    pod = pod.common(sh.box((-hx - 1, y0, -1), (hx + 1, 40, 30)))
    pod = sh.rounded(
        pod,
        4.0,
        lambda q: min(v.Z for v in q.Vertexes) > a.POD_H - NEAR and q.CenterOfMass.y > y0 + 0.4,
    )
    # 45 degrees, so that the sides and the rib grow from the front wall in the print
    z0, y1 = a.FRONT_WALL_H, y0 - 0.25
    pts = [(-hx - 1, y1, z0), (-hx - 1, y1 + 20, z0 + 20), (-hx - 1, y1, z0 + 20)]
    pod = pod.cut(sh.prism(pts, (2 * hx + 2, 0, 0)))
    body = _crescent().fuse(wall.cut(inner)).fuse(pod)
    half = a.TONGUE_W / 2
    tongue = sh.box((-half, 2.0, 0), (half, a.TONGUE_END, a.TONGUE_T))
    tongue = sh.rounded(
        tongue, half - 0.1, lambda q: _vertical(q) and q.Vertexes[0].Y > a.TONGUE_END - 1
    )
    tongue = sh.rounded(
        tongue,
        1.4,
        lambda q: abs(q.CenterOfMass.z - a.TONGUE_T) < NEAR and q.CenterOfMass.y > POD_REAR,
    )
    body = body.fuse(tongue.cut(_teeth()))
    # slot for the neck, with the rib in the middle
    q = a.JOINT_PLAY
    ys = (a.MON_BACK_Y - q, a.MON_BACK_Y + a.RING_T + q)
    for side in (-1, 1):
        xs = sorted((side * 1.0, side * (a.NECK_HALF_W + q)))
        body = body.cut(sh.box((xs[0], ys[0], a.FLOOR_T), (xs[1], ys[1], 30)))
    edge = sh.rot_z(_click_edge(a.NECK_HALF_W + q, a.NECK_END - a.NECK_CLICK, 0.05), -90.0)
    body = body.cut(place_on_monitor(sh.moved(edge, z=q)))
    # above the neck the head gets wider: the same play there
    for dx in (-q, q):
        for dy in (-q, q):
            body = body.cut(sh.moved(place_on_monitor(_monitor_head_body()), x=dx, y=dy))
    body = body.fuse(_slot_rib())
    return body.removeSplitter()


def _cable_hook(x, y, z0, z1):
    """Open ring to +Y with round lips."""
    r, w, h = a.CABLE_HOOK_R_IN, a.CABLE_HOOK_WALL, z1 - z0
    s = sh.cyl(r + w, h, (x, y, z0)).cut(sh.cyl(r, h + 2, (x, y, z0 - 1)))
    m = a.CABLE_HOOK_MOUTH / 2
    s = s.cut(sh.box((x - m, y, z0 - 1), (x + m, y + 9, z1 + 1)))
    rm, lip = r + w / 2, w / 2 + 0.05
    half = math.asin(min(1.0, (m + lip) / rm))
    for side in (-1, 1):
        q = math.pi / 2 + side * half
        s = s.fuse(sh.cyl(lip, h, (x + rm * math.cos(q), y + rm * math.sin(q), z0)))
    return s


HOOK_AT = (13.9, 17.0)  # cable hook on the jaw


def monitor_jaw():
    """Round paddle that flows into a sleeve on the tongue; y 0 is its front face."""
    hw, z0, z1 = a.JAW_HALF_W, *a.JAW_STRIP_Z
    neck = a.JAW_DROP + z1
    paddle = _drop(a.JAW_DISC_R, neck + 0.01, hw, a.JAW_DISC_T, neck - 1.5)
    paddle.rotate(V(0, 0, 0), X_AXIS, -90)
    paddle = sh.moved(paddle, z=-a.JAW_DROP)
    y0, y1 = a.JAW_BACK, a.JAW_END
    s = sh.box((-hw, y0, z0), (hw, y1, a.JAW_TOP))
    s = sh.rounded(s, hw - 1.0, lambda e: _vertical(e, 5) and y1 - 1 < e.Vertexes[0].Y)
    s = sh.rounded(
        s,
        3.0,
        lambda e: min(v.Z for v in e.Vertexes) > a.JAW_TOP - NEAR and e.CenterOfMass.y > y0 + 0.1,
    )
    x, y = HOOK_AT
    reach = x + 3.04 - (hw - 0.2)
    pts = [
        (6.5, y - 3.04 - reach, -2.0),
        (hw - 0.2, y - 3.04 - reach, -2.0),
        (x + 3.04, y - 3.04, -2.0),
        (x, y, -2.0),
        (6.5, y, -2.0),
    ]
    gusset = sh.prism(pts, (0, 0, 5.0)).cut(sh.cyl(a.CABLE_HOOK_R_IN, 9, (x, y, -4)))
    s = s.fuse(gusset).fuse(_cable_hook(x, y, -2.0, 3.0))
    # the sleeve grows at 45 degrees from the strip
    w = 40.0
    pts = [(-w, y0 - 9, z1), (-w, y0, z1), (-w, y0 + 12, z1 + 12), (-w, y0 - 9, z1 + 12)]
    s = s.cut(sh.prism(pts, (2 * w, 0, 0)))
    s = s.fuse(sh.box((-hw, 0, z0), (hw, y0 + 3, z1)))
    paddle = sh.rounded(
        paddle, 1.1, lambda e: abs(e.CenterOfMass.y - a.JAW_DISC_T) < NEAR and e.CenterOfMass.z < 0
    )
    s = s.fuse(paddle)
    ch = a.TONGUE_W / 2 + 0.25
    s = s.cut(sh.box((-ch, -1, z1), (ch, 40, a.TONGUE_T + 0.25)))
    # spring with a pawl in the strip
    r, h = a.SPRING_ROOT_Y, a.SPRING_HALF_W
    for side in (-1, 1):
        xs = sorted((side * h, side * (h + 0.7)))
        s = s.cut(sh.box((xs[0], r, -9), (xs[1], 40, 0)))
    s = s.cut(sh.box((-h, r, -9), (h, 40, z1 - a.SPRING_T)))
    grip = sh.box((-h, y1 - 1.5, z0), (h, y1 + 3.0, z1))
    grip = sh.rounded(grip, 2.6, lambda e: _vertical(e) and y1 + 2 < e.Vertexes[0].Y)
    ramp = [(-h, y1 - 1.5 - 1.6, z1 - 0.5), (-h, y1 - 1.4, z1 - 0.5), (-h, y1 - 1.4, z0)]
    s = s.fuse(sh.prism(ramp, (2 * h, 0, 0))).fuse(grip)
    s = s.fuse(sh.box((-h, y1 - 9, z1 - a.SPRING_T), (h, y1, z1)))
    yp, ph = a.SPRING_PAWL_Y, a.PAWL_H
    pawl = [
        (-h + 0.4, yp - ph - 0.05, z1 - 0.05),
        (-h + 0.4, yp, z1 - 0.05),
        (-h + 0.4, yp, z1 + ph),
    ]
    return s.fuse(sh.prism(pawl, (2 * h - 0.8, 0, 0))).removeSplitter()


def cable(points, diameter):
    """Pipe along a smooth curve; returns the shape and its smallest bend radius."""
    curve = Part.BSplineCurve()
    curve.interpolate([V(*q) for q in points])
    t0, t1 = curve.FirstParameter, curve.LastParameter
    ring = Part.Wire(Part.makeCircle(diameter / 2, V(*points[0]), curve.tangent(t0)[0]))
    bend = max(curve.curvature(t0 + (t1 - t0) * i / 200) for i in range(201))
    return Part.Wire(curve.toShape()).makePipe(ring), 1.0 / bend
