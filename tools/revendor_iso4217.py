#!/usr/bin/env python3
"""
tools/revendor_iso4217.py

Vendor a release of slimissa/iso4217: fetch iso4217.json at a tag,
regenerate tools/iso4217_snapshot.json and rewrite its sibling
tools/iso4217_snapshot.meta.json.

    python3 tools/revendor_iso4217.py --tag v1.9.8
    python3 tools/revendor_iso4217.py --tag v1.9.8 --today 2027-01-15

The fetch is the one tools/gen_iso4217_snapshot.py --check --at-tag uses: a
shallow clone of the tag from https://github.com/<source_repo>.git, or from
$ISO4217_UPSTREAM when set. source_repo is read from the meta file. Exit 2,
and nothing written, when the upstream cannot be reached, the tag is
missing, the tag has no iso4217.json, or the file's own meta.version is not
the tag's version.

What it writes:

  tools/iso4217_snapshot.json       regenerated from the fetched file; its
                                    embedded meta.review_by is set as below
  tools/iso4217_snapshot.meta.json  source_version (top level and "meta"),
                                    vendored_at (top level and "meta"; the
                                    --today date, default today),
                                    vendored_from (the blob URL of the tag),
                                    source_commit (the commit the tag peels
                                    to), source_sha256 (sha256 of the
                                    fetched file), snapshot_sha256
                                    (sha256 of the snapshot as written),
                                    meta.review_by

review_by = vendored_at + 1 period of the existing refresh_cadence
(tools/cadence.py), written to the sibling's "meta" and to the snapshot's
embedded meta, which tests/test_snapshot_meta.py requires to agree.

It prints what changed and what to review. It never stages and never
commits: the maintainer reviews the diff and commits it. vendored_at is
documented as the author date of the commit that changes the snapshot, so
pass --today with the date of that commit when it is not today.

Exit codes:
    0  wrote both files (or found them already identical)
    2  usage error, or the fetch failed (nothing written)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_iso4217_snapshot as gen  # noqa: E402  (exits 2 outside a checkout)
from cadence import review_by  # noqa: E402

TAG_RE = re.compile(r"^v(\d+\.\d+\.\d+)$")
FatalError = gen.FatalError


def _load(path: Path) -> dict[str, Any]:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise FatalError(f"{path}: cannot read: {exc}") from exc
    if not isinstance(doc, dict) or not isinstance(doc.get("meta"), dict):
        raise FatalError(f"{path}: no meta object")
    return doc


def _dump(doc: dict[str, Any]) -> str:
    """The sibling meta file's layout: two-space indent, key order kept."""
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def _set_top(doc: dict[str, Any], key: str, value: Any, after: str) -> dict[str, Any]:
    """Set KEY at the top level; a new key goes right after AFTER."""
    if key in doc:
        doc[key] = value
        return doc
    out: dict[str, Any] = {}
    for k, v in doc.items():
        out[k] = v
        if k == after:
            out[key] = value
    if key not in out:
        out[key] = value
    return out


def new_meta(old: dict[str, Any], *, version: str, today: str, repo: str, tag: str,
             commit: str, sha256: str, review: str,
             snapshot_sha256: str) -> dict[str, Any]:
    doc = json.loads(json.dumps(old))  # a copy, key order kept
    doc = _set_top(doc, "source_version", version, after="source")
    doc = _set_top(doc, "vendored_at", today, after="source_version")
    doc = _set_top(doc, "vendored_from", f"https://github.com/{repo}/blob/{tag}/iso4217.json",
                   after="vendored_at")
    doc = _set_top(doc, "source_commit", commit, after="vendored_from")
    doc = _set_top(doc, "source_sha256", sha256, after="source_commit")
    doc = _set_top(doc, "snapshot_sha256", snapshot_sha256, after="source_sha256")
    meta = doc["meta"]
    meta["source_version"] = version
    meta["vendored_at"] = today
    meta["review_by"] = review
    return doc


def _codes_diff(label: str, old: list[str], new: list[str]) -> list[str]:
    added, removed = sorted(set(new) - set(old)), sorted(set(old) - set(new))
    out = []
    if added:
        out.append(f"    +{len(added)} {label}: {', '.join(added)}")
    if removed:
        out.append(f"    -{len(removed)} {label}: {', '.join(removed)}")
    return out


def _meta_diff(old: dict[str, Any], new: dict[str, Any], prefix: str = "") -> list[str]:
    out = []
    for k in new:
        if k == "$comment":
            continue
        if isinstance(new[k], dict) and isinstance(old.get(k), dict):
            out += _meta_diff(old[k], new[k], prefix=f"{k}.")
        elif old.get(k) != new[k]:
            out.append(f"    {prefix}{k}: {old.get(k)!r} -> {new[k]!r}")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Vendor slimissa/iso4217 at a tag.")
    ap.add_argument("--tag", required=True, help="The release tag to vendor, vX.Y.Z.")
    ap.add_argument("--today", metavar="YYYY-MM-DD",
                    help="vendored_at (default: today); the review_by base date.")
    args = ap.parse_args(argv)

    m = TAG_RE.match(args.tag)
    if not m:
        ap.error(f"--tag must be vX.Y.Z, got {args.tag!r}")
    version = m.group(1)
    try:
        today = date.fromisoformat(args.today).isoformat() if args.today else date.today().isoformat()
    except ValueError:
        ap.error(f"--today must be YYYY-MM-DD, got {args.today!r}")

    old_meta_doc = _load(gen.META)
    old_snapshot = _load(gen.OUTPUT)
    repo = old_meta_doc["meta"].get("source_repo")
    if not isinstance(repo, str) or not repo:
        raise FatalError(f"{gen.META}: meta.source_repo is missing")
    cadence = old_meta_doc["meta"].get("refresh_cadence")
    try:
        review = review_by(today, cadence)
    except ValueError as exc:
        raise FatalError(f"{gen.META}: {exc}") from exc

    url = gen.upstream_url(repo)
    with gen.fetched_source(url, args.tag) as (source, commit):
        sha256 = gen.file_sha256(source)
        snapshot = gen.build_snapshot(source)
    if snapshot["meta"]["iso4217_version"] != version:
        raise FatalError(f"iso4217.json at {args.tag} says meta.version "
                         f"{snapshot['meta']['iso4217_version']!r}, not {version!r} ({url})")
    snapshot["meta"]["review_by"] = review
    snapshot["meta"]["refresh_cadence"] = cadence

    snapshot_text = gen.render(snapshot)
    meta_doc = new_meta(old_meta_doc, version=version, today=today, repo=repo, tag=args.tag,
                        commit=commit, sha256=sha256, review=review,
                        snapshot_sha256=hashlib.sha256(snapshot_text.encode("utf-8")).hexdigest())

    old_snapshot_text = gen.OUTPUT.read_text(encoding="utf-8")
    old_meta_text = gen.META.read_text(encoding="utf-8")
    meta_text = _dump(meta_doc)
    gen.OUTPUT.write_text(snapshot_text, encoding="utf-8")
    gen.META.write_text(meta_text, encoding="utf-8")

    rel = lambda p: p.relative_to(gen.PROJECT_ROOT)  # noqa: E731
    print(f"revendored {repo} at {args.tag} (commit {commit}) from {url}")
    print(f"  {rel(gen.OUTPUT)}: " + ("unchanged" if snapshot_text == old_snapshot_text else "CHANGED"))
    changes = (_codes_diff("active", old_snapshot.get("active", []), snapshot["active"])
               + _codes_diff("withdrawn", old_snapshot.get("withdrawn", []), snapshot["withdrawn"])
               + _meta_diff(old_snapshot["meta"], snapshot["meta"], prefix="meta."))
    print("\n".join(changes) if changes else "    no code or meta change")
    print(f"  {rel(gen.META)}: " + ("unchanged" if meta_text == old_meta_text else "CHANGED"))
    changes = _meta_diff(old_meta_doc, meta_doc)
    print("\n".join(changes) if changes else "    no change")
    print("""
Review before committing (this tool stages and commits nothing):
  1. git diff -- tools/iso4217_snapshot.json tools/iso4217_snapshot.meta.json
  2. every added or removed code: does iso3166.json's currency_codes use it?
     python3 tools/validate.py iso3166.json --strict-count --strict-independent --require-schema
  3. python3 tools/gen_iso4217_snapshot.py --check --at-tag   (the release gate's check)
  4. the test suite; tests/test_snapshot_meta.py pins vendored_at and review_by
  5. vendored_at is the author date of the commit that changes the snapshot:
     commit on that date, or re-run with --today
  6. a CHANGELOG [Unreleased] entry naming the new ISO 4217 version""")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except FatalError as exc:
        sys.exit(exc.code)
