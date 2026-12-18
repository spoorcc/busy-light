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
AVL_DIR = ROOT / "sourcing" / "avl"
PART_FIELDS = frozenset(
    {
        "schema_version",
        "key",
        "footprint",
        "part",
        "order_numbers",
        "no_order_number_reason",
        "lifecycle",
        "provenance",
    }
)
LIFECYCLE_FIELDS = frozenset({"state", "checked_on", "source", "decision"})
STATES = frozenset({"active", "nrnd", "eol", "unknown"})
DECISION = re.compile(r"^(ADR-\d{4}|docs/journal/[^#\s]+\.md#D\d+)$")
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


# ----------------------------------------------------------------------------- part records
def slug(text: str) -> str:
    """Case-folded text; runs of other characters become one `-`; ends trimmed."""
    return re.sub(r"[^a-z0-9]+", "-", text.casefold()).strip("-")


def record_file_name(key: str, footprint: str | None) -> str:
    """`<slug(key)>.yaml`, or `<slug(key)>--<slug(footprint)>.yaml` for a footprint record."""
    name = slug(key)
    if footprint is not None:
        name += "--" + slug(footprint)
    if not slug(key) or (footprint is not None and not slug(footprint)):
        raise _fail(name, "the key or footprint has no letter or digit to make a file name from")
    return name + ".yaml"


def _text(where: str, value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise _fail(where, "expected a non-empty quoted string")
    return value


def _check_lifecycle(where: str, data: Any) -> None:
    if not isinstance(data, dict):
        raise _fail(where, "lifecycle must be a mapping")
    if set(data) != LIFECYCLE_FIELDS:
        raise _fail(where, f"lifecycle needs exactly {sorted(LIFECYCLE_FIELDS)}")
    if data["state"] not in STATES:
        raise _fail(where, f"state must be one of {sorted(STATES)}")
    if data["state"] == "unknown":
        if data["checked_on"] is not None or data["source"] is not None:
            raise _fail(where, "state unknown has no checked_on and no source")
    else:
        if not isinstance(data["checked_on"], str) or not DATE.match(data["checked_on"]):
            raise _fail(where, "a state other than unknown needs checked_on as a quoted YYYY-MM-DD")
        _text(where + " source", data["source"])
    decision = data["decision"]
    if decision is not None and (not isinstance(decision, str) or not DECISION.match(decision)):
        raise _fail(where, "decision must be ADR-nnnn, <journal file>#Dn or null")


def _check_part(where: str, data: Any, suppliers: dict[str, dict[str, Any]]) -> None:
    if not isinstance(data, dict):
        raise _fail(where, "the record must be a mapping")
    unknown = set(data) - PART_FIELDS
    if unknown:
        raise _fail(where, f"unknown field(s) {sorted(unknown)}")
    missing = PART_FIELDS - set(data)
    if missing:
        raise _fail(where, f"missing field(s) {sorted(missing)}")
    if data["schema_version"] != SCHEMA_VERSION:
        raise _fail(where, f'schema_version must be the quoted string "{SCHEMA_VERSION}"')
    _text(where + " key", data["key"])
    if data["footprint"] is not None:
        _text(where + " footprint", data["footprint"])
    part = data["part"]
    if not isinstance(part, dict) or set(part) != {"manufacturer", "mpn"}:
        raise _fail(where, "part needs exactly manufacturer and mpn")
    _text(where + " manufacturer", part["manufacturer"])
    _text(where + " mpn", part["mpn"])
    orders = data["order_numbers"]
    if not isinstance(orders, dict):
        raise _fail(where, "order_numbers must be a mapping of shop name to order number")
    for shop, number in orders.items():
        if shop not in suppliers:
            raise _fail(where, f"order_numbers names the shop {shop!r} with no shop record")
        _text(where + f" order number of {shop}", number)
    reason = data["no_order_number_reason"]
    if orders and reason is not None:
        raise _fail(where, "no_order_number_reason only when order_numbers is empty")
    if not orders:
        _text(where + " no_order_number_reason", reason)
    _check_lifecycle(where, data["lifecycle"])
    _text(where + " provenance", data["provenance"])


def _load_one(path: Path, suppliers: dict[str, dict[str, Any]]) -> dict[str, Any]:
    where = path.name
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise _fail(where, f"cannot parse: {exc}") from exc
    if not isinstance(data, dict):
        raise _fail(where, "the record must be a mapping")
    _check_part(where, data, suppliers)
    expected = record_file_name(data["key"], data["footprint"])
    if path.name != expected:
        raise _fail(where, f"file name must be {expected}")
    return data


def load_records(
    folder: Path = AVL_DIR, suppliers: dict[str, dict[str, Any]] | None = None
) -> dict[tuple[str, str | None], dict[str, Any]]:
    """Every part record of `sourcing/avl/`, keyed by (key, footprint). Fails closed (AvlError)."""
    if not folder.is_dir():
        raise AvlError(f"{folder}: the part record folder is missing")
    files = sorted(folder.glob("*.yaml"))
    if not files:
        raise AvlError(f"{folder}: no part record")
    shops = load_suppliers() if suppliers is None else suppliers
    records: dict[tuple[str, str | None], dict[str, Any]] = {}
    for path in files:
        rec = _load_one(path, shops)
        ident = (rec["key"], rec["footprint"])
        if ident in records:
            raise _fail(path.name, f"duplicate record for {ident}")
        records[ident] = rec
    return records


def resolve(
    value: str, footprint: str, records: dict[tuple[str, str | None], dict[str, Any]]
) -> dict[str, Any] | None:
    """The record of a symbol: value and footprint first, else the value alone (plan 26 A2)."""
    fp = footprint.split(":", 1)[-1]
    return records.get((value, fp)) or records.get((value, None))


def as_entry(rec: dict[str, Any]) -> dict[str, str]:
    """The BOM fields of one record (LCSC empty without a number), as sourcing.py uses them."""
    return {
        "MPN": rec["part"]["mpn"],
        "Manufacturer": rec["part"]["manufacturer"],
        "LCSC": rec["order_numbers"].get("lcsc", ""),
        "Evidence": rec["provenance"],
    }
