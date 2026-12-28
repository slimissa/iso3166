"""The README's entry counts are computed from iso3166.json (v1.15.11).

README said 25 withdrawn entries in five places after v1.14.0 made them 30:
it confused withdrawn entries (30) with withdrawn-only codes (25, the
withdrawn codes that are not also active). tools/check_docs_match_tree.py
checks (p) and (q) now compare each site with the data. This file asserts

  1. the new checks pass on the current tree;
  2. each one FAILS when its site carries a wrong number (on a copy in a
     temp dir; the real tree is never touched), and only that check fails;
  3. the numbers come from iso3166.json, not from the checker: removing a
     withdrawn-only entry from the copy's data makes the unchanged README
     fail.
"""
from __future__ import annotations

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

ACTIVE = "README at-a-glance active row matches iso3166.json"
WITHDRAWN = "README at-a-glance withdrawn row matches iso3166.json"
STRUCTURE = "README structure sentence matches iso3166.json"
JSON_EXAMPLE = "README JSON example counts match iso3166.json meta"
ROWS = "README export rows sentence matches iso3166.json"
NULLS = "README null-introduced sentences match iso3166.json"
FIELDS = "README fields-per-entry counts match iso3166.json"
WITHDRAWN_ONLY = "withdrawn-only code counts match iso3166.json"
NEW_CHECKS = (ACTIVE, WITHDRAWN, STRUCTURE, JSON_EXAMPLE, ROWS, NULLS, FIELDS, WITHDRAWN_ONLY)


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


def test_the_new_checks_exist_and_pass_on_this_tree():
    code, lines = run_check(ROOT)
    for name in NEW_CHECKS:
        assert f"OK: {name}" in lines, name
    assert code == 0, "\n".join(failing(lines))


# One wrong number per site. The replacement is always a number the data
# does not give, so each case is a real mutation.
SITES = [
    (ACTIVE, "README.md", r"^(\| \*\*Active entries\*\* \| )252\b", r"\g<1>251"),
    (WITHDRAWN, "README.md", r"^(\| \*\*Withdrawn entries\*\* \| )30\b", r"\g<1>25"),
    (WITHDRAWN, "README.md", r"(`YU` and )24( more)", r"\g<1>19\2"),
    (WITHDRAWN, "README.md", r"(withdrawn-only codes and the )5( dual-status)", r"\g<1>4\2"),
    (STRUCTURE, "README.md", r"(`withdrawn` \()30(\))", r"\g<1>25\2"),
    (STRUCTURE, "README.md", r"(`active` \()252(\) and `withdrawn`)", r"\g<1>250\2"),
    (JSON_EXAMPLE, "README.md", r'("count_withdrawn": )30', r"\g<1>25"),
    (JSON_EXAMPLE, "README.md", r'("count_active": )252', r"\g<1>249"),
    (ROWS, "README.md", r"(together \(252 \+ )30(\))", r"\g<1>25\2"),
    (NULLS, "README.md", r"\b29( of the 30 withdrawn entries are null too)", r"25\1"),
    (NULLS, "README.md", r"(The )47( nulls of `introduced`)", r"\g<1>46\2"),
    (NULLS, "README.md", r"(null for 47 active entries and )29( of the 30 withdrawn ones)",
     r"\g<1>24\2"),
    (NULLS, "README.md", r"(null too \(`)CS(` has one\))", r"\1YU\2"),
    (FIELDS, "README.md", r"(each with 24 fields \()22( on withdrawn entries\))", r"\g<1>21\2"),
    (FIELDS, "README.md", r"^(\| \*\*Fields per active entry\*\* \| 24 \()22", r"\g<1>20"),
    (FIELDS, "README.md", r"(every withdrawn entry carries )22\b", r"\g<1>21"),
    (WITHDRAWN_ONLY, "docs/QUERIES.md", r"(the 252 active entries and the )25( withdrawn codes)",
     r"\g<1>30\2"),
    (WITHDRAWN_ONLY, "docs/PROVENANCE.md", r"(Of the )25( withdrawn-only codes)", r"\g<1>30\2"),
    (WITHDRAWN_ONLY, "wrappers/python/iso3166/derived.py",
     r"\(24( of the 25 withdrawn-only codes)", r"(29\1"),
    # wrapped across a doc-comment line break
    (WITHDRAWN_ONLY, "wrappers/javascript/derived.js",
     r"\(24( of the 25 withdrawn-only)", r"(23\1"),
    (WITHDRAWN_ONLY, "wrappers/go/registry.go", r"(plus the )25( withdrawn codes)", r"\g<1>30\2"),
]


@pytest.mark.parametrize("name,rel,pattern,repl", SITES)
def test_each_site_fails_when_its_number_is_wrong(tree, name, rel, pattern, repl):
    assert run_check(tree)[0] == 0
    edit(tree, rel, pattern, repl)
    code, lines = run_check(tree)
    assert code == 1
    assert [ln for ln in failing(lines) if name in ln], "\n".join(lines)
    assert len(failing(lines)) == 1, "only the broken site may fail:\n" + "\n".join(failing(lines))


def test_the_withdrawn_row_s_withdrawn_only_count_is_checked_twice(tree):
    """The at-a-glance row's "25 withdrawn-only codes" is a site of (p) and
    of (q): a wrong number there fails both, and nothing else."""
    edit(tree, "README.md", r"\): 25( withdrawn-only codes and the 5 dual-status)", r"): 26\1")
    code, lines = run_check(tree)
    assert code == 1
    failed = failing(lines)
    assert len(failed) == 2, "\n".join(failed)
    assert any(WITHDRAWN in ln for ln in failed) and any(WITHDRAWN_ONLY in ln for ln in failed)


def test_a_missing_site_fails(tree):
    edit(tree, "README.md", r"Rows are active and withdrawn entries together", "Rows are all entries")
    code, lines = run_check(tree)
    assert code == 1 and [ln for ln in failing(lines) if ROWS in ln]


def test_the_numbers_come_from_the_data(tree):
    """Drop one withdrawn-only entry from the copy's iso3166.json and keep
    meta consistent: the README, unchanged, is now wrong, and the
    withdrawn-count checks say so."""
    p = tree / "iso3166.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    act = {e["alpha_2"] for e in data["countries"]["active"]}
    wd = data["countries"]["withdrawn"]
    victim = next(i for i, e in enumerate(wd) if e["alpha_2"] not in act
                  and e.get("introduced") is None)
    del wd[victim]
    data["meta"]["count_withdrawn"] = len(wd)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    code, lines = run_check(tree)
    assert code == 1
    failed = "\n".join(failing(lines))
    for name in (WITHDRAWN, STRUCTURE, JSON_EXAMPLE, ROWS, NULLS, WITHDRAWN_ONLY):
        assert name in failed, f"{name} did not fail:\n{failed}"
