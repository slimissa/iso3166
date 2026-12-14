"""README and PROVENANCE sentences about `withdrawal_date` carry the tree's numbers.

The counts come from tools/withdrawal_evidence.json and iso3166.json: how
many withdrawn entries are dated by the deleting ISO document, how many keep
a second-hand date, and which are null. The DD sample and the is_active_on
example in README are the registry's own DD entry.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
PROVENANCE = (ROOT / "docs" / "PROVENANCE.md").read_text(encoding="utf-8")
REG = json.loads((ROOT / "iso3166.json").read_text(encoding="utf-8"))
ROWS = json.loads((ROOT / "tools" / "withdrawal_evidence.json").read_text(encoding="utf-8"))["rows"]
WITHDRAWN = {e["alpha_2"]: e for e in REG["countries"]["withdrawn"]}


def counts():
    adopted = sum(r["verdict"] == "adopted" for r in ROWS)
    kept = sum(r["class"] == "inference" for r in ROWS)
    nulls = sorted(r["alpha_2"] for r in ROWS if r["current"] is None)
    assert adopted + kept + len(nulls) == len(ROWS) == len(WITHDRAWN)
    return adopted, kept, nulls


def line(anchor: str) -> str:
    found = [l for l in README.splitlines() if anchor in l]
    assert len(found) == 1, (anchor, len(found))
    return found[0]


def test_the_coverage_row():
    adopted, _, nulls = counts()
    row = line("| Withdrawn | 30 |")
    assert (f"{30 - len(nulls)} carry `withdrawal_date`, {adopted} of them dated by the ISO "
            f"document that deletes the code; {len(nulls)} are null ("
            + ", ".join(f"`{c}`" for c in nulls) + ")") in row


def test_the_section_7_paragraph():
    adopted, kept, nulls = counts()
    para = line("Since v1.15.0 `withdrawal_date` is the printed issue date")
    assert f"Each of the {len(ROWS)} withdrawn entries has a row" in para
    assert f"{adopted} are dated by the deleting document" in para
    assert f"{kept} keep a second-hand date, labelled `inference`" in para
    assert f"{len(nulls)} are null" in para


def test_provenance():
    adopted, kept, nulls = counts()
    row = next(l for l in PROVENANCE.splitlines() if l.startswith("| `withdrawal_date` |"))
    assert f"{adopted} from the printed date of the ISO document that deletes the code" in row
    assert f"{kept} kept from UN M49" in row and f"{len(nulls)} null" in row


def test_the_dd_sample_and_examples_are_the_registry():
    dd = WITHDRAWN["DD"]
    assert f'  "withdrawal_date": "{dd["withdrawal_date"]}",' in README
    assert json.dumps(dd["note"]) in README
    nxt = (date.fromisoformat(dd["withdrawal_date"]) + timedelta(days=1)).isoformat()
    assert f'is_active_on("DD", "{dd["withdrawal_date"]}")  -> true' in README
    assert f'is_active_on("DD", "{nxt}")  -> false' in README
    assert f"`DD`, the German Democratic Republic, withdrawn {dd['withdrawal_date']}" in README


def test_the_null_count_in_known_gaps():
    _, _, nulls = counts()
    words = {4: "four", 5: "five", 3: "three"}
    assert f"for the {words[len(nulls)]} withdrawn entries without a `withdrawal_date`" in README
