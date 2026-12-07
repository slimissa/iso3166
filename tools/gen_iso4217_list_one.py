#!/usr/bin/env python3
"""
tools/gen_iso4217_list_one.py

Generate tests/iso4217_list_one.json from SIX's ISO 4217 List One (the
"current currency & funds" XML published by the ISO 4217 Maintenance
Agency). The fixture holds two facts only: the list's publication date
(the root element's Pblshd attribute) and the sorted set of alpha codes
(<Ccy>) it contains. tests/test_currency_codes_in_list_one.py checks every
currency_codes entry of iso3166.json against it.

The XML itself is not committed. Refresh procedure, on every List One
publication:

    python3 tools/gen_iso4217_list_one.py --source path/to/list-one.xml
    # review the diff, then update tests/iso4217_list_one.meta.json:
    #   source_published = the fixture's new "published"
    #   vendored_at      = the date of the commit (YYYY-MM-DD)
    #   meta.review_by   = vendored_at + 1 refresh_cadence period
    #                      (python3 -c 'import sys; sys.path.insert(0, "tools");
    #                       from cadence import review_by;
    #                       print(review_by("YYYY-MM-DD", "quarterly"))')
    git add tests/iso4217_list_one.json tests/iso4217_list_one.meta.json

tools/check_list_one_upstream.py (advisory, network) downloads the current
List One and reports when its date or codes differ from the fixture.

tests/test_list_one_meta.py checks that the meta file agrees with the
fixture and that review_by follows the cadence rule;
tools/check_snapshot_freshness.py fails the gate once review_by is past.

Usage:
    python3 tools/gen_iso4217_list_one.py --source PATH
    python3 tools/gen_iso4217_list_one.py --check --source PATH

Exit codes:
    0  Success (wrote, or --check matched)
    1  --check found a stale fixture
    2  Usage error (missing or unreadable source, not a List One file)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT = PROJECT_ROOT / "tests" / "iso4217_list_one.json"
CODE_RE = re.compile(r"^[A-Z]{3}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class UsageError(Exception):
    pass


def facts_from_xml(path: Path) -> dict:
    """Return {"published": YYYY-MM-DD, "codes": [sorted alpha codes]}.

    Refuses anything that is not List One: List Three (historic
    currencies) has a <HstrcCcyTbl>, not a <CcyTbl>.
    """
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as exc:
        raise UsageError(f"{path}: cannot read XML: {exc}") from exc
    if root.tag != "ISO_4217":
        raise UsageError(f"{path}: root element is {root.tag!r}, not 'ISO_4217'")
    table = root.find("CcyTbl")
    if table is None:
        raise UsageError(f"{path}: no <CcyTbl>; this is not ISO 4217 List One")
    published = root.get("Pblshd") or ""
    if not DATE_RE.match(published):
        raise UsageError(f"{path}: Pblshd {published!r} is not YYYY-MM-DD")
    codes = set()
    for entry in table.iter("CcyNtry"):
        code = (entry.findtext("Ccy") or "").strip()
        if not code:
            continue  # "No universal currency" rows carry no code
        if not CODE_RE.match(code):
            raise UsageError(f"{path}: <Ccy> {code!r} is not three capital letters")
        codes.add(code)
    if not codes:
        raise UsageError(f"{path}: no <Ccy> codes found")
    return {"published": published, "codes": sorted(codes)}


def render(facts: dict) -> str:
    return json.dumps(facts, indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[1],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--source", type=Path, required=True,
                   help="Path to a SIX ISO 4217 List One XML file.")
    p.add_argument("--check", action="store_true",
                   help="Compare the committed fixture with the source; write nothing.")
    p.add_argument("--output", type=Path, default=OUTPUT, help=argparse.SUPPRESS)
    args = p.parse_args(argv)
    try:
        text = render(facts_from_xml(args.source))
    except UsageError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.check:
        current = args.output.read_text(encoding="utf-8") if args.output.is_file() else ""
        if current != text:
            print(f"  {args.output}: STALE (differs from {args.source})")
            return 1
        print(f"  {args.output}: OK")
        return 0
    args.output.write_text(text, encoding="utf-8")
    facts = json.loads(text)
    print(f"  wrote {args.output}: {len(facts['codes'])} codes, published {facts['published']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
