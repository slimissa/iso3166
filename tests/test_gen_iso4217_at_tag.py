"""gen_iso4217_snapshot.py --check --at-tag fetches the source at its tag.

The gate no longer reads a hand-fed iso4217.json: it shallow-clones the tag
the sibling meta file names and compares. Every test points
$ISO4217_UPSTREAM at a local bare repository, so none touches the network.
"""
import os
import shutil
import subprocess
from pathlib import Path

from _iso4217_upstream import (ROOT, committed_snapshot, make_root, make_upstream,
                               run_tool, source_from_snapshot)

TOOL = "gen_iso4217_snapshot.py"


def _upstream(tmp_path, extra_active=(), tags=("v1.9.7",), files=None):
    if files is None:
        files = {"iso4217.json": source_from_snapshot(committed_snapshot(), extra_active)}
    return make_upstream(tmp_path, files, tags)


def test_the_snapshot_matches_its_source_at_the_tag(tmp_path):
    root, up = make_root(tmp_path), _upstream(tmp_path)
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=up)
    assert r.returncode == 0, r.stdout + r.stderr
    assert f"source: {up} at v1.9.7" in r.stdout
    assert "OK" in r.stdout


def test_a_source_that_differs_at_the_tag_is_stale(tmp_path):
    root, up = make_root(tmp_path), _upstream(tmp_path, extra_active=("XQQ",))
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=up)
    assert r.returncode == 1, r.stdout + r.stderr
    assert "STALE" in r.stderr


def test_an_unreachable_upstream_exits_2_naming_url_and_tag(tmp_path):
    root = make_root(tmp_path)
    missing = tmp_path / "no-such-upstream.git"
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=missing)
    assert r.returncode == 2, r.stdout + r.stderr
    assert str(missing) in r.stderr and "v1.9.7" in r.stderr


def test_a_missing_tag_exits_2_naming_url_and_tag(tmp_path):
    root, up = make_root(tmp_path), _upstream(tmp_path, tags=("v1.9.6",))
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=up)
    assert r.returncode == 2, r.stdout + r.stderr
    assert str(up) in r.stderr and "v1.9.7" in r.stderr


def test_a_branch_with_the_tag_name_is_not_a_tag(tmp_path):
    root = make_root(tmp_path)
    up = _upstream(tmp_path, tags=())
    subprocess.run(["git", "branch", "v1.9.7", "main"], cwd=up, check=True)
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=up)
    assert r.returncode == 2, r.stdout + r.stderr
    assert "v1.9.7 is not a tag" in r.stderr


def test_a_tag_without_iso4217_json_exits_2(tmp_path):
    root = make_root(tmp_path)
    up = _upstream(tmp_path, files={"README.md": "no registry here\n"})
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=up)
    assert r.returncode == 2, r.stdout + r.stderr
    assert str(up) in r.stderr and "v1.9.7" in r.stderr and "iso4217.json" in r.stderr


def test_the_temporary_clone_is_removed(tmp_path):
    root, up = make_root(tmp_path), _upstream(tmp_path)
    scratch = tmp_path / "scratch-tmp"
    for upstream in (up, tmp_path / "unreachable.git"):
        run_tool(root, TOOL, "--check", "--at-tag", upstream=upstream, tmpdir=scratch)
        assert list(scratch.iterdir()) == [], list(scratch.iterdir())


def test_at_tag_is_a_check_mode_only(tmp_path):
    root, up = make_root(tmp_path), _upstream(tmp_path)
    before = (root / "tools" / "iso4217_snapshot.json").read_bytes()
    r = run_tool(root, TOOL, "--at-tag", upstream=up)
    assert r.returncode == 2 and "--at-tag needs --check" in r.stderr
    r = run_tool(root, TOOL, "--check", "--at-tag", "--source", "x.json", upstream=up)
    assert r.returncode == 2 and "not allowed with" in r.stderr
    assert (root / "tools" / "iso4217_snapshot.json").read_bytes() == before


def test_source_path_still_works(tmp_path):
    root = make_root(tmp_path)
    src = tmp_path / "iso4217.json"
    src.write_text(source_from_snapshot(committed_snapshot()), encoding="utf-8")
    r = run_tool(root, TOOL, "--check", "--source", str(src))
    assert r.returncode == 0, r.stdout + r.stderr


# --- release.sh: the gate fetches; CURRENCY_SOURCE is retired ----------------

RELEASE_SH = ROOT / "scripts" / "release.sh"


def test_the_gate_line_fetches_at_the_tag():
    text = RELEASE_SH.read_text(encoding="utf-8")
    assert "        gate python3 tools/gen_iso4217_snapshot.py --check --at-tag\n" in text
    assert "--source \"$CURRENCY_SOURCE\"" not in text
    assert "CURRENCY_SOURCE=" not in text, "release.sh must not default CURRENCY_SOURCE"


def test_release_sh_refuses_currency_source_in_preflight(tmp_path):
    """The refusal is the first check of step 0: it runs in an empty directory."""
    (tmp_path / "scripts").mkdir()
    shutil.copy2(RELEASE_SH, tmp_path / "scripts" / "release.sh")
    env = {**os.environ, "CURRENCY_SOURCE": "/tmp/iso4217-v1.9.7.json", "TMPDIR": str(tmp_path)}
    r = subprocess.run(["bash", str(tmp_path / "scripts" / "release.sh"), "9.9.9", "--dry-run"],
                       capture_output=True, text=True, env=env, cwd=tmp_path)
    assert r.returncode == 1, r.stdout + r.stderr
    assert ("ERROR: CURRENCY_SOURCE is retired; the gate fetches slimissa/iso4217 "
            "at the vendored tag") in r.stderr
    assert "=== 0/7 preflight ===" in r.stdout
