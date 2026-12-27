"""gen_iso4217_snapshot.py --check --at-latest reports content drift upstream.

It lists the stable tags of source_repo, fetches iso4217.json at the highest
one and compares it with the committed snapshot, ignoring the meta keys that
only name the source release. Every test points $ISO4217_UPSTREAM at a local
bare repository, so none touches the network.
"""
import json
from pathlib import Path

from _iso4217_upstream import (META, NEXT_MAJOR_TAG, NEXT_MINOR_TAG, NEXT_MINOR_VERSION,
                               NEXT_TAG, NEXT_VERSION, OLDER_TAG, SNAPSHOT, ROOT,
                               VENDORED_TAG, VENDORED_VERSION, committed_snapshot, edit_json,
                               git, make_root, make_upstream, run_tool, source_from_snapshot)

TOOL = "gen_iso4217_snapshot.py"
TOOLS = ("gen_iso4217_snapshot.py", "check_snapshot_freshness.py")


def _source(version=VENDORED_VERSION, updated=None, extra_active=(), drop_withdrawn=()):
    snap = committed_snapshot()
    doc = json.loads(source_from_snapshot(snap, extra_active))
    doc["meta"]["version"] = version
    if updated:
        doc["meta"]["updated"] = updated
    doc["currencies"]["withdrawn"] = [e for e in doc["currencies"]["withdrawn"]
                                      if e["code"] not in drop_withdrawn]
    return json.dumps(doc, indent=2) + "\n"


def _add_release(bare: Path, tmp: Path, tag: str, files: dict) -> None:
    """A second commit on BARE holding FILES (others removed), tagged TAG."""
    work = tmp / f"work-{tag}"
    git(tmp, "clone", "-q", str(bare), str(work))
    for p in work.iterdir():
        if p.name != ".git":
            p.unlink()
    for rel, text in files.items():
        (work / rel).write_text(text, encoding="utf-8")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", tag)
    git(work, "tag", "-a", tag, "-m", tag)
    git(work, "push", "-q", "origin", "HEAD:main", f"refs/tags/{tag}")


def _upstream(tmp_path, latest=None, tags=(VENDORED_TAG,)):
    up = make_upstream(tmp_path, {"iso4217.json": _source()}, tags)
    if latest is not None:
        tag, files = latest
        _add_release(up, tmp_path, tag, files)
    return up


def _run(root, up, *args):
    return run_tool(root, TOOL, *args, upstream=up, tmpdir=root.parent / "tmp")


def test_the_vendored_tag_is_the_latest(tmp_path):
    root = make_root(tmp_path, TOOLS)
    r = _run(root, _upstream(tmp_path), "--check", "--at-latest")
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout == f"latest {VENDORED_TAG} (vendored {VENDORED_TAG}): vendored is the latest\n"


def test_pre_release_tags_are_not_the_latest(tmp_path):
    root = make_root(tmp_path, TOOLS)
    r = _run(root, _upstream(tmp_path, tags=(VENDORED_TAG, f"{NEXT_MAJOR_TAG}-rc1", f"{NEXT_MAJOR_TAG}rc2")),
             "--check", "--at-latest")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "vendored is the latest" in r.stdout


def test_a_newer_tag_with_the_same_codes_is_no_content_change(tmp_path):
    """Only iso4217_version, iso4217_updated and source_version move."""
    root = make_root(tmp_path, TOOLS)
    up = _upstream(tmp_path, (NEXT_TAG, {"iso4217.json": _source(NEXT_VERSION, "2027-01-15")}))
    r = _run(root, up, "--check", "--at-latest")
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout == f"latest {NEXT_TAG} (vendored {VENDORED_TAG}): no content change\n"


def test_a_newer_tag_that_adds_a_currency_prints_the_diff(tmp_path):
    root = make_root(tmp_path, TOOLS)
    n = len(committed_snapshot()["active"])
    up = _upstream(tmp_path, (NEXT_TAG, {"iso4217.json": _source(NEXT_VERSION, extra_active=("XQQ",))}))
    r = _run(root, up, "--check", "--at-latest")
    assert r.returncode == 1, r.stdout + r.stderr
    assert r.stdout.splitlines() == [
        f"latest {NEXT_TAG} (vendored {VENDORED_TAG}): content changed",
        f"  active: +XQQ (count {n} -> {n + 1})",
    ]


def test_a_code_removed_from_withdrawn_is_named(tmp_path):
    root = make_root(tmp_path, TOOLS)
    gone = committed_snapshot()["withdrawn"][0]
    n = len(committed_snapshot()["withdrawn"])
    up = _upstream(tmp_path, (NEXT_MINOR_TAG, {"iso4217.json": _source(NEXT_MINOR_VERSION, drop_withdrawn=(gone,))}))
    r = _run(root, up, "--check", "--at-latest")
    assert r.returncode == 1, r.stdout + r.stderr
    assert f"  withdrawn: -{gone} (count {n} -> {n - 1})" in r.stdout.splitlines()
    assert not any(l.startswith("  active:") for l in r.stdout.splitlines())


def test_it_never_writes(tmp_path):
    root = make_root(tmp_path, TOOLS)
    before = {f: (root / "tools" / f).read_bytes() for f in (SNAPSHOT, META)}
    up = _upstream(tmp_path, (NEXT_TAG, {"iso4217.json": _source(NEXT_VERSION, extra_active=("XQQ",))}))
    assert _run(root, up, "--check", "--at-latest").returncode == 1
    assert {f: (root / "tools" / f).read_bytes() for f in (SNAPSHOT, META)} == before
    assert sorted(p.name for p in (root / "tools").iterdir()
                  if p.suffix == ".json") == sorted([SNAPSHOT, META])


def test_no_pin_is_read(tmp_path):
    """Drift is content only: missing pins do not stop it (--at-tag checks them)."""
    root = make_root(tmp_path, TOOLS)
    edit_json(root / "tools" / META, lambda d: (d.pop("source_commit"), d.pop("source_sha256")))
    up = _upstream(tmp_path, (NEXT_TAG, {"iso4217.json": _source(NEXT_VERSION)}))
    r = _run(root, up, "--check", "--at-latest")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "no content change" in r.stdout


def test_an_unreachable_upstream_exits_2(tmp_path):
    root = make_root(tmp_path, TOOLS)
    missing = tmp_path / "no-such-upstream.git"
    r = _run(root, missing, "--check", "--at-latest")
    assert r.returncode == 2, r.stdout + r.stderr
    assert str(missing) in r.stderr


def test_no_stable_tag_exits_2(tmp_path):
    root = make_root(tmp_path, TOOLS)
    up = _upstream(tmp_path, tags=(f"{NEXT_MAJOR_TAG}-rc1",))
    r = _run(root, up, "--check", "--at-latest")
    assert r.returncode == 2, r.stdout + r.stderr
    assert "no stable vX.Y.Z tag" in r.stderr


def test_a_latest_tag_older_than_the_vendored_one_exits_2(tmp_path):
    root = make_root(tmp_path, TOOLS)
    up = _upstream(tmp_path, tags=(OLDER_TAG,))
    r = _run(root, up, "--check", "--at-latest")
    assert r.returncode == 2, r.stdout + r.stderr
    assert f"latest {OLDER_TAG} (vendored {VENDORED_TAG})" in r.stderr


def test_a_latest_tag_without_the_source_file_exits_2(tmp_path):
    root = make_root(tmp_path, TOOLS)
    up = _upstream(tmp_path, (NEXT_TAG, {"README.md": "moved\n"}))
    r = _run(root, up, "--check", "--at-latest")
    assert r.returncode == 2, r.stdout + r.stderr
    assert f"tag {NEXT_TAG} has no iso4217.json" in r.stderr


def test_at_latest_without_check_exits_2(tmp_path):
    root = make_root(tmp_path, TOOLS)
    r = _run(root, _upstream(tmp_path), "--at-latest")
    assert r.returncode == 2
    assert "--at-latest needs --check" in r.stderr


def test_at_latest_excludes_at_tag_and_source(tmp_path):
    root = make_root(tmp_path, TOOLS)
    for extra in (["--at-tag"], ["--source", "x.json"]):
        r = _run(root, tmp_path / "unused.git", "--check", "--at-latest", *extra)
        assert r.returncode == 2 and "not allowed with" in r.stderr


def test_the_tag_listing_is_the_check_upstream_one():
    """One listing of stable tags, imported from check_snapshot_freshness.py."""
    text = (ROOT / "tools" / TOOL).read_text(encoding="utf-8")
    assert "from check_snapshot_freshness import stable_tags" in text
    assert "ls-remote" not in text


def test_version_bound_meta_names_every_key_that_only_names_the_release():
    """The committed meta, minus VERSION_BOUND_META, is release-independent."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("gen", ROOT / "tools" / TOOL)
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    assert gen.VERSION_BOUND_META == ("iso4217_version", "iso4217_updated", "source_version")
    meta = committed_snapshot()["meta"]
    version = meta["iso4217_version"]
    rest = {k: v for k, v in meta.items() if k not in gen.VERSION_BOUND_META}
    assert version not in json.dumps(rest)
    assert meta["iso4217_updated"] not in json.dumps(rest)
