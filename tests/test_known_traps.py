"""README "Known traps" is checked against the tree (v1.15.11).

Check (s) of tools/check_docs_match_tree.py verifies each row of the table:
the currency_at example, the CS entry, the dual-status codes, the
null-region codes and the ledger verdict columns, and that the section holds
no number those checks do not verify. This file asserts that

  1. the checks pass on the current tree;
  2. each fails when its row states something the tree contradicts (on a
     copy), and only that check fails;
  3. the facts come from the data: changing the copy's data makes the
     unchanged README fail;
  4. the currency_at docstring and both CLIs' currency-at help open with
     "Not historical:".
"""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CHECK = ROOT / "tools" / "check_docs_match_tree.py"
NEEDED = ["README.md", "CONTRIBUTING.md", "VERSION", "CHANGELOG.md", "scripts", ".github",
          "tools", "docs", "iso3166.json", "datapackage.json", "wrappers",
          "iso3166.sql", "club_memberships.csv"]

CURRENCY = "README Known traps: the currency_at examples hold"
CS = "README Known traps: the CS row matches the CS entry"
DUAL = "README Known traps: the dual-status codes match iso3166.json"
REGION = "README Known traps: the null-region codes have a null region"
LEDGER = "README Known traps: the ledger row names real columns and verdicts"
NUMBERS = "README Known traps: five rows, no number a check does not verify"
CHECKS = (CURRENCY, CS, DUAL, REGION, LEDGER, NUMBERS)


def run_check(root: Path):
    p = subprocess.run([sys.executable, str(CHECK), "--root", str(root)],
                       capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr).splitlines()


def failing(lines):
    return [ln for ln in lines if ln.startswith("FAIL: ")]


@pytest.fixture()
def tree(tmp_path):
    for rel in NEEDED:
        src, dst = ROOT / rel, tmp_path / rel
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns(
                "node_modules", "target", "__pycache__", "*.egg-info"))
        else:
            shutil.copy2(src, dst)
    for p in ROOT.glob("*.parquet"):
        shutil.copy2(p, tmp_path / p.name)
    return tmp_path


def edit(root: Path, rel: str, pattern: str, repl: str):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    new, n = re.subn(pattern, repl, s, count=1, flags=re.M)
    assert n == 1, f"{rel}: no site for {pattern!r}"
    p.write_text(new, encoding="utf-8")


def edit_data(root: Path, fn):
    p = root / "iso3166.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    fn(data["countries"])
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def entry(countries, section, code):
    return next(e for e in countries[section] if e["alpha_2"] == code)


def test_the_checks_exist_and_pass_on_this_tree():
    code, lines = run_check(ROOT)
    for name in CHECKS:
        assert f"OK: {name}" in lines, name
    assert code == 0, "\n".join(failing(lines))


@pytest.mark.parametrize("name,pattern,repl", [
    # v1.15.12: the pre-1.15.12 answer for a euro-area member is now wrong
    (CURRENCY, r'(`currency_at\("DE", "1990-01-01"\)` returns )`None`', r'\1`["EUR"]`'),
    (CURRENCY, r'(`currency_at\("DE", ")1990-01-01(".{0,3}` returns `None`)', r"\g<1>1999-01-01\2"),
    (CURRENCY, r'(`currency_at\("VE", "2000-01-01"\)` returns `\[)"VES"', r'\1"VEB"'),
    (CURRENCY, r'(`currency_at\("AD", "1990-01-01"\)` returns )`\["EUR"\]`', r"\1`None`"),
    (CS, r"(Serbia and Montenegro \(`)CSXX(`\))", r"\1CSHH\2"),
    (CS, r"(resolve it to )`CZ` and `SK`", r"\1`CZ`"),
    (DUAL, r"`AI`, `BQ`, `BY`, `GE` and `SK` are both", "`AI`, `BQ`, `BY` and `GE` are both"),
    (DUAL, r"(Key on )`\(alpha_2, status\)`", r"\1`alpha_2`"),
    (REGION, r"(among them `XK` and )`TW`", r"\1`FR`"),
    (REGION, r"with `IS NOT DISTINCT FROM`", "with `=`"),
    (LEDGER, r"`from_verdict` and `to_verdict`", "`from_status` and `to_verdict`"),
    (LEDGER, r"(Treat anything not )`adopted`", r"\1`confirmed`"),
    (NUMBERS, r"(Use it to bound a date to an entry's lifetime\.)", r"\1 It changed in v1.11.1."),
    (NUMBERS, r"Some entries,", "Some 5 entries,"),
])
def test_each_row_fails_when_it_contradicts_the_tree(tree, name, pattern, repl):
    assert run_check(tree)[0] == 0
    edit(tree, "README.md", pattern, repl)
    code, lines = run_check(tree)
    assert code == 1
    assert [ln for ln in failing(lines) if name in ln], "\n".join(lines)
    assert len(failing(lines)) == 1, "only the broken row may fail:\n" + "\n".join(failing(lines))


def test_a_dropped_row_fails(tree):
    edit(tree, "README.md", r"^\| \*\*Null `region`\.\*\*.*\n", "")
    failed = "\n".join(failing(run_check(tree)[1]))
    assert REGION in failed and NUMBERS in failed


@pytest.mark.parametrize("name,mutate", [
    (CURRENCY, lambda c: entry(c, "active", "DE").update(currency_codes=["DEM"])),
    # DE without its euro-area range: the README's None for 1990 is now wrong
    (CURRENCY, lambda c: entry(c, "active", "DE").update(eurozone_membership=[])),
    # AD given one: the README's ["EUR"] for 1990 is now wrong
    (CURRENCY, lambda c: entry(c, "active", "AD").update(
        eurozone_membership=[{"from": "2002-01-01", "to": None}])),
    (CS, lambda c: entry(c, "withdrawn", "CS").update(note="Serbia and Montenegro.")),
    (DUAL, lambda c: c["withdrawn"].remove(entry(c, "withdrawn", "AI"))),
    (REGION, lambda c: entry(c, "active", "XK").update(region="Europe")),
])
def test_the_facts_come_from_the_data(tree, name, mutate):
    edit_data(tree, mutate)
    failed = "\n".join(failing(run_check(tree)[1]))
    assert name in failed, failed


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_currency_at_docstring_opens_with_not_historical():
    sys.path.insert(0, str(ROOT / "wrappers" / "python"))
    from iso3166.derived import DerivedQueries
    assert DerivedQueries.currency_at.__doc__.lstrip().startswith("Not historical:")


@pytest.mark.parametrize("path", [ROOT / "tools" / "iso3166_cli.py",
                                  ROOT / "wrappers" / "python" / "iso3166" / "cli.py"])
def test_the_cli_currency_at_help_opens_with_not_historical(path):
    text = path.read_text(encoding="utf-8")
    m = re.search(r'add_parser\("currency-at",[^)]*?help="([^"]*)"', text, re.S)
    assert m, "no currency-at help"
    assert m.group(1).startswith("Not historical:")


def test_the_checker_evaluates_currency_at_as_the_wrapper_does():
    """check (s) reimplements currency_at for active entries; it must
    agree with wrappers/python on every active entry and a spread of dates
    around each euro-area start."""
    sys.path.insert(0, str(ROOT / "tools"))
    sys.path.insert(0, str(ROOT / "wrappers" / "python"))
    import check_docs_match_tree as chk
    from iso3166 import CountryRegistry
    reg = CountryRegistry()
    data = json.loads((ROOT / "iso3166.json").read_text(encoding="utf-8"))
    dates = {"1970-01-01", "1990-01-01", "2000-01-01", "2026-01-01"}
    for e in data["countries"]["active"]:
        for r in e.get("eurozone_membership") or []:
            y = int(r["from"][:4])
            dates |= {r["from"], f"{y - 1}-12-31"}
    for e in data["countries"]["active"]:
        for d in sorted(dates):
            assert chk.active_currency_at(e, d) == reg.currency_at(e["alpha_2"], d), \
                (e["alpha_2"], d)
