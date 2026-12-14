#!/usr/bin/env python3
"""
build_withdrawal_dates.py: write adopted withdrawal dates into iso3166.json

The one way a `withdrawal_date` value changes (docs/decisions/withdrawal-date.md).
It reads tools/withdrawal_evidence.json and, for every row with class
`iso_primary` and verdict `adopted`, sets the entry's `withdrawal_date` to the
row's `candidate`, the printed date of the ISO document that deletes the code.
A changed entry gets one line in its `note`, "withdrawal_date before v1.15.0:
<old value>", the convention v1.14.0 used for the values it corrected, and
the ledger row's `current` follows. Rows that are not adopted are never
touched.

Without --apply it prints what it would change and writes nothing. It does
not regenerate the exports: release.sh step 2 does (Rule 26).

Usage:
    python3 tools/build_withdrawal_dates.py            # show the plan
    python3 tools/build_withdrawal_dates.py --apply    # write it

Exit codes:
    0  planned or applied (also when nothing changes)
    1  an adopted row cannot be applied (no entry, no candidate)
    2  a file is missing or not valid JSON
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REGISTRY = "iso3166.json"
LEDGER = "tools/withdrawal_evidence.json"
NOTE_PREFIX = "withdrawal_date before v1.15.0: "


def load(root: Path, rel: str) -> Any:
    try:
        return json.loads((root / rel).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"error: {rel}: {exc}") from None


def plan(reg: dict[str, Any], ledger: dict[str, Any]) -> tuple[list[tuple[str, Any, str]], list[str]]:
    entries = {e["alpha_4"]: e for e in reg["countries"]["withdrawn"]}
    changes, problems = [], []
    for row in ledger["rows"]:
        if row.get("class") != "iso_primary" or row.get("verdict") != "adopted":
            continue
        entry = entries.get(row["alpha_4"])
        if entry is None or not row.get("candidate"):
            problems.append(f"{row['alpha_4']}: adopted, but no withdrawn entry or no candidate")
            continue
        if entry["withdrawal_date"] != row["candidate"]:
            changes.append((row["alpha_4"], entry["withdrawal_date"], row["candidate"]))
    return changes, problems


def apply(reg: dict[str, Any], ledger: dict[str, Any], changes: list[tuple[str, Any, str]]) -> None:
    entries = {e["alpha_4"]: e for e in reg["countries"]["withdrawn"]}
    rows = {r["alpha_4"]: r for r in ledger["rows"]}
    for a4, old, new in changes:
        entry = entries[a4]
        entry["withdrawal_date"] = new
        line = NOTE_PREFIX + ("null" if old is None else old)
        lines = (entry.get("note") or "").splitlines()
        lines = [l for l in lines if not l.startswith(NOTE_PREFIX)] + [line]
        entry["note"] = "\n".join(lines)
        rows[a4]["current"] = new


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Write adopted withdrawal dates into iso3166.json.")
    ap.add_argument("--apply", action="store_true", help="Write the changes (default: show them).")
    ap.add_argument("--root", type=Path, default=PROJECT_ROOT, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    root = args.root.resolve()
    reg, ledger = load(root, REGISTRY), load(root, LEDGER)
    changes, problems = plan(reg, ledger)
    for p in problems:
        print(f"  {p}", file=sys.stderr)
    if problems:
        return 1
    for a4, old, new in changes:
        print(f"  {a4}: withdrawal_date {old or 'null'} -> {new}")
    if not changes:
        print("nothing to change: every adopted row already equals iso3166.json")
        return 0
    if not args.apply:
        print(f"{len(changes)} change(s); run with --apply to write them")
        return 0
    apply(reg, ledger, changes)
    (root / REGISTRY).write_text(json.dumps(reg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (root / LEDGER).write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"applied {len(changes)} change(s) to {REGISTRY} and {LEDGER}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
