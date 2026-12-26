"""Helpers for the ISO 4217 vendoring tests: a local upstream, a scratch root.

The upstream is a local bare git repository holding an iso4217.json at an
annotated tag, so no test touches the network (the pattern of
tests/test_check_snapshot_upstream.py). The scratch root holds copies of
the tools under test and of the committed snapshot and meta files, so a
test can edit them without touching the repository.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
SNAPSHOT = "iso4217_snapshot.json"
META = "iso4217_snapshot.meta.json"


def _version_tuple(v: str) -> tuple[int, int, int]:
    major, minor, patch = (int(x) for x in v.split("."))
    return major, minor, patch


# The vendored release, read from the committed sibling meta, so that the next
# re-vendor moves these tests with it instead of breaking them on a literal.
VENDORED_META = json.loads((TOOLS / META).read_text(encoding="utf-8"))
VENDORED_VERSION = VENDORED_META["source_version"]
VENDORED_TAG = f"v{VENDORED_VERSION}"
VENDORED_AT = VENDORED_META["vendored_at"]
REVIEW_BY = VENDORED_META["meta"]["review_by"]
_MA, _MI, _PA = _version_tuple(VENDORED_VERSION)
NEXT_VERSION = f"{_MA}.{_MI}.{_PA + 1}"           # a newer release than the vendored one
NEXT_TAG = f"v{NEXT_VERSION}"
NEXT_MINOR_VERSION = f"{_MA}.{_MI + 1}.0"       # a newer minor release
NEXT_MINOR_TAG = f"v{NEXT_MINOR_VERSION}"
NEXT_MAJOR_TAG = f"v{_MA + 1}.0.0"                # its pre-releases are never "latest"
if _PA > 0:                                        # an older release than the vendored one
    OLDER_VERSION = f"{_MA}.{_MI}.{_PA - 1}"
elif _MI > 0:
    OLDER_VERSION = f"{_MA}.{_MI - 1}.99"
else:
    OLDER_VERSION = f"{_MA - 1}.99.99"
OLDER_TAG = f"v{OLDER_VERSION}"


def git(cwd: Path, *args: str) -> str:
    p = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t",
                        "-c", "advice.detachedHead=false", *args],
                       cwd=cwd, check=True, capture_output=True, text=True)
    return p.stdout.strip()


def source_from_snapshot(snapshot: dict, extra_active: tuple[str, ...] = ()) -> str:
    """An iso4217.json from which gen_iso4217_snapshot.py makes SNAPSHOT again.

    The generator keeps only the alpha codes, each active code's
    classification and meta.version/meta.updated, so the committed snapshot
    determines a source that reproduces it. EXTRA_ACTIVE codes are
    `circulating`.
    """
    meta = snapshot["meta"]
    cls = dict(snapshot.get("classification") or {})
    cls.update({c: "circulating" for c in extra_active})
    doc = {
        "meta": {"version": meta["iso4217_version"], "updated": meta["iso4217_updated"]},
        "currencies": {
            "active": [{"code": c, "classification": cls[c]}
                       for c in list(snapshot["active"]) + list(extra_active)],
            "withdrawn": [{"code": c} for c in snapshot["withdrawn"]],
        },
    }
    return json.dumps(doc, indent=2) + "\n"


def committed_snapshot() -> dict:
    return json.loads((TOOLS / SNAPSHOT).read_text(encoding="utf-8"))


def make_upstream(tmp: Path, files: dict[str, str], tags: tuple[str, ...] = (VENDORED_TAG,),
                  name: str = "upstream") -> Path:
    """A bare repository whose single commit holds FILES, tagged with TAGS."""
    work = tmp / f"{name}-work"
    work.mkdir()
    git(work, "init", "-q", "-b", "main")
    for rel, text in files.items():
        (work / rel).write_text(text, encoding="utf-8")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "c")
    for t in tags:
        git(work, "tag", "-a", t, "-m", t)
    bare = tmp / f"{name}.git"
    git(tmp, "clone", "-q", "--bare", str(work), str(bare))
    return bare


def tag_commit(bare: Path, tag: str) -> str:
    return git(bare, "rev-parse", f"refs/tags/{tag}^{{commit}}")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_root(tmp: Path, tools: tuple[str, ...] = ("gen_iso4217_snapshot.py",)) -> Path:
    """A scratch repository root with copies of TOOLS and the vendoring files."""
    root = tmp / "root"
    (root / "tools").mkdir(parents=True)
    (root / "iso3166.json").write_text("{}\n", encoding="utf-8")
    for name in tools + (SNAPSHOT, META):
        shutil.copy2(TOOLS / name, root / "tools" / name)
    return root


def edit_json(path: Path, change) -> None:
    doc = json.loads(path.read_text(encoding="utf-8"))
    change(doc)
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def run_tool(root: Path, tool: str, *args: str, upstream: Path | str | None = None,
             tmpdir: Path | None = None) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "ISO4217_UPSTREAM"}
    if upstream is not None:
        env["ISO4217_UPSTREAM"] = str(upstream)
    if tmpdir is not None:
        tmpdir.mkdir(exist_ok=True)
        env["TMPDIR"] = str(tmpdir)
    return subprocess.run([sys.executable, str(root / "tools" / tool), *args],
                          capture_output=True, text=True, env=env, cwd=root)


def pin(root: Path, commit: str, sha256: str) -> None:
    """Set source_commit and source_sha256 in the scratch root's meta file."""
    edit_json(root / "tools" / META,
              lambda d: d.update(source_commit=commit, source_sha256=sha256))


def move_tag(bare: Path, tag: str, tmp: Path) -> str:
    """Re-point TAG of BARE at a new commit with the same files; return it."""
    work = tmp / "mover"
    git(tmp, "clone", "-q", str(bare), str(work))
    git(work, "commit", "-q", "--allow-empty", "-m", "moved")
    git(work, "tag", "-f", "-a", tag, "-m", "moved")
    git(work, "push", "-q", "--force", "origin", f"refs/tags/{tag}")
    return tag_commit(bare, tag)
