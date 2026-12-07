#!/usr/bin/env python3
"""Compare SIX's current ISO 4217 List One with the committed fixture.

tests/iso4217_list_one.json holds two facts of one List One publication:
its date (Pblshd) and its alpha codes. This tool downloads the current List
One XML from SIX (one request), reads the same two facts with
tools/gen_iso4217_list_one.py's facts_from_xml, and compares them with the
fixture. It reports drift and writes nothing: the XML lives in a temporary
directory removed on exit. To refresh the fixture, follow the procedure in
tools/gen_iso4217_list_one.py.

Advisory: it needs the network and is not part of the release gate. It runs
in .github/workflows/scheduled-checks.yml (Rule 35); the fixture's review_by
date (tools/check_snapshot_freshness.py) is what the gate enforces.

The environment variable LIST_ONE_URL replaces the SIX URL (the tests point
it at a file:// URL).

Usage:
    python3 tools/check_list_one_upstream.py

Exit codes:
    0  the publication date and the codes equal the fixture
    1  they differ: the new date and the codes added and removed are printed
    2  SIX could not be reached, the file is not List One or does not parse,
       or the fixture cannot be read (a comparison that could not run is
       not a pass)
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "tools"))

from gen_iso4217_list_one import UsageError, facts_from_xml  # noqa: E402

LIST_ONE_URL = ("https://www.six-group.com/dam/download/financial-information/"
                "data-center/iso-currrency/lists/list-one.xml")
URL_ENV = "LIST_ONE_URL"
FIXTURE = PROJECT_ROOT / "tests" / "iso4217_list_one.json"
USER_AGENT = "slimissa/iso3166 (tools/check_list_one_upstream.py)"
TIMEOUT = 60
MAX_BYTES = 10 * 1024 * 1024


def fetch(url: str) -> bytes:
    """One GET of URL. Raises OSError on any failure."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = resp.read(MAX_BYTES + 1)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise OSError(str(getattr(exc, "reason", exc))) from exc
    if len(data) > MAX_BYTES:
        raise OSError(f"more than {MAX_BYTES} bytes")
    return data


def upstream_facts(url: str) -> dict:
    data = fetch(url)
    with tempfile.TemporaryDirectory(prefix="list-one.") as tmp:
        path = Path(tmp) / "list-one.xml"
        path.write_bytes(data)
        return facts_from_xml(path)


def main() -> int:
    url = os.environ.get(URL_ENV) or LIST_ONE_URL
    try:
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        old_date, old_codes = fixture["published"], set(fixture["codes"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"error: {FIXTURE}: cannot read: {exc}", file=sys.stderr)
        return 2
    try:
        facts = upstream_facts(url)
    except OSError as exc:
        print(f"error: cannot fetch {url}: {exc}", file=sys.stderr)
        return 2
    except UsageError as exc:
        print(f"error: {url}: {exc}", file=sys.stderr)
        return 2
    new_date, new_codes = facts["published"], set(facts["codes"])
    if new_date == old_date and new_codes == old_codes:
        print(f"List One published {new_date}, {len(new_codes)} codes: "
              f"equals {FIXTURE.relative_to(PROJECT_ROOT)}")
        return 0
    print(f"List One published {new_date} (fixture {old_date}): differs from "
          f"{FIXTURE.relative_to(PROJECT_ROOT)}")
    added, removed = sorted(new_codes - old_codes), sorted(old_codes - new_codes)
    print(f"  codes added: {' '.join(added) or 'none'}")
    print(f"  codes removed: {' '.join(removed) or 'none'}")
    print(f"  count {len(old_codes)} -> {len(new_codes)}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
