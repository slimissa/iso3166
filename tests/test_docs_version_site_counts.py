"""The version-site counts follow tools/version_axes.json (v1.15.11).

README's at-a-glance row said 11 version sites, 7 bumped, while
tools/version_axes.json lists 12; docs/RELEASE_PATTERN.md gave ISO 3166
eight in one place and eleven in another. Check (r) of
tools/check_docs_match_tree.py now derives every one of those numbers from
version_axes.json. This file asserts that

  1. the three checks pass on the current tree;
  2. each fails when its site carries a wrong number (on a copy), and only
     that check fails;
  3. the numbers come from version_axes.json: adding a site to the copy's
     list makes the unchanged docs fail.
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

ROW = "README at-a-glance version-site row matches tools/version_axes.json"
SECTION = "README Section 16 version-site counts match tools/version_axes.json"
PATTERN = "RELEASE_PATTERN.md ISO 3166 version-site counts match tools/version_axes.json"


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


def test_the_checks_exist_and_pass_on_this_tree():
    code, lines = run_check(ROOT)
    for name in (ROW, SECTION, PATTERN):
        assert f"OK: {name}" in lines, name
    assert code == 0, "\n".join(failing(lines))


@pytest.mark.parametrize("name,rel,pattern,repl", [
    (ROW, "README.md", r"^(\| \*\*Version sites\*\* \| )12( files)", r"\g<1>11\2"),
    (ROW, "README.md", r"(release\.sh` bumps )7( of them)", r"\g<1>8\2"),
    (ROW, "README.md", r"(of them and )3( more follow from regeneration)", r"\g<1>2\2"),
    (SECTION, "README.md", r"(held by )twelve( files)", r"\1eleven\2"),
    (SECTION, "README.md", r"(writes the )seven( sites with `bumped: true`)", r"\1eight\2"),
    (SECTION, "README.md", r"(`bumped: true` \()1, 2, 4 to 8(\))", r"\g<1>1 to 7\2"),
    (SECTION, "README.md", r"(The other )five( are not bumped by hand)", r"\1four\2"),
    (PATTERN, "docs/RELEASE_PATTERN.md", r"(ISO 3166 \(`scripts/release\.sh`, one axis, )twelve",
     r"\1eight"),
    (PATTERN, "docs/RELEASE_PATTERN.md", r"(the )twelve( that\s+ISO 3166 tracks)", r"\1eleven\2"),
])
def test_each_site_fails_when_its_number_is_wrong(tree, name, rel, pattern, repl):
    assert run_check(tree)[0] == 0
    edit(tree, rel, pattern, repl)
    code, lines = run_check(tree)
    assert code == 1
    assert [ln for ln in failing(lines) if name in ln], "\n".join(lines)
    assert len(failing(lines)) == 1, "only the broken site may fail:\n" + "\n".join(failing(lines))


def test_the_numbers_come_from_version_axes(tree):
    p = tree / "tools" / "version_axes.json"
    axes = json.loads(p.read_text(encoding="utf-8"))
    extra = dict(axes["sites"][0], name="extra-site", path="EXTRA")
    axes["sites"].append(extra)
    p.write_text(json.dumps(axes, indent=2) + "\n", encoding="utf-8")
    failed = "\n".join(failing(run_check(tree)[1]))
    for name in (ROW, SECTION, PATTERN):
        assert name in failed, f"{name} did not fail:\n{failed}"
