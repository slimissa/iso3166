"""The released heading carries the release date (Rule 34, v1.14.3).

check_version_consistency.py --released-heading X.Y.Z --release-date D fails
when the heading is dated, but not D. release.sh preflight passes today's
date: a real run (and a --force resume) stops, a --dry-run warns. The
release.sh block between "# BEGIN release-date" and "# END release-date"
runs here on its own, in a scratch root, with the real checker.
"""
import shutil
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CHECKER = ROOT / "tools" / "check_version_consistency.py"
RELEASE = (ROOT / "scripts" / "release.sh").read_text(encoding="utf-8")
TODAY = date.today().isoformat()
OTHER = (date.today() - timedelta(days=3)).isoformat()


def _root(tmp_path, heading):
    root = tmp_path / "root"
    (root / "tools").mkdir(parents=True)
    for f in ("check_version_consistency.py", "version_axes.json"):
        shutil.copy2(ROOT / "tools" / f, root / "tools" / f)
    (root / "iso3166.json").write_text("{}\n", encoding="utf-8")
    (root / "CHANGELOG.md").write_text(
        f"# Changelog\n\n## [Unreleased]\n\n{heading}\n\n- x\n", encoding="utf-8")
    return root


def _check(root, *args):
    return subprocess.run([sys.executable, str(root / "tools" / CHECKER.name), *args],
                          capture_output=True, text=True, cwd=root)


@pytest.mark.parametrize("heading, release_date, rc, text", [
    ("## [9.9.9] — 2026-12-20", "2026-12-20", 0, "is dated 2026-12-20, the release date"),
    ("## [9.9.9] — 2026-12-03", "2026-12-06", 1,
     "'## [9.9.9] — 2026-12-03' is dated 2026-12-03, but the release date is 2026-12-06"),
    ("## [9.9.9] — YYYY-MM-DD", "2026-12-06", 1, "has a placeholder instead of a date"),
    ("## [9.9.9]", "2026-12-06", 1, "has no date"),
], ids=["same-date", "other-date", "placeholder-first", "undated-first"])
def test_release_date(tmp_path, heading, release_date, rc, text):
    r = _check(_root(tmp_path, heading), "--released-heading", "9.9.9", "--release-date", release_date)
    assert r.returncode == rc, r.stdout + r.stderr
    assert text in r.stdout + r.stderr


def test_without_release_date_rule_33_alone_still_passes_a_past_date(tmp_path):
    r = _check(_root(tmp_path, "## [9.9.9] — 2026-12-03"), "--released-heading", "9.9.9")
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("args", [["--release-date", "2026-12-06"],
                                  ["--released-heading", "9.9.9", "--release-date", "2026-12-6"],
                                  ["--released-heading", "9.9.9", "--release-date", "2026-02-30"]],
                         ids=["no-heading", "short-date", "impossible-date"])
def test_bad_release_date_arguments_exit_2(tmp_path, args):
    r = _check(_root(tmp_path, "## [9.9.9] — 2026-12-06"), *args)
    assert r.returncode == 2, r.stdout + r.stderr


def test_the_v1_14_2_reference_fails_the_rule():
    """Headed 2026-12-03, released 2026-12-06: Rule 33 passed, Rule 34 does not."""
    r = subprocess.run([sys.executable, str(CHECKER), "--released-heading", "1.14.2",
                        "--release-date", "2026-12-06"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 1 and "but the release date is 2026-12-06" in r.stderr


# --- release.sh preflight -----------------------------------------------------

def block() -> str:
    begin = RELEASE.index("# BEGIN release-date")
    return RELEASE[begin:RELEASE.index("# END release-date")]


def test_the_block_follows_the_rule_33_check_in_preflight():
    rule33 = RELEASE.index('python3 tools/check_version_consistency.py --released-heading "$VERSION" \\\n    || die')
    begin = RELEASE.index("# BEGIN release-date")
    assert RELEASE.index('step "0/7 preflight"') < rule33 < begin < RELEASE.index('step "1/7')
    assert 'RELEASE_DATE="$(date +%F)"' in block()
    assert '--release-date "$RELEASE_DATE"' in block()


def _run_block(root, dry_run):
    script = ("set -euo pipefail\n"
              "die() { printf 'ERROR: %s\\n' \"$*\" >&2; exit 1; }\n"
              f"VERSION=9.9.9\nDRY_RUN={dry_run}\n" + block() + "\necho 'after the block'\n")
    return subprocess.run(["bash", "-c", script], capture_output=True, text=True, cwd=root)


@pytest.mark.parametrize("dry_run", ["0", "1"])
def test_a_heading_dated_today_passes(tmp_path, dry_run):
    r = _run_block(_root(tmp_path, f"## [9.9.9] — {TODAY}"), dry_run)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "WARN" not in r.stdout and "after the block" in r.stdout


def test_a_real_run_stops_on_another_date(tmp_path):
    """A real run, and a --force resume (DRY_RUN=0 too), stop."""
    r = _run_block(_root(tmp_path, f"## [9.9.9] — {OTHER}"), "0")
    assert r.returncode == 1, r.stdout + r.stderr
    assert f"ERROR: the '## [9.9.9]' heading must carry the release date, {TODAY} (Rule 34" in r.stderr
    assert "after the block" not in r.stdout


def test_a_dry_run_warns_and_continues(tmp_path):
    r = _run_block(_root(tmp_path, f"## [9.9.9] — {OTHER}"), "1")
    assert r.returncode == 0, r.stdout + r.stderr
    assert (f"WARN: the '## [9.9.9]' heading is not dated {TODAY}; a real run today "
            "would stop here (Rule 34)") in r.stdout
    assert "after the block" in r.stdout
