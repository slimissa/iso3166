#!/usr/bin/env python3
"""
check_withdrawal_evidence.py: the `withdrawal_date` evidence ledger is well formed

tools/withdrawal_evidence.json holds one row per withdrawn entry of
iso3166.json, keyed by alpha_4 (docs/decisions/withdrawal-date.md). The value
of `withdrawal_date` is the printed issue date of the ISO document that
deletes the code; a decision date (`decided`) and an event date (`event`) are
recorded and never adopted.

Rules:
 1. One row per withdrawn entry, sorted by alpha_4; every row has exactly
    the ledger's keys; `class` and `verdict` are from closed vocabularies.
 2. `current` equals the entry's `withdrawal_date` in iso3166.json, and
    `alpha_2` the entry's alpha-2.
 3. `adopted` only with class `iso_primary`, and `iso_primary` only adopted.
    An adopted row has a document with a number, a printed date, a title, a
    file name, a locator and the sha256 of the bytes read; its candidate
    equals the document's printed date and `current`.
 4. `lead_only` holds a null value; `inference` a date.
 5. A `conflict` row has a document and a candidate that differs from
    `current`.
 6. Every date is YYYY-MM-DD or null; an adopted value is never the row's
    `decided` date.
 7. Succession: when a withdrawn row and a `replaced_by` successor are dated
    by the same ISO document (the same document number in this ledger and
    in tools/introduced_evidence.json, both adopted), `withdrawal_date`
    equals the successor's `introduced`.

ISO documents are not committed; the ledger cites them by number, printed
date, file name and sha256.

Usage:
    python3 tools/check_withdrawal_evidence.py
    python3 tools/check_withdrawal_evidence.py --root path/to/repo

Exit codes:
    0  the ledger is well formed and agrees with the tree
    1  a rule failed (each problem is printed)
    2  a file is missing or not valid JSON (nothing was checked)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LEDGER = "tools/withdrawal_evidence.json"
KEYS = ("alpha_4", "alpha_2", "current", "candidate", "class", "document", "decided",
        "event", "inference", "verdict", "reading")
DOC_KEYS = ("number", "printed_date", "title", "file", "sha256", "locator", "retrieved")
CLASSES = ("iso_primary", "inference", "lead_only")
VERDICTS = ("adopted", "unconfirmed", "conflict")
SHA256 = re.compile(r"^[0-9a-f]{64}$")


class InputError(Exception):
    pass


def is_date(value: Any) -> bool:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def load(root: Path, rel: str) -> Any:
    path = root / rel
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise InputError(f"{rel}: cannot read: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"{rel}: invalid JSON: {exc}") from exc


def doc_number(row: dict[str, Any]) -> str | None:
    doc = row.get("doc") or row.get("document")
    return doc.get("number") if isinstance(doc, dict) else None


def document_problems(tag: str, doc: Any) -> list[str]:
    if not isinstance(doc, dict):
        return [f"{tag}: document is not an object"]
    out = []
    if tuple(sorted(doc)) != tuple(sorted(DOC_KEYS)):
        out.append(f"{tag}: document keys {sorted(doc)} are not {sorted(DOC_KEYS)}")
    for key in ("number", "title", "file", "locator", "retrieved"):
        if not isinstance(doc.get(key), str) or not doc.get(key):
            out.append(f"{tag}: document.{key} is missing")
    if doc.get("printed_date") is not None and not is_date(doc.get("printed_date")):
        out.append(f"{tag}: document.printed_date {doc.get('printed_date')!r} is not a date")
    if not isinstance(doc.get("sha256"), str) or not SHA256.fullmatch(doc["sha256"]):
        out.append(f"{tag}: document.sha256 is not 64 lowercase hex digits")
    return out


def row_problems(row: Any, entry: dict[str, Any] | None) -> list[str]:
    if not isinstance(row, dict):
        return [f"row {row!r}: not an object"]
    tag = row.get("alpha_4", "?")
    if tuple(row) != KEYS:
        return [f"{tag}: keys {list(row)} are not {list(KEYS)} in that order"]
    out = []
    cls, verdict, cur, cand, doc = (row["class"], row["verdict"], row["current"],
                                    row["candidate"], row["document"])
    if cls not in CLASSES:
        out.append(f"{tag}: class {cls!r} is not one of {CLASSES}")
    if verdict not in VERDICTS:
        out.append(f"{tag}: verdict {verdict!r} is not one of {VERDICTS}")
    if entry is None:
        out.append(f"{tag}: no withdrawn entry has this alpha_4")
    else:
        if row["alpha_2"] != entry.get("alpha_2"):
            out.append(f"{tag}: alpha_2 {row['alpha_2']!r} but the entry's is {entry.get('alpha_2')!r}")
        if cur != entry.get("withdrawal_date"):
            out.append(f"{tag}: current {cur!r} but iso3166.json withdrawal_date is "
                       f"{entry.get('withdrawal_date')!r}")
    for key in ("current", "candidate", "decided"):
        if row[key] is not None and not is_date(row[key]):
            out.append(f"{tag}: {key} {row[key]!r} is not a date or null")
    for key in ("event", "inference"):
        value = row[key]
        if value is None:
            continue
        if (not isinstance(value, dict) or sorted(value) != ["date", "source"]
                or not is_date(value.get("date")) or not value.get("source")):
            out.append(f"{tag}: {key} must be null or {{date, source}} with a real date")
    if not isinstance(row["reading"], str) or len(row["reading"]) < 20:
        out.append(f"{tag}: reading must say what the page shows")
    if doc is not None:
        out += document_problems(tag, doc)
    if (verdict == "adopted") != (cls == "iso_primary"):
        out.append(f"{tag}: verdict {verdict!r} with class {cls!r}: only an iso_primary row "
                   "is adopted, and an iso_primary row is adopted")
    if verdict == "adopted":
        if not isinstance(doc, dict):
            out.append(f"{tag}: adopted without a document")
        else:
            if cand is None or cand != doc.get("printed_date"):
                out.append(f"{tag}: adopted candidate {cand!r} is not the document's printed date "
                           f"{doc.get('printed_date')!r}")
        if cand != cur:
            out.append(f"{tag}: adopted candidate {cand!r} but the value is {cur!r}")
        if row["decided"] is not None and row["decided"] == cur:
            out.append(f"{tag}: the decision date {row['decided']} is adopted; it is only recorded")
    if cls == "lead_only" and cur is not None:
        out.append(f"{tag}: lead_only holds a null value, not {cur!r}")
    if cls == "inference" and cur is None:
        out.append(f"{tag}: inference holds a kept date, not null")
    if verdict == "conflict":
        if doc is None:
            out.append(f"{tag}: conflict without a document")
        if cand == cur:
            out.append(f"{tag}: conflict but the candidate equals the value")
    return out


def succession_problems(rows: list[dict[str, Any]], entries: dict[str, dict[str, Any]],
                        introduced_rows: dict[str, dict[str, Any]],
                        active: dict[str, dict[str, Any]]) -> list[str]:
    """Rule 7: one document dates both ends of a succession."""
    out = []
    for row in rows:
        if row.get("verdict") != "adopted":
            continue
        entry = entries.get(row.get("alpha_4"))
        if entry is None:
            continue
        number = doc_number(row)
        for succ in entry.get("replaced_by") or []:
            irow = introduced_rows.get(succ)
            if not irow or irow.get("verdict") != "adopted" or doc_number(irow) != number:
                continue
            introduced = (active.get(succ) or {}).get("introduced", irow.get("current"))
            if introduced != row["current"]:
                out.append(f"{row['alpha_4']}: withdrawn {row['current']} by {number}, but the "
                           f"successor {succ} is introduced {introduced} by the same document")
    return out


def check(root: Path) -> list[str]:
    reg = load(root, "iso3166.json")
    ledger = load(root, LEDGER)
    introduced = load(root, "tools/introduced_evidence.json")
    withdrawn = reg["countries"]["withdrawn"]
    entries = {e["alpha_4"]: e for e in withdrawn}
    active = {e["alpha_2"]: e for e in reg["countries"]["active"]}
    # A withdrawn successor (CS for YU) is dated by its own `introduced`.
    for e in withdrawn:
        active.setdefault(e["alpha_2"], e)
    rows = ledger.get("rows") if isinstance(ledger, dict) else None
    if not isinstance(rows, list):
        return [f"{LEDGER}: no 'rows' list"]
    problems: list[str] = []
    keys = [r.get("alpha_4") for r in rows if isinstance(r, dict)]
    if keys != sorted(keys):
        problems.append(f"{LEDGER}: rows are not sorted by alpha_4")
    if len(keys) != len(set(keys)):
        problems.append(f"{LEDGER}: an alpha_4 has more than one row")
    missing = sorted(set(entries) - set(keys))
    if missing:
        problems.append(f"{LEDGER}: no row for {missing}")
    for row in rows:
        problems += row_problems(row, entries.get(row.get("alpha_4")) if isinstance(row, dict) else None)
    if not problems:
        irows = {r["code"]: r for r in introduced.get("rows", [])}
        problems += succession_problems(rows, entries, irows, active)
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check tools/withdrawal_evidence.json.")
    ap.add_argument("--root", type=Path, default=PROJECT_ROOT)
    args = ap.parse_args(argv)
    try:
        problems = check(args.root.resolve())
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except (KeyError, TypeError, AttributeError) as exc:
        print(f"error: iso3166.json or a ledger has an unexpected shape: {exc!r}", file=sys.stderr)
        return 2
    if problems:
        for p in problems:
            print(f"  {p}", file=sys.stderr)
        print(f"FAIL: {len(problems)} problem(s) in {LEDGER}", file=sys.stderr)
        return 1
    rows = json.loads((args.root / LEDGER).read_text(encoding="utf-8"))["rows"]
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    shown = ", ".join(f"{v} {counts.get(v, 0)}" for v in VERDICTS)
    print(f"OK: {LEDGER}: {len(rows)} rows ({shown}); succession invariant holds")
    return 0


if __name__ == "__main__":
    sys.exit(main())
