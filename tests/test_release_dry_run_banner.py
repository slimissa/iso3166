"""release.sh ends a dry run with a dry-run banner (v1.14.3).

`release.sh --dry-run` used to end with `=== done — v1.14.2 released ===`,
the line a real release prints. The last block, between "# BEGIN
final-banner" and "# END final-banner", runs here on its own; the dynamic
proof in a throwaway repository is tests/test_release_force.sh, scenario 12.
"""
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
RELEASE = (ROOT / "scripts" / "release.sh").read_text(encoding="utf-8")


def block() -> str:
    begin = RELEASE.index("# BEGIN final-banner")
    return RELEASE[begin:RELEASE.index("# END final-banner")]


@pytest.mark.parametrize("dry_run, last", [
    ("1", "=== dry run complete — nothing released (v9.9.9) ==="),
    ("0", "=== done — v9.9.9 released ==="),
])
def test_the_last_line(dry_run, last):
    script = ("set -euo pipefail\nstep() { printf '\\n=== %s ===\\n' \"$*\"; }\n"
              f"VERSION=9.9.9\nDRY_RUN={dry_run}\n" + block())
    r = subprocess.run(["bash", "-c", script], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip().splitlines()[-1] == last


def test_the_banner_is_the_last_thing_release_sh_prints():
    end = RELEASE.index("# END final-banner")
    assert RELEASE[end:].strip() == "# END final-banner"
    assert RELEASE.count('step "done — v$VERSION released"') == 1
    assert 'step "done — v$VERSION released"' in block()


def test_the_dynamic_scenario_is_pinned():
    force = (ROOT / "tests" / "test_release_force.sh").read_text(encoding="utf-8")
    assert '"=== dry run complete — nothing released (v0.0.2) ==="' in force
