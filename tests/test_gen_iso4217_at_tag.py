"""gen_iso4217_snapshot.py --check --at-tag fetches the source at its tag.

The gate no longer reads a hand-fed iso4217.json: it shallow-clones the tag
the sibling meta file names and compares. Every test points
$ISO4217_UPSTREAM at a local bare repository, so none touches the network.
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from _iso4217_upstream import (META, OLDER_TAG, ROOT, VENDORED_TAG, committed_snapshot,
                               edit_json, make_root, make_upstream, move_tag, pin, run_tool,
                               sha256_text, source_from_snapshot, tag_commit)

TOOL = "gen_iso4217_snapshot.py"


def _upstream(tmp_path, extra_active=(), tags=(VENDORED_TAG,), files=None, root=None):
    """A local upstream; when ROOT is given, pin its meta to the upstream's tag."""
    if files is None:
        files = {"iso4217.json": source_from_snapshot(committed_snapshot(), extra_active)}
    up = make_upstream(tmp_path, files, tags)
    if root is not None:
        pin(root, tag_commit(up, VENDORED_TAG), sha256_text(files.get("iso4217.json", "")))
    return up


def test_the_snapshot_matches_its_source_at_the_tag(tmp_path):
    root = make_root(tmp_path)
    up = _upstream(tmp_path, root=root)
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=up)
    assert r.returncode == 0, r.stdout + r.stderr
    assert f"source: {up} at {VENDORED_TAG}" in r.stdout
    assert "OK" in r.stdout


def test_a_source_that_differs_at_the_tag_is_stale(tmp_path):
    root = make_root(tmp_path)
    up = _upstream(tmp_path, extra_active=("XQQ",), root=root)
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=up)
    assert r.returncode == 1, r.stdout + r.stderr
    assert "STALE" in r.stderr


def test_an_unreachable_upstream_exits_2_naming_url_and_tag(tmp_path):
    root = make_root(tmp_path)
    missing = tmp_path / "no-such-upstream.git"
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=missing)
    assert r.returncode == 2, r.stdout + r.stderr
    assert str(missing) in r.stderr and VENDORED_TAG in r.stderr


def test_a_missing_tag_exits_2_naming_url_and_tag(tmp_path):
    root, up = make_root(tmp_path), _upstream(tmp_path, tags=(OLDER_TAG,))
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=up)
    assert r.returncode == 2, r.stdout + r.stderr
    assert str(up) in r.stderr and VENDORED_TAG in r.stderr


def test_a_branch_with_the_tag_name_is_not_a_tag(tmp_path):
    root = make_root(tmp_path)
    up = _upstream(tmp_path, tags=())
    subprocess.run(["git", "branch", VENDORED_TAG, "main"], cwd=up, check=True)
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=up)
    assert r.returncode == 2, r.stdout + r.stderr
    assert f"{VENDORED_TAG} is not a tag" in r.stderr


def test_a_tag_without_iso4217_json_exits_2(tmp_path):
    root = make_root(tmp_path)
    up = _upstream(tmp_path, files={"README.md": "no registry here\n"})
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=up)
    assert r.returncode == 2, r.stdout + r.stderr
    assert str(up) in r.stderr and VENDORED_TAG in r.stderr and "iso4217.json" in r.stderr


def test_the_temporary_clone_is_removed(tmp_path):
    root = make_root(tmp_path)
    up = _upstream(tmp_path, root=root)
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


# --- A2: the tag and the file are pinned by commit and hash -------------------

def test_a_moved_tag_fails_before_the_content_is_compared(tmp_path):
    root = make_root(tmp_path)
    up = _upstream(tmp_path, root=root)
    pinned = tag_commit(up, VENDORED_TAG)
    moved = move_tag(up, VENDORED_TAG, tmp_path)
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=up)
    assert r.returncode == 1, r.stdout + r.stderr
    assert f"tag {VENDORED_TAG} moved: expected {pinned}, got {moved}" in r.stderr
    assert "STALE" not in r.stderr and "OK" not in r.stdout


def test_a_hand_edited_source_fails_even_when_the_codes_match(tmp_path):
    """Whitespace only: the codes, and so the content comparison, are unchanged."""
    root = make_root(tmp_path)
    good = source_from_snapshot(committed_snapshot())
    up = make_upstream(tmp_path, {"iso4217.json": good + "\n"})
    pin(root, tag_commit(up, VENDORED_TAG), sha256_text(good))
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=up)
    assert r.returncode == 1, r.stdout + r.stderr
    assert f"expected {sha256_text(good)} (source_sha256" in r.stderr
    assert sha256_text(good + "\n") in r.stderr


def test_the_committed_pins_name_iso4217_v2_0_0():
    doc = __import__("json").loads((ROOT / "tools" / META).read_text(encoding="utf-8"))
    assert (doc["source_version"], doc["source_commit"], doc["source_sha256"]) == (
        "2.0.0", "3b2135bc51ba6516013f408a0a02bf4746c48430",
        "434303a6cf6eec1384ff2535f7aa8521735318e201e1097dac5808575d1b977c")
    assert "source_commit" not in doc["meta"] and "source_sha256" not in doc["meta"]


def test_at_tag_refuses_a_meta_file_without_pins(tmp_path):
    root = make_root(tmp_path)
    up = _upstream(tmp_path, root=root)
    edit_json(root / "tools" / META, lambda d: d.pop("source_commit"))
    r = run_tool(root, TOOL, "--check", "--at-tag", upstream=up)
    assert r.returncode == 2 and "source_commit is missing at the top level" in r.stderr


CHECK = "check_iso4217_snapshot.py"


def test_the_offline_check_accepts_the_committed_pins(tmp_path):
    root = make_root(tmp_path, tools=(CHECK,))
    r = run_tool(root, CHECK)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("change, expect", [
    (lambda d: d.pop("source_commit"), "source_commit is missing at the top level"),
    (lambda d: d.pop("source_sha256"), "source_sha256 is missing at the top level"),
    (lambda d: d.update(source_commit=d["source_commit"].upper()), "is not 40 lowercase hex"),
    (lambda d: d.update(source_commit=d["source_commit"][:12]), "is not 40 lowercase hex"),
    (lambda d: d.update(source_sha256=d["source_sha256"][:40]), "is not 64 lowercase hex"),
    (lambda d: d.update(source_sha256=7), "is not 64 lowercase hex"),
], ids=["no-commit", "no-sha256", "commit-upper", "commit-short", "sha256-short", "sha256-int"])
def test_the_offline_check_refuses_a_bad_pin(tmp_path, change, expect):
    root = make_root(tmp_path, tools=(CHECK,))
    edit_json(root / "tools" / META, change)
    r = run_tool(root, CHECK)
    assert r.returncode == 1, r.stdout + r.stderr
    assert expect in r.stderr
