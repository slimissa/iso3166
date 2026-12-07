"""release.sh preflight prints the latest scheduled-checks run (Rule 35).

One line, never a stop: "  scheduled checks: <conclusion> (<date>, run <id>)",
"WARN: " before a failure, "  scheduled checks: unavailable" when there is no
run or gh cannot answer. The release.sh block between "# BEGIN
scheduled-checks" and "# END scheduled-checks" runs here on its own, with a
stub gh that applies the block's own --jq filter (with jq) to canned JSON.
A dry run and a real run run the same block.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
RELEASE = (ROOT / "scripts" / "release.sh").read_text(encoding="utf-8")

STUB = r'''#!/usr/bin/env bash
# gh run list ... --jq FILTER: print $GH_JSON through FILTER; exit $GH_RC.
printf '%s\n' "$*" >> "$GH_LOG"
[ "${GH_RC:-0}" = 0 ] || { echo "gh: not logged in" >&2; exit "$GH_RC"; }
filter=""
while [ $# -gt 0 ]; do
    if [ "$1" = "--jq" ]; then filter="$2"; shift; fi
    shift
done
printf '%s' "$GH_JSON" | jq -r "$filter"
'''


def block() -> str:
    begin = RELEASE.index("# BEGIN scheduled-checks")
    return RELEASE[begin:RELEASE.index("# END scheduled-checks")]


def _run(tmp_path, runs, dry_run="0", gh_rc=0):
    bindir = tmp_path / "bin"
    bindir.mkdir(exist_ok=True)
    (bindir / "gh").write_text(STUB, encoding="utf-8")
    (bindir / "gh").chmod(0o755)
    script = ("set -euo pipefail\n"
              "die() { printf 'ERROR: %s\\n' \"$*\" >&2; exit 1; }\n"
              f"DRY_RUN={dry_run}\n" + block() + "\necho 'after the block'\n")
    env = dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}", GH_JSON=json.dumps(runs),
               GH_RC=str(gh_rc), GH_LOG=str(tmp_path / "gh.log"))
    return subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=env)


def _gh_run(status="completed", conclusion="success", created="2026-12-07T05:41:12Z", id_=123456789):
    return {"status": status, "conclusion": conclusion, "createdAt": created, "databaseId": id_}


pytestmark = pytest.mark.skipif(shutil.which("jq") is None, reason="the stub gh needs jq")


@pytest.mark.parametrize("dry_run", ["0", "1"])
def test_a_green_run_is_one_plain_line(tmp_path, dry_run):
    r = _run(tmp_path, [_gh_run()], dry_run)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout == "  scheduled checks: success (2026-12-07, run 123456789)\nafter the block\n"


@pytest.mark.parametrize("dry_run", ["0", "1"])
def test_a_failed_run_warns_and_continues(tmp_path, dry_run):
    r = _run(tmp_path, [_gh_run(conclusion="failure"), _gh_run(id_=1)], dry_run)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout == "WARN: scheduled checks: failure (2026-12-07, run 123456789)\nafter the block\n"


@pytest.mark.parametrize("runs, gh_rc", [([], 0), ([_gh_run()], 4)], ids=["no-run", "gh-fails"])
@pytest.mark.parametrize("dry_run", ["0", "1"])
def test_no_run_or_no_gh_is_unavailable(tmp_path, runs, gh_rc, dry_run):
    r = _run(tmp_path, runs, dry_run, gh_rc)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout == "  scheduled checks: unavailable\nafter the block\n"


def test_other_conclusions_and_a_run_in_progress_are_printed_as_is(tmp_path):
    r = _run(tmp_path, [_gh_run(conclusion="cancelled")])
    assert r.stdout.splitlines()[0] == "  scheduled checks: cancelled (2026-12-07, run 123456789)"
    r = _run(tmp_path, [_gh_run(status="in_progress", conclusion="")])
    assert r.stdout.splitlines()[0] == "  scheduled checks: in_progress (2026-12-07, run 123456789)"


def test_unexpected_gh_output_is_unavailable(tmp_path):
    """tests/test_release_force.sh's stub answers every run list with this."""
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "gh").write_text("#!/usr/bin/env bash\necho 'completed success'\n", encoding="utf-8")
    (bindir / "gh").chmod(0o755)
    script = "set -euo pipefail\n" + block()
    r = subprocess.run(["bash", "-c", script], capture_output=True, text=True,
                       env=dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}"))
    assert r.returncode == 0 and r.stdout == "  scheduled checks: unavailable\n", r.stdout + r.stderr


def test_the_query_names_the_workflow_and_main(tmp_path):
    _run(tmp_path, [_gh_run()])
    call = (tmp_path / "gh.log").read_text(encoding="utf-8")
    assert call.startswith("run list --workflow scheduled-checks.yml --branch main --limit 1 ")


def test_the_block_is_in_preflight_and_cannot_stop_it():
    begin = RELEASE.index("# BEGIN scheduled-checks")
    assert RELEASE.index('step "0/7 preflight"') < begin < RELEASE.index('step "1/7')
    assert "die " not in block() and "exit" not in block()
    assert "DRY_RUN" not in block(), "a dry run and a real run print the same"
