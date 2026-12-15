"""release.sh checks the release claims in preflight (v1.15.2).

2026-12-14: tools/release_claims.json had no entry for 1.15.1. The gate in
step 2 stopped on it after step 1 had bumped seven version sites, leaving a
dirty tree. The block between "# BEGIN release-claims" and "# END
release-claims" now runs before step 1; it runs here on its own, against a
stub of tools/check_release_claims.py.
"""
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
RELEASE = (ROOT / "scripts" / "release.sh").read_text(encoding="utf-8")


def block() -> str:
    begin = RELEASE.index("# BEGIN release-claims")
    return RELEASE[begin:RELEASE.index("# END release-claims")]


@pytest.mark.parametrize("exit_code, ok", [(0, True), (2, False)])
def test_the_block_stops_on_missing_claims(tmp_path, exit_code, ok):
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "check_release_claims.py").write_text(
        f"import sys\nsys.exit({exit_code})\n", encoding="utf-8")
    script = ("set -euo pipefail\n"
              "die() { echo \"ERROR: $*\" >&2; exit 1; }\n"
              "VERSION=9.9.9\n" + block())
    r = subprocess.run(["bash", "-c", script], cwd=tmp_path,
                       capture_output=True, text=True)
    if ok:
        assert r.returncode == 0, r.stderr
        assert "release claims for 9.9.9 verified" in r.stdout
    else:
        assert r.returncode == 1
        assert "the claims for 9.9.9 are missing or fail" in r.stderr


def test_the_block_runs_before_anything_is_bumped():
    assert RELEASE.index("# BEGIN release-claims") < RELEASE.index('step "1/7 bump version sites')
