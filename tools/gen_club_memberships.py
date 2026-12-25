#!/usr/bin/env python3
"""
tools/gen_club_memberships.py

Writes club_memberships.csv: the four club snapshots in long format, one row
per membership range, with the evidence ledger's verdict on each boundary.

    alpha_2, club, from, to, from_verdict, to_verdict

- club is eu, eea, eurozone or customs_union; the ranges are the `data`
  ranges of tools/{eu_membership,eea_membership,eurozone_membership,
  customs_union}_snapshot.json (the EEA snapshot's provisional-application
  dates, kept in its meta, are not rows).
- from and to are the snapshot's dates (inclusive); to is empty while the
  membership is open.
- from_verdict and to_verdict are the verdicts of the matching records in
  tools/club_evidence.json (adopted, conflict or unconfirmed); to_verdict is
  empty when to is.
- Rows are sorted by club in that order (the ledger's), then alpha_2, then
  from. UTF-8, comma-separated, "\\n" line ends, a header row; no value needs
  quoting.

release.sh step 2 runs it after gen_state_doc.py and before
gen_datapackage.py, which describes the file (resource club-memberships-csv);
its --check is one of the artifact freshness checks. It is a release file,
attested (release_paths.py ATTESTED_PRODUCERS).

Usage:
    python3 tools/gen_club_memberships.py            # write the file
    python3 tools/gen_club_memberships.py --check    # compare with the committed file

Exit codes (D6):
    0  written / the committed file matches
    1  the committed file is stale or missing (--check)
    2  cannot run: a snapshot or the ledger is missing or unreadable, or a
       boundary has no ledger record; nothing was compared
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT = "club_memberships.csv"
LEDGER = "tools/club_evidence.json"
CLUBS = {
    "eu": "tools/eu_membership_snapshot.json",
    "eea": "tools/eea_membership_snapshot.json",
    "eurozone": "tools/eurozone_membership_snapshot.json",
    "customs_union": "tools/customs_union_snapshot.json",
}
HEADER = ("alpha_2", "club", "from", "to", "from_verdict", "to_verdict")
VERDICTS = ("adopted", "conflict", "unconfirmed")


class InputError(Exception):
    """An input is missing, unreadable or inconsistent: exit 2."""


def _load(root: Path, rel: str) -> Any:
    try:
        return json.loads((root / rel).read_text(encoding="utf-8"))
    except OSError as exc:
        raise InputError(f"{rel}: {exc.strerror or exc}") from exc
    except ValueError as exc:
        raise InputError(f"{rel}: not JSON ({exc})") from exc


def rows(root: Path) -> list[tuple[str, str, str, str, str, str]]:
    ledger = _load(root, LEDGER)
    try:
        verdict = {(r["club"], r["alpha_2"], r["boundary"], r["value"]): r["verdict"]
                   for r in ledger["records"]}
    except (KeyError, TypeError) as exc:
        raise InputError(f"{LEDGER}: unexpected shape ({exc})") from exc
    out = []
    for club, rel in CLUBS.items():
        data = _load(root, rel)
        if not isinstance(data, dict) or not isinstance(data.get("data"), dict):
            raise InputError(f"{rel}: no data object")
        for alpha_2 in sorted(data["data"]):
            for rng in sorted(data["data"][alpha_2], key=lambda r: r["from"]):
                frm, to = rng["from"], rng.get("to")
                fv = verdict.get((club, alpha_2, "from", frm))
                tv = "" if to is None else verdict.get((club, alpha_2, "to", to))
                for boundary, value, v in (("from", frm, fv), ("to", to, tv)):
                    if v is None:
                        raise InputError(f"{LEDGER}: no record for {club} {alpha_2} "
                                         f"{boundary} {value}")
                    if v and v not in VERDICTS:
                        raise InputError(f"{LEDGER}: {club} {alpha_2} {boundary} {value}: "
                                         f"unknown verdict {v!r}")
                out.append((alpha_2, club, frm, to or "", fv, tv))
    return out


def render(root: Path) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(HEADER)
    w.writerows(rows(root))
    return buf.getvalue()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Write or check club_memberships.csv.")
    ap.add_argument("--check", action="store_true", help="Compare with the committed file.")
    ap.add_argument("--root", type=Path, default=PROJECT_ROOT, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    root = args.root.resolve()
    try:
        text = render(root)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    path = root / OUTPUT
    if args.check:
        if not path.is_file() or path.read_bytes() != text.encode("utf-8"):
            print(f"STALE: {OUTPUT}; run python3 tools/gen_club_memberships.py", file=sys.stderr)
            return 1
        print(f"OK: {OUTPUT} matches the snapshots and the ledger ({text.count(chr(10)) - 1} rows)")
        return 0
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUTPUT} ({text.count(chr(10)) - 1} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
