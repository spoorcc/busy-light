#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Off-centre press of the centre disc: rigid disc on lid, stop ring, switch and support springs.

Plan 17 (Draft) model as built: the disc flange sits under the lid plate (the lid holds it from
above), the split stop ring is STOP_TRAVEL below the flange, the plunger pad is PLUNGER_GAP above
the B3U actuator at the centre. The disc support springs are open (plan 17 O3): `Springs` adds a
translation and a tilt stiffness (three equal bridges at radius R: k_travel = 3 k,
k_tilt = 1.5 k R^2). MECH-010 (Draft) asks for a click at [2] to [5] N within [9] mm of the centre.

Section model in the press direction: the disc moves as w(x) = a + b x (down positive). Contacts
are unilateral and act at the flange edge x = +-r_edge (lid above, stop below); the switch is a
linear spring OP_FORCE / PRETRAVEL from the gap to the click, rigid where its body bottoms. The
convex contact problem is solved by trying every set of at most two active contacts.

Analysis only: rigid disc (plate bending is in fem_disc.py), no friction, no preload, the vertical
stack of check_tolerance (+-1.01 mm) is not in it. Run: python3 -I mech/analysis/button_press.py
"""

import itertools
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import housing_params as p  # noqa: E402

TOL = 1e-9
PIVOT_MIN = 1e-12  # a smaller pivot means the contact set is singular
K_MIN = 1e-6  # N/mm and N mm: keeps the free tilt of a centre press determined (no physical spring)
PRETRAVEL_SPREAD = (-0.10, 0.0, 0.20)  # B3U pre-travel 0.15 +0.2/-0.1 mm (sw-b3u-1000p.yaml)
OP_FORCE_TOL = 0.49  # N, B3U operating force 1.5 +-0.49 N (sw-b3u-1000p.yaml)
SWITCH_FREE = p.SW_FREE_TRAVEL  # 0.4 mm actuator travel to the body (ASSUMPTION A1)


@dataclass(frozen=True)
class Stack:
    gap: float  # pad to actuator at rest, mm
    pretravel: float  # actuator travel to the click, mm
    op_force: float  # switch force at the click, N
    stop: float  # flange to stop ring, mm
    r_edge: float  # radius of the lid and stop contacts, mm


@dataclass(frozen=True)
class Springs:
    k_travel: float = 0.0  # N/mm
    k_tilt: float = 0.0  # N mm per unit slope

    @staticmethod
    def bridges(k_each: float, radius: float, n: int = 3) -> "Springs":
        return Springs(k_travel=n * k_each, k_tilt=n * k_each * radius**2 / 2.0)


@dataclass
class State:
    centre: float
    tilt: float
    active: set = field(default_factory=set)
    stack: Stack | None = None
    switch_force: float = 0.0

    def w(self, x: float) -> float:
        return self.centre + self.tilt * x

    @property
    def switch_compression(self) -> float:
        return max(0.0, self.centre - self.stack.gap)

    @property
    def clicked(self) -> bool:
        return self.switch_compression >= self.stack.pretravel - TOL


def _solve_linear(m: list[list[float]], v: list[float]) -> list[float] | None:
    n = len(v)
    a = [row[:] + [v[i]] for i, row in enumerate(m)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(a[r][c]))
        if abs(a[piv][c]) < PIVOT_MIN:
            return None
        a[c], a[piv] = a[piv], a[c]
        for r in range(n):
            if r != c:
                f = a[r][c] / a[c][c]
                a[r] = [x - f * y for x, y in zip(a[r], a[c], strict=True)]
    return [a[i][n] / a[i][i] for i in range(n)]


def _constraints(st: Stack) -> dict[str, tuple[tuple[float, float], float]]:
    """g(q) = G . q + c >= 0 for q = (a, b)."""
    r = st.r_edge
    return {
        "lid_far": ((1.0, -r), 0.0),  # w(-r) >= 0
        "lid_near": ((1.0, r), 0.0),
        "stop_near": ((-1.0, -r), st.stop),  # s - w(r) >= 0
        "stop_far": ((-1.0, r), st.stop),
        "switch_body": ((-1.0, 0.0), st.gap + SWITCH_FREE),
    }


def solve(st: Stack, sp: Springs, force: float, r: float) -> State:
    """Equilibrium of the disc for `force` (N) at radius `r` (mm) in the +x direction."""
    k_sw = st.op_force / st.pretravel
    cons = _constraints(st)
    kt, kr = sp.k_travel + K_MIN, sp.k_tilt + K_MIN
    best: tuple[float, State] | None = None
    for engaged in (False, True):
        regime = ((1.0, 0.0), -st.gap) if engaged else ((-1.0, 0.0), st.gap)
        k = [[kt + (k_sw if engaged else 0.0), 0.0], [0.0, kr]]
        f = [force + (k_sw * st.gap if engaged else 0.0), force * r]
        names = list(cons)
        for size in range(3):
            for subset in itertools.combinations(names, size):
                g = [cons[n][0] for n in subset]
                c = [cons[n][1] for n in subset]
                m = [
                    [k[0][0], k[0][1]] + [-gi[0] for gi in g],
                    [k[1][0], k[1][1]] + [-gi[1] for gi in g],
                ]
                m += [[gi[0], gi[1]] + [0.0] * size for gi in g]
                sol = _solve_linear(m, f + [-ci for ci in c])
                if sol is None:
                    continue
                a, b, mus = sol[0], sol[1], sol[2:]
                if any(mu < -TOL for mu in mus):
                    continue
                if any(gg[0] * a + gg[1] * b + cc < -TOL for gg, cc in [*cons.values(), regime]):
                    continue
                c_sw = max(0.0, a - st.gap)
                energy = 0.5 * kt * a * a + 0.5 * kr * b * b + 0.5 * k_sw * c_sw * c_sw
                energy -= force * (a + b * r)
                body = mus[subset.index("switch_body")] if "switch_body" in subset else 0.0
                s = State(a, b, set(subset), st, k_sw * c_sw + body)
                if best is None or energy < best[0] - TOL:
                    best = (energy, s)
    if best is None:
        raise ValueError(f"no equilibrium for F {force} N at r {r} mm")
    return best[1]


def corners(st: Stack, stop_tol: float = p.STOP_TOL) -> list[Stack]:
    """Every combination of pre-travel, stop travel and operating force at their limits."""
    out = []
    for dpt in PRETRAVEL_SPREAD:
        for ds in (-stop_tol, 0.0, stop_tol):
            for dof in (-OP_FORCE_TOL, 0.0, OP_FORCE_TOL):
                out.append(
                    Stack(st.gap, st.pretravel + dpt, st.op_force + dof, st.stop + ds, st.r_edge)
                )
    return out


def largest_click_radius(
    st: Stack, sp: Springs, force: float, r_max: float, step: float = 0.1
) -> float:
    """Largest radius up to which every press of `force` clicks (from the centre outward); -1 if
    not even the centre clicks."""
    last = -1.0
    for i in range(int(round(r_max / step)) + 1):
        r = i * step
        if not solve(st, sp, force, r).clicked:
            break
        last = r
    return last


def click_force(st: Stack, sp: Springs, r: float, f_max: float = 50.0) -> float:
    """Smallest force (N) at radius r that clicks the switch (bisection); inf if f_max does not."""
    if not solve(st, sp, f_max, r).clicked:
        return math.inf
    lo, hi = 0.0, f_max
    for _ in range(60):
        mid = (lo + hi) / 2
        if solve(st, sp, mid, r).clicked:
            hi = mid
        else:
            lo = mid
    return hi


def nominal() -> Stack:
    return Stack(
        gap=p.PLUNGER_GAP,
        pretravel=p.SW_CLICK_MAX - 0.20,  # 0.15 nominal
        op_force=1.5,
        stop=p.STOP_TRAVEL,
        r_edge=p.FLANGE_R_OUT,
    )


SPRING_CASES = {
    "none (model as built)": Springs(),
    "3 bridges 0.5 N/mm at r 10": Springs.bridges(0.5, 10.0),
    "3 bridges 2 N/mm at r 10": Springs.bridges(2.0, 10.0),
    "tilt guide only (k_tilt 1e5)": Springs(0.0, 1e5),
}


def main() -> None:
    st = nominal()
    print(
        f"button_press: gap {st.gap} mm, pre-travel {st.pretravel:.2f} mm, stop {st.stop} mm, "
        f"edge r {st.r_edge} mm; MECH-010 draft: click at 2 to 5 N within 9 mm"
    )
    late = Stack(
        st.gap, st.pretravel + PRETRAVEL_SPREAD[-1], st.op_force + OP_FORCE_TOL, st.stop, st.r_edge
    )
    short = Stack(
        st.gap, st.pretravel + PRETRAVEL_SPREAD[-1], st.op_force, st.stop - p.STOP_TOL, st.r_edge
    )
    for name, sp in SPRING_CASES.items():
        print(f"\n== supports: {name}")
        print("  force to click (N) at r =      0     3     6     9 mm")
        for label, s in (("nominal", st), ("late, strong switch", late), ("short stop", short)):
            fs = [click_force(s, sp, r) for r in (0.0, 3.0, 6.0, 9.0)]
            print(f"  {label:25s}" + "".join(f"{f:6.2f}" for f in fs))
        r_nom = largest_click_radius(st, sp, 5.0, 9.0)
        print(f"  5 N clicks out to r {r_nom:.1f} mm nominal (MECH-010 draft: 9 mm)")
        for r in (0.0, 4.5, 9.0):
            s = solve(st, sp, 5.0, r)
            print(
                f"  5 N at r {r:4.1f}: centre {s.centre:.3f} mm, "
                f"tilt {math.degrees(s.tilt):+.2f} deg, "
                f"switch {s.switch_compression:.3f} mm / {s.switch_force:.2f} N, "
                f"{'click' if s.clicked else 'NO click'}, contacts {sorted(s.active)}"
            )


if __name__ == "__main__":
    main()
