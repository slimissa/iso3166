"""A released CHANGELOG heading needs a real date (Rule 33).

tools/check_version_consistency.py fails on any `## [x.y.z]` heading that is
not exactly `## [x.y.z] — YYYY-MM-DD` with a real calendar date; CI runs it
on every push and it is the gate's first line. release.sh preflight runs its
--released-heading mode for the version being released. The v1.14.1 section
was committed as `## [1.14.1] — YYYY-MM-DD` (b0089fb) and every check
accepted it until it was dated by hand (bdb4de7).
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "check_version_consistency.py"
_spec = importlib.util.spec_from_file_location("check_version_consistency", TOOL)
cvc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cvc)

CHANGELOG = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
EM = "—"


def test_every_released_heading_in_the_tree_passes():
    assert cvc.changelog_date_problems(CHANGELOG) == []


def test_the_exemption_is_exactly_the_undated_1_12_5_heading():
    assert set(cvc.UNDATED_RELEASED) == {"1.12.5"}
    assert "\n## [1.12.5]\n" in CHANGELOG


@pytest.mark.parametrize("rest, why", [
    (f" {EM} YYYY-MM-DD", "placeholder"),
    (f" {EM} TBD", "placeholder"),
    ("", "has no date"),
    (f" {EM} 2026-02-30", "impossible date"),
    (f" {EM} 2026-13-01", "impossible date"),
    (" - 2026-11-29", "is not followed by"),
    (f" {EM} 2026-11-29 (hotfix)", "is not followed by"),
    (f"{EM} 2026-11-29", "is not followed by"),
])
def test_a_bad_heading_is_caught(rest, why):
    text = f"# Changelog\n\n## [Unreleased]\n\n## [9.9.9]{rest}\n\n- x\n"
    problems = cvc.changelog_date_problems(text, exempt={})
    assert len(problems) == 1 and why in problems[0], problems


def test_unreleased_and_good_headings_pass():
    text = f"## [Unreleased]\n\n## [2.0.0] {EM} 2028-02-29\n\n## [1.0.0] {EM} 2026-01-01\n"
    assert cvc.changelog_date_problems(text, exempt={}) == []


def test_the_exemption_never_covers_a_placeholder_and_must_stay_needed():
    undated = "## [1.2.3]\n"
    assert cvc.changelog_date_problems(undated, exempt={"1.2.3": "old"}) == []
    placeholder = f"## [1.2.3] {EM} YYYY-MM-DD\n"
    assert "covers only an undated heading" in cvc.changelog_date_problems(
        placeholder, exempt={"1.2.3": "old"})[0]
    dated = f"## [1.2.3] {EM} 2026-01-01\n"
    assert "remove it from UNDATED_RELEASED" in cvc.changelog_date_problems(
        dated, exempt={"1.2.3": "old"})[0]
    assert "does not have" in cvc.changelog_date_problems(
        dated, exempt={"9.9.9": "gone"})[0]


def test_released_heading_mode_has_no_exemption():
    assert cvc.released_heading_problem(CHANGELOG, "1.14.1") is None
    assert "has no date" in cvc.released_heading_problem(CHANGELOG, "1.12.5")
    assert "no '## [0.0.9]' section" in cvc.released_heading_problem(CHANGELOG, "0.0.9")


def test_the_cli_fails_on_a_placeholder_in_a_copy(tmp_path):
    for rel in ("iso3166.json", "VERSION", "README.md", "registry_release.json",
                "tools/version_axes.json", "wrappers/python/pyproject.toml",
                "wrappers/python/iso3166/__init__.py", "wrappers/javascript/package.json",
                "wrappers/rust/Cargo.toml", "wrappers/rust/Cargo.lock", "iso3166.parquet"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_bytes((ROOT / rel).read_bytes())
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    heading = f"\n## [{version}] {EM} "
    assert CHANGELOG.count(heading) == 1
    bad = CHANGELOG.replace(heading, f"\n## [{version}] {EM} YYYY-MM-DD\n<!-- was: ", 1)
    (tmp_path / "CHANGELOG.md").write_text(bad, encoding="utf-8")
    run = lambda *a: subprocess.run([sys.executable, str(TOOL), "--root", str(tmp_path), *a],
                                    capture_output=True, text=True)
    full, one = run(), run("--released-heading", version)
    assert full.returncode == 1 and "[changelog-dates]" in full.stdout, full.stdout[-800:]
    assert one.returncode == 1 and "placeholder" in one.stderr, one.stderr


def test_release_sh_preflight_checks_the_target_heading():
    text = (ROOT / "scripts" / "release.sh").read_text(encoding="utf-8")
    pre = text[text.index('step "0/7 preflight"'):text.index('step "1/7 ')]
    assert 'python3 tools/check_version_consistency.py --released-heading "$VERSION"' in pre
    assert 'grep -q "^## \\[$VERSION\\]" CHANGELOG.md' not in text
