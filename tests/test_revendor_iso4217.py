"""tools/revendor_iso4217.py vendors slimissa/iso4217 at a tag.

The upstream is a local bare repository ($ISO4217_UPSTREAM), so no test
touches the network. The acceptance case: vendoring the vendored tag again
on its vendored_at date leaves the snapshot byte-identical and the meta file
identical apart from source_commit and source_sha256 (here the local
upstream's; against github.com they are the committed values). The tag,
the date and the next and older releases come from the committed meta file
(tests/_iso4217_upstream.py), so a re-vendor moves these tests with it.
"""
import json
import subprocess
from datetime import date

import pytest

from _iso4217_upstream import (META, NEXT_TAG, NEXT_VERSION, SNAPSHOT, VENDORED_AT,
                               VENDORED_TAG, VENDORED_VERSION, committed_snapshot, git,
                               make_root, make_upstream, run_tool, sha256_text,
                               source_from_snapshot, tag_commit)
from test_snapshot_meta import problems as cc2_problems

TOOL = "revendor_iso4217.py"
TOOLS = ("gen_iso4217_snapshot.py", TOOL, "cadence.py")


def _root(tmp_path):
    return make_root(tmp_path, tools=TOOLS)


def _texts(root):
    return ((root / "tools" / SNAPSHOT).read_text(encoding="utf-8"),
            (root / "tools" / META).read_text(encoding="utf-8"))


def test_revendoring_the_vendored_tag_changes_nothing_but_the_pins(tmp_path):
    root = _root(tmp_path)
    source = source_from_snapshot(committed_snapshot())
    up = make_upstream(tmp_path, {"iso4217.json": source})
    snap_before, meta_before = _texts(root)
    r = run_tool(root, TOOL, "--tag", VENDORED_TAG, "--today", VENDORED_AT, upstream=up)
    assert r.returncode == 0, r.stdout + r.stderr
    snap_after, meta_after = _texts(root)
    assert snap_after == snap_before, "the snapshot must be byte-identical"
    want = json.loads(meta_before)
    want["source_commit"] = tag_commit(up, VENDORED_TAG)
    want["source_sha256"] = sha256_text(source)
    assert meta_after == json.dumps(want, indent=2, ensure_ascii=False) + "\n"
    assert want["snapshot_sha256"] == sha256_text(snap_after)
    assert "tools/iso4217_snapshot.json: unchanged" in r.stdout
    # The gate's check accepts what the tool wrote.
    r = run_tool(root, "gen_iso4217_snapshot.py", "--check", "--at-tag", upstream=up)
    assert r.returncode == 0, r.stdout + r.stderr


def test_a_meta_without_the_snapshot_pin_gains_only_that_key(tmp_path):
    """v1.15.5: from a pre-v1.15.5 meta, re-vendoring the vendored tag adds snapshot_sha256
    right after source_sha256 and changes nothing else but the upstream pins."""
    root = _root(tmp_path)
    meta_path = root / "tools" / META
    old = json.loads(meta_path.read_text(encoding="utf-8"))
    del old["snapshot_sha256"]
    meta_path.write_text(json.dumps(old, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    source = source_from_snapshot(committed_snapshot())
    up = make_upstream(tmp_path, {"iso4217.json": source})
    snap_before, _ = _texts(root)
    r = run_tool(root, TOOL, "--tag", VENDORED_TAG, "--today", VENDORED_AT, upstream=up)
    assert r.returncode == 0, r.stdout + r.stderr
    snap_after, meta_after = _texts(root)
    assert snap_after == snap_before
    new = json.loads(meta_after)
    keys = list(new)
    assert keys.index("snapshot_sha256") == keys.index("source_sha256") + 1
    assert new["snapshot_sha256"] == sha256_text(snap_after)
    assert {k: v for k, v in new.items() if k != "snapshot_sha256"} == {
        **old, "source_commit": tag_commit(up, VENDORED_TAG), "source_sha256": sha256_text(source)}
    assert "snapshot_sha256: None -> " in r.stdout


def test_a_new_release_rewrites_every_vendoring_key(tmp_path):
    root = _root(tmp_path)
    snap = committed_snapshot()
    snap["meta"]["iso4217_version"] = NEXT_VERSION
    source = source_from_snapshot(snap, extra_active=("XQQ",))
    up = make_upstream(tmp_path, {"iso4217.json": source}, tags=(NEXT_TAG,))
    r = run_tool(root, TOOL, "--tag", NEXT_TAG, "--today", "2027-01-31", upstream=up)
    assert r.returncode == 0, r.stdout + r.stderr
    new_snap = json.loads((root / "tools" / SNAPSHOT).read_text(encoding="utf-8"))
    meta = json.loads((root / "tools" / META).read_text(encoding="utf-8"))
    assert "XQQ" in new_snap["active"] and new_snap["meta"]["iso4217_version"] == NEXT_VERSION
    assert new_snap["meta"]["review_by"] == "2027-04-30"          # +3 months, clamped
    assert (meta["source_version"], meta["vendored_at"]) == (NEXT_VERSION, "2027-01-31")
    assert meta["vendored_from"] == f"https://github.com/slimissa/iso4217/blob/{NEXT_TAG}/iso4217.json"
    assert (meta["source_commit"], meta["source_sha256"]) == (tag_commit(up, NEXT_TAG),
                                                              sha256_text(source))
    assert (meta["meta"]["source_version"], meta["meta"]["vendored_at"],
            meta["meta"]["review_by"]) == (NEXT_VERSION, "2027-01-31", "2027-04-30")
    # Every CC-2 rule holds on the rewritten pair, pins included.
    assert cc2_problems(root / "tools" / META, root / "tools" / SNAPSHOT) == []
    assert "+1 active: XQQ" in r.stdout
    assert f"source_version: '{VENDORED_VERSION}' -> '{NEXT_VERSION}'" in r.stdout


def test_vendored_at_defaults_to_today(tmp_path):
    root = _root(tmp_path)
    up = make_upstream(tmp_path, {"iso4217.json": source_from_snapshot(committed_snapshot())})
    before = date.today().isoformat()
    r = run_tool(root, TOOL, "--tag", VENDORED_TAG, upstream=up)
    after = date.today().isoformat()
    assert r.returncode == 0, r.stdout + r.stderr
    meta = json.loads((root / "tools" / META).read_text(encoding="utf-8"))
    assert meta["vendored_at"] in (before, after)


@pytest.mark.parametrize("case", ["unreachable", "missing-tag", "wrong-version"])
def test_a_failed_fetch_writes_nothing(tmp_path, case):
    root = _root(tmp_path)
    before = _texts(root)
    if case == "unreachable":
        up, tag = tmp_path / "nowhere.git", VENDORED_TAG
    elif case == "missing-tag":
        up = make_upstream(tmp_path, {"iso4217.json": source_from_snapshot(committed_snapshot())})
        tag = NEXT_TAG
    else:   # the tag says NEXT_VERSION, the file says VENDORED_VERSION
        up = make_upstream(tmp_path, {"iso4217.json": source_from_snapshot(committed_snapshot())},
                           tags=(NEXT_TAG,))
        tag = NEXT_TAG
    r = run_tool(root, TOOL, "--tag", tag, "--today", "2026-12-06", upstream=up)
    assert r.returncode == 2, r.stdout + r.stderr
    assert tag in r.stderr
    assert _texts(root) == before


@pytest.mark.parametrize("args", [["--tag", VENDORED_VERSION], ["--tag", "v1.9"],
                                  ["--tag", VENDORED_TAG, "--today", "2026-02-30"]])
def test_bad_arguments_exit_2(tmp_path, args):
    root = _root(tmp_path)
    before = _texts(root)
    r = run_tool(root, TOOL, *args, upstream=tmp_path / "unused.git")
    assert r.returncode == 2
    assert _texts(root) == before


def test_it_never_stages_or_commits(tmp_path):
    root = _root(tmp_path)
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    head = git(root, "rev-parse", "HEAD")
    snap = committed_snapshot()
    snap["meta"]["iso4217_version"] = NEXT_VERSION
    up = make_upstream(tmp_path, {"iso4217.json": source_from_snapshot(snap, ("XQQ",))},
                       tags=(NEXT_TAG,))
    r = run_tool(root, TOOL, "--tag", NEXT_TAG, "--today", "2027-01-15", upstream=up)
    assert r.returncode == 0, r.stdout + r.stderr
    assert git(root, "rev-parse", "HEAD") == head
    assert git(root, "diff", "--cached", "--name-only") == ""
    changed = git(root, "diff", "--name-only").splitlines()
    assert sorted(changed) == sorted([f"tools/{META}", f"tools/{SNAPSHOT}"])
    assert "stages and commits nothing" in r.stdout
