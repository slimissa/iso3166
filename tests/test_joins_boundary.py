"""docs/JOINS.md states the boundary convention and cites its code (v1.15.11).

Every end date here is inclusive (the last day in force): a club range holds
on `to`, a withdrawn entry is in force on its `withdrawal_date`. JOINS.md
cites the lines that implement it. This file asserts that each cited
file:line still holds the comparison it names (so a line-number drift
fails here, not silently), and that the two examples in JOINS.md hold.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
JOINS = (ROOT / "docs" / "JOINS.md").read_text(encoding="utf-8")
SECTION = JOINS.split("### Boundary convention: end dates are inclusive", 1)[-1].split("\n## ", 1)[0]

# what each cited line must contain
EXPECT = {
    "wrappers/python/iso3166/clubs.py": "date <= to",
    "wrappers/javascript/clubs.js": "date <= to",
    "wrappers/python/iso3166/derived.py": "date > wd.withdrawal_date",
    "wrappers/javascript/derived.js": "date > wd.withdrawal_date",
}


def citations():
    return re.findall(r"`(wrappers/[^`:]+):(\d+)`", SECTION)


def test_the_section_exists_and_cites_code():
    assert "### Boundary convention" in JOINS
    assert len(citations()) == 5, citations()
    assert {f for f, _ in citations()} == set(EXPECT)


@pytest.mark.parametrize("path,line", citations())
def test_each_cited_line_holds_the_comparison(path, line):
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    assert int(line) <= len(lines), f"{path} has no line {line}"
    assert EXPECT[path] in lines[int(line) - 1], f"{path}:{line} is now: {lines[int(line) - 1]!r}"


def test_the_examples_hold():
    sys.path.insert(0, str(ROOT / "wrappers" / "python"))
    from iso3166 import CountryRegistry
    reg = CountryRegistry()
    assert "`GB` is an\n  EU member on 2020-01-31 and not on 2020-02-01" in SECTION
    assert reg.is_eu_member_at("GB", "2020-01-31") is True
    assert reg.is_eu_member_at("GB", "2020-02-01") is False
    assert "`DD` is active on 1990-10-30 and not\n  on 1990-10-31" in SECTION
    assert reg.is_active_on("DD", "1990-10-30") is True
    assert reg.is_active_on("DD", "1990-10-31") is False
    assert reg.currency_at("DD", "1990-10-30") is not None
    assert reg.currency_at("DD", "1990-10-31") is None


def test_the_exclusive_end_recipe_converts_the_inclusive_end():
    assert "creation_date <= D <\nexpiration_date" in SECTION
    assert "c.\"to\" + INTERVAL '1 day'" in SECTION
