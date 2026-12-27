#!/usr/bin/env python3
"""
tools/gen_iso4217_snapshot.py

Generate tools/iso4217_snapshot.json from an ISO 4217 registry file.

The snapshot is a minimal, committed extract of the ISO 4217 registry:
the alpha currency codes, and for each active code its classification, so
that this repository can validate currency_codes references without a
runtime dependency on the sibling registry.

`classification` maps every active code to the source entry's
`classification` (CLASSIFICATIONS, the enum of slimissa/iso4217's schema
2.0.0). tools/validate.py layer 4 accepts a currency_codes value only when
it is `circulating` there; tools/check_iso4217_snapshot.py checks that the
map covers exactly the active codes with known values. A source active entry
without a classification, or with a value outside CLASSIFICATIONS, is an
error (exit 2): the snapshot is not written, so the guarantee cannot be
lost silently.

Refresh procedure, on every ISO 4217 release: tools/revendor_iso4217.py

    python3 tools/revendor_iso4217.py --tag vX.Y.Z [--today YYYY-MM-DD]
    # review the diff it summarises, then stage and commit both files
    git add tools/iso4217_snapshot.json tools/iso4217_snapshot.meta.json

It fetches iso4217.json at the tag (the --at-tag fetch below), writes the
snapshot with this tool's build_snapshot, and rewrites the sibling meta
file: source_version, vendored_at, vendored_from, source_commit,
source_sha256 and review_by. --source PATH still writes the snapshot alone
from a local file, for a manual or offline run.

Checking the committed snapshot against its source (the release gate):

    python3 tools/gen_iso4217_snapshot.py --check --at-tag

--at-tag reads source_repo and source_version from the sibling
tools/iso4217_snapshot.meta.json, shallow-clones the tag v<source_version>
of https://github.com/<source_repo>.git into a temporary directory, reads
iso4217.json from it and runs the same comparison as --check --source.
Before comparing, it checks the pins of the meta file's top level: the tag
must peel to source_commit (else exit 1, "tag vX.Y.Z moved") and the
file's sha256 must equal source_sha256 (else exit 1). A moved tag and a
hand-edited source file therefore fail, even when the codes still match.
The environment variable ISO4217_UPSTREAM replaces that URL (a path or a
URL; the tests point it at a local bare repository). An upstream that
cannot be reached, a missing tag and a tag without iso4217.json exit 2 with
a message naming the URL and the tag: never a pass, never a warning.

The generator preserves meta.review_by and meta.refresh_cadence from
the existing snapshot. Set review_by manually once if it is null; the
tool preserves the value on every subsequent run.

The vendoring metadata (Sentinel CC-2) lives in the sibling
tools/iso4217_snapshot.meta.json, which this tool reads but does not
write; tools/revendor_iso4217.py writes it, with review_by =
vendored_at + 1 refresh_cadence period (tools/cadence.py) there and in
the embedded meta. tests/test_snapshot_meta.py checks that they agree.

Content drift at the latest upstream release (advisory, scheduled):

    python3 tools/gen_iso4217_snapshot.py --check --at-latest

--at-latest lists the stable vX.Y.Z tags of source_repo (the listing of
check_snapshot_freshness.py --check-upstream, through the same URL as
--at-tag, so ISO4217_UPSTREAM applies), fetches iso4217.json at the
highest one, builds a snapshot from it and compares it with the committed
snapshot, ignoring the meta keys that only name the source release
(VERSION_BOUND_META). It verifies no pin and never writes. "no content
change" means a revendoring would only move the version; otherwise it
prints, per list, the codes added and removed and the count change. It is
not part of the release gate; .github/workflows/scheduled-checks.yml runs
it (Rule 35).

Usage:
    python3 tools/gen_iso4217_snapshot.py --source PATH
    python3 tools/gen_iso4217_snapshot.py --check --source PATH
    python3 tools/gen_iso4217_snapshot.py --check --at-tag
    python3 tools/gen_iso4217_snapshot.py --check --at-latest

Exit codes:
    0  Success (wrote or --check matched)
    1  --check found a stale snapshot; --at-tag: the tag moved off
       source_commit, or the file's sha256 is not source_sha256
    2  Usage error (bad source, unreadable; --at-tag: upstream unreachable,
       tag missing, no iso4217.json at the tag, source_commit or
       source_sha256 missing or malformed in the meta file)

--check --at-latest:
    0  the latest tag is the vendored one ("vendored is the latest"), or
       its content equals the committed snapshot ("no content change")
    1  the content at the latest tag differs (the diff is printed)
    2  upstream unreachable, no stable tag, the latest tag older than the
       vendored one, no iso4217.json at the latest tag; --at-latest
       without --check
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterator


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if not (PROJECT_ROOT / "iso3166.json").is_file():
    print(
        f"error: {PROJECT_ROOT / 'iso3166.json'} not found; "
        "this tool must run from a repository checkout.",
        file=sys.stderr,
    )
    sys.exit(2)


OUTPUT = PROJECT_ROOT / "tools/iso4217_snapshot.json"
META = PROJECT_ROOT / "tools/iso4217_snapshot.meta.json"
SOURCE_FILE = "iso4217.json"
UPSTREAM_ENV = "ISO4217_UPSTREAM"
GIT_TIMEOUT = 300

# Only 3-letter alphabetic codes are currencies. ISO 4217's
# active array contains synthetic identifiers (MXN_OLD, and
# similar) that document historical distinctions but are not
# currencies. The snapshot answers "could this be a currency
# code?", so it keeps only real codes.
CODE_RE = re.compile(r"^[A-Z]{3}$")


# slimissa/iso4217 schema 2.0.0, definitions.activeCurrency.properties.classification.
CLASSIFICATIONS = ("circulating", "fund", "settlement", "indexation", "precious_metal",
                   "supranational_unit", "bond_market_unit", "testing", "no_currency")


class FatalError(SystemExit):
    def __init__(self, message: str, code: int = 2) -> None:
        print(f"error: {message}", file=sys.stderr)
        super().__init__(code)


COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def pin_problems(doc: Any) -> list[str]:
    """What is wrong with source_commit and source_sha256 at the top level."""
    if not isinstance(doc, dict):
        return ["the meta file is not a JSON object"]
    out = []
    for key, pattern, what in (("source_commit", COMMIT_RE, "40 lowercase hex"),
                               ("source_sha256", SHA256_RE, "64 lowercase hex")):
        value = doc.get(key)
        if value is None:
            out.append(f"{key} is missing at the top level")
        elif not isinstance(value, str) or not pattern.match(value):
            out.append(f"{key} {value!r} is not {what}")
    return out


def read_source_ref(meta_path: Path = META) -> tuple[dict[str, Any], str, str]:
    """(the parsed meta file, source_repo, source_version); no pin is read.

    source_repo lives in the file's "meta" object (Sentinel CC-2);
    source_version is at the top level and in "meta" (they agree,
    tests/test_snapshot_meta.py rule d).
    """
    try:
        doc = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise FatalError(f"{meta_path}: cannot read: {exc}") from exc
    meta = doc.get("meta") if isinstance(doc, dict) else None
    if not isinstance(meta, dict):
        raise FatalError(f"{meta_path}: no meta object")
    repo = meta.get("source_repo")
    version = doc.get("source_version") or meta.get("source_version")
    if not isinstance(repo, str) or not repo:
        raise FatalError(f"{meta_path}: meta.source_repo is missing")
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise FatalError(f"{meta_path}: source_version {version!r} is not X.Y.Z")
    return doc, repo, version


def read_vendoring(meta_path: Path = META) -> dict[str, Any]:
    """source_repo, source_version, source_commit and source_sha256.

    source_commit and source_sha256 are at the top level only.
    """
    doc, repo, version = read_source_ref(meta_path)
    problems = pin_problems(doc)
    if problems:
        raise FatalError(f"{meta_path}: " + "; ".join(problems))
    return {"repo": repo, "version": version,
            "commit": doc["source_commit"], "sha256": doc["source_sha256"]}


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def upstream_url(repo: str) -> str:
    """The clone URL of REPO (owner/name), or $ISO4217_UPSTREAM when set."""
    override = os.environ.get(UPSTREAM_ENV)
    if override:
        return override
    return f"https://github.com/{repo}.git"


def _git(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["git", "-c", "advice.detachedHead=false", *args],
                              cwd=cwd, capture_output=True, text=True,
                              timeout=GIT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return subprocess.CompletedProcess(args, 128, "", str(exc))


def _last_line(text: str) -> str:
    lines = [l for l in text.strip().splitlines() if l.strip()]
    return lines[-1] if lines else "no output"


@contextlib.contextmanager
def fetched_source(url: str, tag: str) -> Iterator[tuple[Path, str]]:
    """Shallow-clone TAG of URL into a temporary directory.

    Yields (path to iso4217.json, commit the tag peels to); the directory
    is removed on exit. Exit 2 when the upstream cannot be reached, the tag
    does not exist or the tag has no iso4217.json.
    """
    with tempfile.TemporaryDirectory(prefix="iso4217-at-tag.") as tmp:
        dest = Path(tmp) / "src"
        r = _git("clone", "--quiet", "--depth", "1", "--branch", tag, url, str(dest))
        if r.returncode != 0:
            raise FatalError(f"cannot fetch tag {tag} from {url}: {_last_line(r.stderr)}")
        # --branch also accepts a branch name: insist on a tag.
        r = _git("rev-parse", "-q", "--verify", f"refs/tags/{tag}^{{commit}}", cwd=dest)
        if r.returncode != 0:
            raise FatalError(f"{url}: {tag} is not a tag")
        commit = r.stdout.strip()
        source = dest / SOURCE_FILE
        if not source.is_file():
            raise FatalError(f"{url}: tag {tag} has no {SOURCE_FILE}")
        yield source, commit


def _read_existing_meta() -> tuple[str | None, str | None]:
    """Read review_by and refresh_cadence from the committed snapshot.

    Returns (None, None) if the file doesn't exist or is malformed.
    The preservation is best-effort — a corrupted snapshot should not
    stop a refresh.
    """
    if not OUTPUT.exists():
        return None, None
    try:
        existing = json.loads(OUTPUT.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None, None
    meta = existing.get("meta", {})
    if not isinstance(meta, dict):
        return None, None
    return meta.get("review_by"), meta.get("refresh_cadence")


def _extract_classification(source: dict[str, Any], active: list[str]) -> dict[str, str]:
    """{code: classification} for every ACTIVE code, from the source's active entries."""
    currencies = source.get("currencies", {})
    entries = currencies.get("active", []) if isinstance(currencies, dict) else [
        e for e in (currencies if isinstance(currencies, list) else [])
        if e.get("status") != "withdrawn"]
    found: dict[str, str] = {}
    for entry in entries:
        code = entry.get("code") or entry.get("alpha_3")
        if code in active:
            found[code] = entry.get("classification")
    missing = sorted(c for c in active if not found.get(c))
    if missing:
        raise FatalError(f"active codes without a classification in the source: "
                         f"{', '.join(missing)}")
    bad = sorted(f"{c} ({v!r})" for c, v in found.items() if v not in CLASSIFICATIONS)
    if bad:
        raise FatalError(f"classification outside {list(CLASSIFICATIONS)}: {', '.join(bad)}")
    return {c: found[c] for c in active}


def _extract_codes(source: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Return (active_codes, withdrawn_codes) from a parsed source.

    Handles both shapes the ISO 4217 registry has used:
      - currencies: { active: [...], withdrawn: [...] }
      - currencies: [ { code, status }, ... ]
    """
    currencies = source.get("currencies", {})
    active: list[str] = []
    withdrawn: list[str] = []

    if isinstance(currencies, dict):
        for entry in currencies.get("active", []):
            code = entry.get("code") or entry.get("alpha_3")
            if code:
                active.append(code)
        for entry in currencies.get("withdrawn", []):
            code = entry.get("code") or entry.get("alpha_3")
            if code:
                withdrawn.append(code)
    elif isinstance(currencies, list):
        for entry in currencies:
            code = entry.get("code") or entry.get("alpha_3")
            if not code:
                continue
            if entry.get("status") == "withdrawn":
                withdrawn.append(code)
            else:
                active.append(code)

    active = sorted({c for c in active if CODE_RE.match(c)})
    withdrawn = sorted({c for c in withdrawn if CODE_RE.match(c)})
    return active, withdrawn


def build_snapshot(source_path: Path) -> dict[str, Any]:
    if not source_path.exists():
        raise FatalError(f"source not found: {source_path}")
    try:
        source = json.loads(source_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise FatalError(f"{source_path}: invalid JSON: {exc}") from exc

    source_meta = source.get("meta", {})
    active, withdrawn = _extract_codes(source)

    if not active:
        raise FatalError(
            f"{source_path}: no active currency codes found. "
            f"Check the file's shape."
        )

    classification = _extract_classification(source, active)
    review_by, refresh_cadence = _read_existing_meta()

    return {
        "_comment": (
            "Minimal extract of the ISO 4217 registry: alpha currency "
            "codes, and the classification of each active code. Used by "
            "tools/validate.py to check that any currency_codes reference "
            "resolves to a circulating code. Regenerate with "
            "tools/revendor_iso4217.py on every ISO 4217 release."
        ),
        "meta": {
            # No `generated` field: --check compares the whole file, so a
            # date stamped at generation time would make it fail the day
            # after. `iso4217_version` and `iso4217_updated`, copied from
            # the source registry, are the freshness signals.
            "source": "slimissa/iso4217",
            # source_repo and source_version are the pair that
            # check_snapshot_freshness.py --check-upstream reads;
            # source_version equals iso4217_version.
            "source_repo": "slimissa/iso4217",
            "source_version": str(source_meta.get("version", "")),
            "iso4217_version": str(source_meta.get("version", "")),
            "iso4217_updated": str(source_meta.get("updated", "")),
            "count_active": len(active),
            "count_withdrawn": len(withdrawn),
            "review_by": review_by,
            "refresh_cadence": refresh_cadence or "quarterly",
        },
        "active": active,
        "classification": classification,
        "withdrawn": withdrawn,
    }


def render(doc: dict[str, Any]) -> str:
    return json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


# Meta keys that only name the source release. A newer tag changes them
# even when no code moved, so --at-latest leaves them out of the comparison.
VERSION_BOUND_META = ("iso4217_version", "iso4217_updated", "source_version")


def content_diff(committed: dict[str, Any], latest: dict[str, Any]) -> list[str]:
    """Lines describing how LATEST differs from COMMITTED, version keys aside.

    Empty when the two carry the same content.
    """
    lines: list[str] = []
    for key in ("active", "withdrawn"):
        old, new = set(committed.get(key) or ()), set(latest.get(key) or ())
        added, removed = sorted(new - old), sorted(old - new)
        if added or removed or len(old) != len(new):
            parts = [f"+{c}" for c in added] + [f"-{c}" for c in removed]
            lines.append(f"  {key}: {' '.join(parts) or 'same codes'} "
                         f"(count {len(old)} -> {len(new)})")
    old_meta = dict(committed.get("meta") or {})
    new_meta = dict(latest.get("meta") or {})
    for key in sorted(set(old_meta) | set(new_meta)):
        if key in VERSION_BOUND_META or key in ("count_active", "count_withdrawn"):
            continue
        if old_meta.get(key) != new_meta.get(key):
            lines.append(f"  meta.{key}: {old_meta.get(key)!r} -> {new_meta.get(key)!r}")
    old_cls, new_cls = committed.get("classification") or {}, latest.get("classification") or {}
    changed = sorted(c for c in set(old_cls) & set(new_cls) if old_cls[c] != new_cls[c])
    if changed:
        lines.append("  classification: " + ", ".join(
            f"{c} {old_cls[c]} -> {new_cls[c]}" for c in changed))
    for key in sorted(set(committed) | set(latest)):
        if key in ("active", "withdrawn", "meta", "classification"):
            continue
        if committed.get(key) != latest.get(key):
            lines.append(f"  {key}: differs")
    return lines


def check_at_latest() -> int:
    """--check --at-latest: compare the committed snapshot with the latest tag."""
    from check_snapshot_freshness import stable_tags  # the --check-upstream listing

    _, repo, version = read_source_ref()
    url = upstream_url(repo)
    try:
        tags = stable_tags(url, timeout=GIT_TIMEOUT)
    except OSError as exc:
        raise FatalError(f"cannot list the tags of {url}: {exc}") from exc
    if not tags:
        raise FatalError(f"{url}: no stable vX.Y.Z tag")
    latest = "v" + ".".join(str(n) for n in tags[-1])
    vendored = f"v{version}"
    head = f"latest {latest} (vendored {vendored})"
    if tags[-1] == tuple(int(n) for n in version.split(".")):
        print(f"{head}: vendored is the latest")
        return 0
    if tags[-1] < tuple(int(n) for n in version.split(".")):
        raise FatalError(f"{head}: the vendored tag is newer than every stable tag of {url}")
    try:
        committed = json.loads(OUTPUT.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise FatalError(f"{OUTPUT}: cannot read: {exc}") from exc
    with fetched_source(url, latest) as (source, _commit):
        doc = build_snapshot(source)
    lines = content_diff(committed, doc)
    if not lines:
        print(f"{head}: no content change")
        return 0
    print(f"{head}: content changed")
    for line in lines:
        print(line)
    return 1


def main() -> int:
    ap = argparse.ArgumentParser()
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--source", type=Path,
                     help="Path to a checked-out iso4217.json.")
    src.add_argument("--at-tag", action="store_true",
                     help="With --check: fetch iso4217.json at the tag the sibling "
                          "meta file names (v<source_version> of source_repo; "
                          f"${UPSTREAM_ENV} overrides the URL).")
    src.add_argument("--at-latest", action="store_true",
                     help="With --check: compare the content of iso4217.json at the "
                          "highest stable tag of source_repo with the committed "
                          "snapshot, version keys aside. Advisory; never writes.")
    ap.add_argument("--check", action="store_true",
                    help="Verify the committed snapshot is current.")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    if args.at_tag and not args.check:
        ap.error("--at-tag needs --check; tools/revendor_iso4217.py writes a new vendoring")
    if args.at_latest and not args.check:
        ap.error("--at-latest needs --check; it reports drift and never writes")
    if args.at_latest:
        return check_at_latest()

    if args.at_tag:
        vend = read_vendoring()
        url, tag = upstream_url(vend["repo"]), f"v{vend['version']}"
        with fetched_source(url, tag) as (source, commit):
            if commit != vend["commit"]:
                raise FatalError(f"tag {tag} moved: expected {vend['commit']}, got {commit} "
                                 f"({url})", code=1)
            got = file_sha256(source)
            if got != vend["sha256"]:
                raise FatalError(f"{SOURCE_FILE} at {tag} has sha256 {got}, expected "
                                 f"{vend['sha256']} (source_sha256; {url})", code=1)
            doc = build_snapshot(source)
        if not args.quiet:
            print(f"  source: {url} at {tag}")
    else:
        doc = build_snapshot(args.source)
    text = render(doc)

    if args.check:
        if OUTPUT.exists() and OUTPUT.read_text(encoding="utf-8") == text:
            if not args.quiet:
                print(f"  {OUTPUT}: OK")
            return 0
        print(f"  {OUTPUT}: STALE", file=sys.stderr)
        return 1

    OUTPUT.write_text(text, encoding="utf-8")
    if not args.quiet:
        print(f"  wrote {OUTPUT}: "
              f"{doc['meta']['count_active']} active, "
              f"{doc['meta']['count_withdrawn']} withdrawn")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except FatalError as exc:
        sys.exit(exc.code)