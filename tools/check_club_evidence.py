#!/usr/bin/env python3
"""
check_club_evidence.py: the club-membership evidence ledger is well formed

tools/club_evidence.json holds one record per range boundary of the four club
snapshots (tools/{eu_membership,eea_membership,eurozone_membership,
customs_union}_snapshot.json): every `from`, and every non-null `to`. The
snapshots were transcribed from Wikipedia (docs/decisions/club-memberships.md);
the ledger records, boundary by boundary, the first-party document that
states the date, when one has been read.

Record keys: club, alpha_2, boundary, value, event, class, verdict, documents,
note. Document keys: title, issuing_body, identifier, url, passage,
date_stated, read_date.

Rules:
 1. Every record has exactly the record keys; club, boundary, class and
    verdict come from closed vocabularies; dates are YYYY-MM-DD.
 2. Exactly one record per snapshot boundary and none other, sorted by club
    (eu, eea, eurozone, customs_union), alpha_2 and boundary (from, to).
 3. `value` equals the snapshot's date for that boundary.
 4. `adopted` and `conflict` records are class `first_party`, with at least
    one document that has a title, an issuing body, an identifier, a URL, a
    passage, a date_stated and a read_date. For `adopted`, a document's
    date_stated equals `value`; for `conflict`, every document's date_stated
    differs from `value` (both dates are kept; nothing is changed).
 5. Class `lead` is only `unconfirmed`.
 6. A `first_party` record cites no Wikipedia URL.

Usage:
    python3 tools/check_club_evidence.py
    python3 tools/check_club_evidence.py --root path/to/repo

Exit codes (D6):
    0  the ledger is well formed and agrees with the snapshots
    1  a rule failed (each problem is printed)
    2  a file is missing or not valid JSON, or has an unexpected shape
       (nothing was checked)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LEDGER = "tools/club_evidence.json"
CLUBS = {
    "eu": "tools/eu_membership_snapshot.json",
    "eea": "tools/eea_membership_snapshot.json",
    "eurozone": "tools/eurozone_membership_snapshot.json",
    "customs_union": "tools/customs_union_snapshot.json",
}
BOUNDARIES = ("from", "to")
KEYS = ("club", "alpha_2", "boundary", "value", "event", "class", "verdict",
        "documents", "note")
DOC_KEYS = ("title", "issuing_body", "identifier", "url", "passage", "date_stated",
            "read_date")
CLASSES = ("first_party", "lead")
VERDICTS = ("adopted", "conflict", "unconfirmed")
WIKIPEDIA = re.compile(r"(^|//|\.)wikipedia\.org(/|$)", re.I)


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
    try:
        return json.loads((root / rel).read_text(encoding="utf-8"))
    except OSError as exc:
        raise InputError(f"{rel}: {exc.strerror or exc}") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"{rel}: not valid JSON ({exc})") from exc


def boundaries(root: Path) -> dict[tuple[str, str, str], str]:
    """(club, alpha_2, boundary) -> date, from the four snapshots."""
    out: dict[tuple[str, str, str], str] = {}
    for club, rel in CLUBS.items():
        snap = load(root, rel)
        if not isinstance(snap, dict) or not isinstance(snap.get("data"), dict):
            raise InputError(f"{rel}: no data object")
        for alpha_2, ranges in snap["data"].items():
            if not isinstance(ranges, list):
                raise InputError(f"{rel}: data.{alpha_2} is not a list")
            for rng in ranges:
                for b in BOUNDARIES:
                    if rng.get(b) is not None:
                        key = (club, alpha_2, b)
                        if key in out:
                            raise InputError(f"{rel}: {alpha_2} has two ranges with a "
                                             f"`{b}`; the ledger keys one boundary per side")
                        out[key] = rng[b]
    return out


def sort_key(rec: dict[str, Any]) -> tuple[int, str, int]:
    return (list(CLUBS).index(rec["club"]), rec["alpha_2"], BOUNDARIES.index(rec["boundary"]))


def document_problems(tag: str, doc: Any) -> list[str]:
    if not isinstance(doc, dict) or tuple(doc) != DOC_KEYS:
        return [f"{tag}: a document must have exactly the keys {list(DOC_KEYS)}"]
    out = []
    for k in ("title", "issuing_body", "identifier", "url", "passage"):
        if not isinstance(doc[k], str) or not doc[k].strip():
            out.append(f"{tag}: document has no {k}")
    for k in ("date_stated", "read_date"):
        if not is_date(doc[k]):
            out.append(f"{tag}: document {k} {doc[k]!r} is not YYYY-MM-DD")
    return out


def record_problems(rec: Any, snapshot: dict[tuple[str, str, str], str]) -> list[str]:
    if not isinstance(rec, dict) or tuple(rec) != KEYS:
        return [f"record {rec!r:.60}: must have exactly the keys {list(KEYS)}"]
    tag = f"{rec['club']}/{rec['alpha_2']}/{rec['boundary']}"
    out = []
    if rec["club"] not in CLUBS:
        out.append(f"{tag}: club not one of {list(CLUBS)}")
    if rec["boundary"] not in BOUNDARIES:
        out.append(f"{tag}: boundary not one of {list(BOUNDARIES)}")
    if rec["class"] not in CLASSES:
        out.append(f"{tag}: class not one of {list(CLASSES)}")
    if rec["verdict"] not in VERDICTS:
        out.append(f"{tag}: verdict not one of {list(VERDICTS)}")
    if not is_date(rec["value"]):
        out.append(f"{tag}: value {rec['value']!r} is not YYYY-MM-DD")
    if not isinstance(rec["event"], str) or not rec["event"].strip():
        out.append(f"{tag}: event is empty")
    if not isinstance(rec["note"], str):
        out.append(f"{tag}: note is not a string")
    want = snapshot.get((rec["club"], rec["alpha_2"], rec["boundary"]))
    if want is not None and rec["value"] != want:
        out.append(f"{tag}: value {rec['value']} but the snapshot says {want}")
    docs = rec["documents"]
    if not isinstance(docs, list):
        return out + [f"{tag}: documents is not a list"]
    for i, doc in enumerate(docs):
        out += document_problems(f"{tag} document {i}", doc)
    if rec["verdict"] in ("adopted", "conflict"):
        if rec["class"] != "first_party":
            out.append(f"{tag}: {rec['verdict']} needs class first_party")
        if not docs:
            out.append(f"{tag}: {rec['verdict']} without a document")
        stated = [d.get("date_stated") for d in docs if isinstance(d, dict)]
        if rec["verdict"] == "adopted" and rec["value"] not in stated:
            out.append(f"{tag}: adopted, but no document states {rec['value']}")
        if rec["verdict"] == "conflict" and rec["value"] in stated:
            out.append(f"{tag}: conflict, but a document states the snapshot's {rec['value']}")
    if rec["class"] == "lead" and rec["verdict"] != "unconfirmed":
        out.append(f"{tag}: class lead is only unconfirmed")
    if rec["class"] == "first_party":
        for doc in docs:
            if isinstance(doc, dict) and isinstance(doc.get("url"), str) and WIKIPEDIA.search(doc["url"]):
                out.append(f"{tag}: a first_party record cites Wikipedia ({doc['url']})")
    return out


def check(root: Path) -> tuple[list[str], list[dict[str, Any]]]:
    snapshot = boundaries(root)
    ledger = load(root, LEDGER)
    if not isinstance(ledger, dict) or not isinstance(ledger.get("records"), list):
        raise InputError(f"{LEDGER}: no records list")
    records = ledger["records"]
    problems: list[str] = []
    for rec in records:
        problems += record_problems(rec, snapshot)
    if problems:
        return problems, records
    keys = Counter((r["club"], r["alpha_2"], r["boundary"]) for r in records)
    for key, n in sorted(keys.items()):
        if n > 1:
            problems.append(f"{'/'.join(key)}: {n} records; exactly one per boundary")
    for key in sorted(set(snapshot) - set(keys)):
        problems.append(f"{'/'.join(key)}: snapshot boundary {snapshot[key]} has no record")
    for key in sorted(set(keys) - set(snapshot)):
        problems.append(f"{'/'.join(key)}: record for a boundary no snapshot has")
    if not problems and records != sorted(records, key=sort_key):
        problems.append(f"{LEDGER}: records are not sorted by club, alpha_2, boundary")
    return problems, records


def summary(records: list[dict[str, Any]]) -> list[str]:
    lines = []
    for club in CLUBS:
        c = Counter(r["verdict"] for r in records if r["club"] == club)
        n = sum(c.values())
        lines.append(f"  {club:14} {n:3} boundaries: " +
                     ", ".join(f"{c.get(v, 0)} {v}" for v in VERDICTS))
    c = Counter(r["verdict"] for r in records)
    lines.append(f"  {'total':14} {len(records):3} boundaries: " +
                 ", ".join(f"{c.get(v, 0)} {v}" for v in VERDICTS))
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check tools/club_evidence.json.")
    ap.add_argument("--root", type=Path, default=PROJECT_ROOT)
    args = ap.parse_args(argv)
    try:
        problems, records = check(args.root.resolve())
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except (KeyError, TypeError, AttributeError) as exc:
        print(f"error: a snapshot or the ledger has an unexpected shape: {exc!r}", file=sys.stderr)
        return 2
    if problems:
        for p in problems:
            print(f"  {p}", file=sys.stderr)
        print(f"FAIL: {len(problems)} problem(s) in {LEDGER}", file=sys.stderr)
        return 1
    print(f"OK: {LEDGER}: one record per club boundary")
    print("\n".join(summary(records)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
