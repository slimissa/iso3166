"""currency_at does not answer EUR before a euro-area member joined (v1.15.12).

Before v1.15.12, currency_at("DE", "1990-01-01") returned ["EUR"]: the
current currency, inside DE's lifetime, nine years before the euro existed.
Now an active entry whose currency_codes contain EUR and that has a
eurozone_membership range answers None ("cannot answer") before the first
range's `from`. Everything else is unchanged: other currencies, entries that
use EUR without being members, and the withdrawn path.

This file asserts the case table on the Python wrapper and on the
repository CLI (tools/iso3166_cli.py, which mirrors the rule), that every
`from` the rule reads is backed by an adopted record in
tools/club_evidence.json, and that the docs say what the code does. The Go,
Rust and JavaScript suites assert the same cases, and all four run the
shared tests/cross_language_consistency.json.
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "wrappers" / "python"))

from iso3166 import CountryRegistry  # noqa: E402

REG = CountryRegistry()
DATA = json.loads((ROOT / "iso3166.json").read_text(encoding="utf-8"))
ACTIVE = {e["alpha_2"]: e for e in DATA["countries"]["active"]}

# (code, date, before v1.15.12, after)
CASES = [
    ("DE", "1990-01-01", ["EUR"], None),
    ("DE", "1998-12-31", ["EUR"], None),
    ("DE", "1999-01-01", ["EUR"], ["EUR"]),
    # A1: euro adoption as currency (currency of account) on 1999-01-01;
    # euro cash (notes and coins) came only on 2002-01-01.
    ("DE", "2000-06-01", ["EUR"], ["EUR"]),
    ("HR", "2022-12-31", ["EUR"], None),
    ("HR", "2023-01-01", ["EUR"], ["EUR"]),
    ("BG", "2025-12-31", ["EUR"], None),
    ("BG", "2026-01-01", ["EUR"], ["EUR"]),
    ("ME", "2007-01-01", ["EUR"], ["EUR"]),  # uses EUR, not a member
    ("AD", "1990-01-01", ["EUR"], ["EUR"]),  # uses EUR, not a member
    ("DD", "1990-01-01", ["EUR"], ["EUR"]),  # withdrawn path unchanged
    ("VE", "2000-01-01", ["VES"], ["VES"]),  # other currencies unchanged
    ("DE", "1970-01-01", None, None),        # before introduced, as before
]


@pytest.mark.parametrize("code,date,before,after", CASES)
def test_the_case_table(code, date, before, after):
    assert REG.currency_at(code, date) == after


def _members():
    return {c: e for c, e in ACTIVE.items()
            if "EUR" in (e.get("currency_codes") or []) and e.get("eurozone_membership")}


def test_every_member_is_none_the_day_before_and_eur_on_the_day():
    members = _members()
    assert members, "no euro-area member with EUR"
    for code, e in members.items():
        first = min(r["from"] for r in e["eurozone_membership"])
        y, m, d = (int(x) for x in first.split("-"))
        assert (m, d) == (1, 1), f"{code}: from {first} is not 1 January; adjust the day before"
        assert REG.currency_at(code, f"{y - 1}-12-31") is None, code
        assert REG.currency_at(code, first) == list(e["currency_codes"]), code


def test_non_members_using_eur_are_unchanged():
    users = {c: e for c, e in ACTIVE.items()
             if "EUR" in (e.get("currency_codes") or []) and not e.get("eurozone_membership")}
    assert {"ME", "AD", "MC", "SM", "VA"} <= set(users)
    for code, e in users.items():
        if e.get("introduced"):
            assert REG.currency_at(code, e["introduced"]) == list(e["currency_codes"]), code


def test_every_from_the_rule_reads_is_an_adopted_ledger_record():
    ledger = json.loads((ROOT / "tools" / "club_evidence.json").read_text(encoding="utf-8"))
    adopted = {(r["alpha_2"], r["value"]) for r in ledger["records"]
               if r.get("club") == "eurozone" and r.get("boundary") == "from"
               and r.get("verdict") == "adopted"}
    for code, e in _members().items():
        first = min(r["from"] for r in e["eurozone_membership"])
        assert (code, first) in adopted, f"{code} {first}: no adopted eurozone 'from' record"


@pytest.mark.parametrize("code,date,before,after", CASES)
def test_the_repository_cli_agrees(code, date, before, after):
    p = subprocess.run([sys.executable, str(ROOT / "tools" / "iso3166_cli.py"),
                        "currency-at", code, date, "--json"],
                       capture_output=True, text=True)
    assert json.loads(p.stdout) == after, p.stderr
    assert p.returncode == (0 if after is not None else 4)


def test_the_docs_say_eur_only():
    doc = CountryRegistry.currency_at.__doc__
    assert doc.lstrip().startswith("Not historical:")
    assert "tools/club_evidence.json" in doc and "eurozone_membership" in doc
    assert "Every other currency is still not historical" in doc
    queries = (ROOT / "docs" / "QUERIES.md").read_text(encoding="utf-8")
    q7 = queries.split("## Query 7", 1)[1].split("\n## ", 1)[0]
    assert "for EUR only" in q7 and "Every\nother currency is still not historical" in q7
    for cli in (ROOT / "tools" / "iso3166_cli.py", ROOT / "wrappers" / "python" / "iso3166" / "cli.py"):
        text = cli.read_text(encoding="utf-8")
        assert '"(v1.15.12): a euro-area member is unknown (exit 4) "' in text, cli


PHRASE = "from euro adoption as currency (currency of account), not from euro cash"


def test_currency_of_account_not_cash():
    """Amendment A1: the `from` is euro adoption as currency (Council
    decision; 1999-01-01 for the founding eleven), not euro cash as legal
    tender (2002-01-01 for the first twelve). Between the two, a member
    answers ['EUR']."""
    assert REG.currency_at("DE", "2000-06-01") == ["EUR"]  # euro cash came 2002-01-01
    assert REG.currency_at("DE", "2001-12-31") == ["EUR"]
    assert REG.currency_at("DE", "1998-12-31") is None


def _help(path: Path) -> str:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_parser"
                and node.args and getattr(node.args[0], "value", None) == "currency-at"):
            return next(k.value.value for k in node.keywords if k.arg == "help")
    raise AssertionError(f"{path}: no currency-at help")


def test_the_docs_say_currency_of_account_not_cash():
    flat = lambda t: " ".join(t.split())  # noqa: E731
    assert PHRASE in flat(CountryRegistry.currency_at.__doc__)
    for cli in (ROOT / "tools" / "iso3166_cli.py", ROOT / "wrappers" / "python" / "iso3166" / "cli.py"):
        assert PHRASE in _help(cli), cli
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    traps = readme.split("\n### Known traps\n", 1)[1].split("\n---", 1)[0]
    row = next(ln for ln in traps.splitlines() if "`currency_at` is not historical" in ln)
    assert PHRASE in row
    queries = (ROOT / "docs" / "QUERIES.md").read_text(encoding="utf-8")
    q7 = queries.split("## Query 7", 1)[1].split("\n## ", 1)[0]
    assert PHRASE in flat(q7)
    for path in ("wrappers/go/registry.go", "wrappers/rust/src/lib.rs", "wrappers/javascript/derived.js"):
        text = flat(re.sub(r"^\s*(?:///|//|\*)", "", (ROOT / path).read_text(encoding="utf-8"), flags=re.M))
        assert "euro adoption as currency (currency of account), not from euro cash" in text, path
