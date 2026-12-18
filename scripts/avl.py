# SPDX-License-Identifier: Apache-2.0
"""Loader of the sourcing records (plan 26, ADR-0037, HW-026 to HW-029).

`sourcing/suppliers/<name>.yaml` holds one shop record per shop. `sourcing/avl/` holds the part
records (plan 26 S2, not loaded here yet). Both loaders fail closed: a missing folder, no record, a
parse error, a wrong type, an unknown or missing field, or a value outside its list raises
AvlError. Nothing is guessed or defaulted.

Usage: from avl import load_suppliers; shops = load_suppliers()
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
SUPPLIER_DIR = ROOT / "sourcing" / "suppliers"
SCHEMA_VERSION = "1"
SHOP_FIELDS = frozenset({"schema_version", "name", "roles", "status", "facts", "not_read"})
FACT_FIELDS = frozenset({"text", "source", "read_on", "verified"})
ROLES = frozenset({"distributor", "assembler", "pcb-fab"})
STATUSES = frozenset({"used", "candidate"})
VERIFIED = frozenset({"true", "false"})
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class AvlError(Exception):
    """A sourcing record is missing, unreadable or does not follow its format."""


def _fail(where: str, msg: str) -> AvlError:
    return AvlError(f"{where}: {msg}")


def _str_list(where: str, value: Any) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise _fail(where, "expected a list of strings")
    return value


def _check_fact(where: str, fact: Any) -> None:
    if not isinstance(fact, dict):
        raise _fail(where, "a fact must be a mapping")
    unknown = set(fact) - FACT_FIELDS
    if unknown:
        raise _fail(where, f"unknown fact field(s) {sorted(unknown)}")
    missing = FACT_FIELDS - set(fact)
    if missing:
        raise _fail(where, f"fact without {sorted(missing)}")
    if not all(isinstance(fact[k], str) and fact[k].strip() for k in FACT_FIELDS):
        raise _fail(where, "every fact field must be a non-empty quoted string")
    if fact["verified"] not in VERIFIED:
        raise _fail(where, 'verified must be "true" or "false"')
    if not DATE.match(fact["read_on"]):
        raise _fail(where, "read_on must be YYYY-MM-DD")


def _check_shop(where: str, data: Any, stem: str) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise _fail(where, "the record must be a mapping")
    unknown = set(data) - SHOP_FIELDS
    if unknown:
        raise _fail(where, f"unknown field(s) {sorted(unknown)}")
    missing = SHOP_FIELDS - set(data)
    if missing:
        raise _fail(where, f"missing field(s) {sorted(missing)}")
    if data["schema_version"] != SCHEMA_VERSION:
        raise _fail(where, f'schema_version must be the quoted string "{SCHEMA_VERSION}"')
    if data["name"] != stem:
        raise _fail(where, f"name {data['name']!r} must equal the file name")
    roles = _str_list(where + " roles", data["roles"])
    if not roles or not set(roles) <= ROLES:
        raise _fail(where, f"roles must be one or more of {sorted(ROLES)}")
    if data["status"] not in STATUSES:
        raise _fail(where, f"status must be one of {sorted(STATUSES)}")
    if not isinstance(data["facts"], list):
        raise _fail(where, "facts must be a list")
    for i, fact in enumerate(data["facts"]):
        _check_fact(f"{where} facts[{i}]", fact)
    _str_list(where + " not_read", data["not_read"])
    return data


def load_suppliers(folder: Path = SUPPLIER_DIR) -> dict[str, dict[str, Any]]:
    """Every shop record of `sourcing/suppliers/`, keyed by shop name. Fails closed (AvlError)."""
    if not folder.is_dir():
        raise AvlError(f"{folder}: the supplier folder is missing")
    files = sorted(folder.glob("*.yaml"))
    if not files:
        raise AvlError(f"{folder}: no shop record")
    shops: dict[str, dict[str, Any]] = {}
    for path in files:
        where = path.name
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            raise _fail(where, f"cannot parse: {exc}") from exc
        shop = _check_shop(where, data, path.stem)
        if shop["name"] in shops:
            raise _fail(where, f"duplicate shop {shop['name']!r}")
        shops[shop["name"]] = shop
    return shops
