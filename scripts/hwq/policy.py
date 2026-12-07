# SPDX-License-Identifier: Apache-2.0
"""Per-board facts of the quality gate (plan 12): rails, sources, connectors, pin policy, pairs,
layers, waivers.

The policy file is provisional until the owner approves it (plan 12, A7); no code protects its path.
The gate reads it and prints its hash; no generator writes it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from hwq.findings import Waiver

SCHEMA = 1
KEYS = {
    "schema",
    "board",
    "ground_nets",
    "rails",
    "rail_sources",
    "connectors",
    "protection_refs",
    "exposed_nets",
    "mcu",
    "diff_pairs",
    "layers",
    "waivers",
}
MCU_KEYS = {"ref", "debug_pins", "strap_pins", "reserved_pins"}
LAYER_KEYS = {"count", "adr", "board_file", "two_layer_evidence"}  # board_profile: gone (plan 20)
MIN_REASON_LEN = 15


class PolicyError(ValueError):
    """The policy file is missing, unreadable or has unknown or missing keys."""


@dataclass(frozen=True)
class RailSource:
    net: str
    ref: str
    pin: str


@dataclass(frozen=True)
class DiffPair:
    """One leg is a chain of nets (for example connector to ESD array, ESD array to MCU)."""

    p: tuple[str, ...]
    n: tuple[str, ...]

    @property
    def where(self) -> str:
        return "+".join(self.p) + "/" + "+".join(self.n)


@dataclass(frozen=True)
class Mcu:
    ref: str
    debug_pins: list[str]
    strap_pins: list[str]
    reserved_pins: dict[str, str]


@dataclass(frozen=True)
class Layers:
    count: int
    adr: str
    board_file: str  # repository path of the board the evidence must name (plan 20)
    two_layer_evidence: str | None


@dataclass(frozen=True)
class Policy:
    board: str
    ground_nets: list[str]
    rails: list[str]
    rail_sources: list[RailSource]
    connectors: list[str]
    protection_refs: list[str]
    exposed_nets: dict[str, str]
    mcu: Mcu
    diff_pairs: list[DiffPair]
    layers: Layers
    waivers: list[Waiver]


def _chain(value: Any) -> tuple[str, ...]:
    """A net name, or a list of net names that form one leg."""
    nets = [value] if isinstance(value, str) else list(value)
    if not nets or not all(isinstance(n, str) and n for n in nets):
        raise PolicyError(f"a diff_pairs leg must be a net name or a list of net names: {value!r}")
    return tuple(nets)


def _check_keys(name: str, data: dict[str, Any], expected: set[str]) -> None:
    missing, extra = expected - set(data), set(data) - expected
    if missing or extra:
        raise PolicyError(f"{name}: missing {sorted(missing)}, unknown {sorted(extra)}")


def load_policy(path: Path) -> Policy:
    """Read and validate the policy. Raises `PolicyError` for any problem."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise PolicyError(f"cannot read policy {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise PolicyError("policy is not an object")
    data = {k: v for k, v in data.items() if not k.startswith("_")}
    _check_keys("policy", data, KEYS)
    if data["schema"] != SCHEMA:
        raise PolicyError(f"policy schema {data['schema']!r} is not {SCHEMA}")
    _check_keys("mcu", data["mcu"], MCU_KEYS)
    _check_keys("layers", data["layers"], LAYER_KEYS)
    if not data["rails"] or not data["ground_nets"]:
        raise PolicyError("rails and ground_nets must not be empty")
    if not data["mcu"]["debug_pins"]:
        raise PolicyError("mcu.debug_pins must not be empty (an empty list turns SQ-10 off)")
    for e in data["exposed_nets"]:
        if len(str(e.get("reason", "")).strip()) < MIN_REASON_LEN:
            raise PolicyError(
                f"exposed net {e.get('net')!r} needs a written reason of at least "
                f"{MIN_REASON_LEN} characters (SQ-09)"
            )
    try:
        return Policy(
            board=str(data["board"]),
            ground_nets=[str(x) for x in data["ground_nets"]],
            rails=[str(x) for x in data["rails"]],
            rail_sources=[
                RailSource(str(r["net"]), str(r["ref"]), str(r["pin"]))
                for r in data["rail_sources"]
            ],
            connectors=[str(x) for x in data["connectors"]],
            protection_refs=[str(x) for x in data["protection_refs"]],
            exposed_nets={str(e["net"]): str(e["reason"]) for e in data["exposed_nets"]},
            mcu=Mcu(
                ref=str(data["mcu"]["ref"]),
                debug_pins=[str(x) for x in data["mcu"]["debug_pins"]],
                strap_pins=[str(x) for x in data["mcu"]["strap_pins"]],
                reserved_pins={str(k): str(v) for k, v in data["mcu"]["reserved_pins"].items()},
            ),
            diff_pairs=[DiffPair(_chain(d["p"]), _chain(d["n"])) for d in data["diff_pairs"]],
            layers=Layers(
                count=int(data["layers"]["count"]),
                adr=str(data["layers"]["adr"]),
                board_file=str(data["layers"]["board_file"]),
                two_layer_evidence=(
                    None
                    if data["layers"]["two_layer_evidence"] is None
                    else str(data["layers"]["two_layer_evidence"])
                ),
            ),
            waivers=[
                Waiver(str(w["rule"]), str(w["where"]), str(w["dev"]), str(w["reason"]))
                for w in data["waivers"]
            ],
        )
    except (KeyError, TypeError) as exc:
        raise PolicyError(f"policy entry is malformed: {exc!r}") from exc
