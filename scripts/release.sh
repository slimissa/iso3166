#!/usr/bin/env bash
#
# scripts/release.sh — deterministic release for the ISO 3166 registry.
#
# Usage:  scripts/release.sh <version> [--dry-run | --force]
#
# Verifies preconditions, bumps the version sites, regenerates
# artifacts, runs the gate, commits, pushes, waits for CI to complete
# green, tags, creates the GitHub release, and writes the verification
# report.
#
# --force: resume from a post-commit state. When VERSION already
#   equals the target (because a previous run committed the release
#   but did not reach the tag, e.g. CI failed after the commit), the
#   script normally refuses with "VERSION already reads X; nothing to
#   do". With --force, it skips the bump, commit, and push steps
#   (they have already happened), verifies a 'chore: release vX.Y.Z'
#   commit exists in history and HEAD is on origin/main, runs the
#   gate, then tags, creates the release, and writes the verification
#   report. The gate and the CI check are NOT bypassed. --force and
#   --dry-run are mutually exclusive.
#
# Requires: bash 4+, git, gh, python3 (this repository's .venv; preflight
# checks it), cargo, GNU coreutils. The
# working tree must be clean and on main.
#
# Platform: Linux-only. Tested on Ubuntu 22.04. Uses GNU grep -P,
# find -exec basename, and other GNU-only constructs. macOS/BSD
# compatibility is not verified. If you need to cut a release from
# macOS, run scripts/release.sh inside a Linux container (Docker:
# ubuntu:22.04 with bash, git, gh, python3, cargo installed).
#
# Exits 0 on success, non-zero on the first failure. The output names
# the step that failed and the command to diagnose.

set -euo pipefail

# --- arguments ---------------------------------------------------------

if [ $# -lt 1 ] || [ $# -gt 3 ]; then
    echo "usage: $0 <version> [--dry-run | --force]" >&2
    exit 2
fi

VERSION="$1"
DRY_RUN=0
FORCE=0
shift
while [ $# -gt 0 ]; do
    case "$1" in
        --dry-run) DRY_RUN=1; shift ;;
        --force)   FORCE=1;   shift ;;
        *)
            echo "error: unknown flag: $1 (expected --dry-run or --force)" >&2
            exit 2
            ;;
    esac
done

if [ "$DRY_RUN" = "1" ] && [ "$FORCE" = "1" ]; then
    echo "error: --dry-run and --force are mutually exclusive" >&2
    exit 2
fi

if ! [[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "error: version must be X.Y.Z (got: $VERSION)" >&2
    exit 2
fi

# --- constants ---------------------------------------------------------

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

POLLED_WORKFLOWS=(
    "validate.yml"
    "attest-release.yml"
)
# BEGIN run-temp
# Every run gets its own temporary directory. A fixed path let a nested
# release.sh (tests/test_release_force.sh runs one inside the gate) truncate
# the outer run's record: the v1.12.3 report lists 11 commands, not 38. An
# inherited GATE_REC or GATE_LOG is ignored on purpose, so a nested run
# never shares a file with the run that started it.
unset GATE_REC GATE_LOG
RELEASE_TMP="$(mktemp -d "${TMPDIR:-/tmp}/iso3166-release.XXXXXX")"
# Every command of the artifact freshness checks and of the gate is recorded
# here as "<exit code><TAB><command>"; step 7 writes it into the report.
GATE_REC="$RELEASE_TMP/gate.rec"
TAG_MESSAGE_FILE="$RELEASE_TMP/tag-message.txt"
RECORDED_TAG="$RELEASE_TMP/recorded-tag.txt"
RELNOTES="$RELEASE_TMP/release-notes.txt"
# A dry run leaves nothing behind. A real run keeps the directory: it holds
# the gate log the verification report points at.
trap '[ "${DRY_RUN:-0}" = "1" ] && rm -rf "$RELEASE_TMP"; true' EXIT
# END run-temp
CI_POLL_INTERVAL=20
CI_POLL_MAX=90     # 30 minutes max
CI_START_TIMEOUT=180  # die if no CI run appears within this many seconds


check_workflows_covered() {
    local actual
    actual="$(find .github/workflows -maxdepth 1 \( -name '*.yml' -o -name '*.yaml' \) \
        -exec basename {} \; 2>/dev/null \
        | grep -v -E '^(monitor|fetch|refresh|update|schedule)' || true)"
    if [ -z "$actual" ]; then
        return
    fi
    while read -r wf; do
        [ -z "$wf" ] && continue
        local found=0
        for d in "${POLLED_WORKFLOWS[@]}"; do
            if [ "$wf" = "$d" ]; then
                found=1
                break
            fi
        done
        if [ "$found" -eq 0 ]; then
            die "workflow $wf is not in POLLED_WORKFLOWS; add it to the array"
        fi
    done <<< "$actual"
}

# Detect template variables that were renamed but not updated
# everywhere. A heredoc referencing an undefined variable only
# fails at expansion time, not parse time. See RELEASE_PATTERN.md
# operator hygiene.
check_no_orphan_variables() {
    local orphans
    orphans="$(grep -nE '\$\{[A-Z_]+\}|\$[A-Z_]{3,}' scripts/release.sh \
        | grep -vE '^[0-9]+:\s*#' \
        | grep -oE '\$\{?[A-Z_]+' \
        | sort -u \
        | while read -r v; do
            v="${v#\$}"
            v="${v#\{}"
            # A variable is defined if it appears as assignment anywhere.
            if ! grep -qE "(^|\s)${v}=" scripts/release.sh; then
                echo "$v"
            fi
        done || true)"

    if [ -n "$orphans" ]; then
        echo "orphan variables (defined nowhere, expanded somewhere):" >&2
        echo "$orphans" | sed 's/^/  /' >&2
        die "release script references undefined variables"
    fi
}

# --- helpers -----------------------------------------------------------

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
step() { printf '\n=== %s ===\n' "$*"; }

run() {
    if [ "$DRY_RUN" = "1" ]; then
        printf '[dry-run] %s\n' "$*"
    else
        "$@"
    fi
}

# gate CMD...: print a step label, run CMD, record its exit code, return it.
# Inside the gate subshell a non-zero return stops the gate (set -e).
gate() {
    local rc=0
    printf '=== gate: %s\n' "$*"
    "$@" || rc=$?
    printf '%s\t%s\n' "$rc" "$*" >> "$GATE_REC"
    printf '=== exit: %s\n' "$rc"
    return "$rc"
}

# BEGIN artifact-freshness
# Committed artifacts must equal what the tree generates. The order is the
# point: check first (committed against the tree), regenerate second, diff
# against HEAD third. A --check run AFTER regeneration compares a file with
# itself and can never fail, so the gate holds no such line.
#
# This runs at HEAD before the version bump (normal mode), or at the release
# commit (--force). After the bump the artifacts differ from HEAD by design;
# tools/check_release_diff.py in the gate takes over there.
#
# countries_by_region.parquet is not in the byte diff: its --check compares
# tables, not bytes (the bytes vary with the pandas version, which pandas
# records in the footer; constraints.txt pins pandas and pyarrow), and stage 1
# has already run that comparison.
#
# datapackage.json and tableschema.json are checked in stage 1 only, like
# registry_release.json: the descriptor carries the sha256 of
# countries_by_region.parquet, whose bytes vary, so regenerating it here
# would differ from HEAD on a machine with another pandas. Release step 2
# regenerates it after the aggregate, so the release commit is consistent.
#
# A check that could not run is not a finding (v1.14.5). Every --check here
# exits 1 when the committed file differs and 2 when it could not compare
# (a usage, read or dependency error). Only exit 1 means "stale"; any other
# non-zero exit is reported as TOOL ERROR and stops the run with that. On
# 2026-12-08 a run without pyarrow reported "committed artifact is stale".
FRESHNESS_ARTIFACTS=(
    'iso3166*.sql' 'iso3166*.csv' 'iso3166*.tsv'
    iso3166.parquet
    wrappers/go/iso3166.json wrappers/javascript/iso3166.json
    wrappers/python/iso3166/iso3166.json wrappers/rust/iso3166.json
    tests/cross_language_consistency.json docs/WITHDRAWN.md
    club_memberships.csv
)
artifact_freshness() {
    local mode="${1:-full}" cmd out gen rc
    echo "  [1/3] --check: committed artifacts against the tree"
    for cmd in \
        "python3 tools/export_sql.py --check" \
        "python3 tools/export_csv.py --check" \
        "python3 tools/export_parquet.py --check" \
        "python3 tools/export_aggregated.py --check" \
        "python3 tools/sync_wrappers.py --check" \
        "python3 tools/gen_consistency_fixture.py --check" \
        "python3 tools/gen_withdrawn_doc.py --check" \
        "python3 tools/gen_club_memberships.py --check" \
        "python3 tools/gen_datapackage.py --check"
    do
        rc=0
        out=$($cmd 2>&1) || rc=$?
        printf '%s\t%s\n' "$rc" "$cmd" >> "$GATE_REC"
        if [ "$rc" -eq 1 ]; then
            echo "FRESHNESS FAIL: $cmd"
            printf '%s\n' "$out" | tail -8
            die "committed artifact is stale ($cmd); regenerate, commit, push and wait for CI, then re-run"
        elif [ "$rc" -ne 0 ]; then
            echo "TOOL ERROR: $cmd (exit $rc): could not run; nothing was compared"
            printf '%s\n' "$out" | tail -8
            die "TOOL ERROR: $cmd (exit $rc): could not run; nothing was compared"
        fi
    done
    if [ "$mode" = "check-only" ]; then
        echo "  (check-only: regeneration and diff skipped)"
        return 0
    fi
    echo "  [2/3] regenerating the artifacts"
    for gen in export_sql export_csv export_parquet export_aggregated \
               sync_wrappers gen_consistency_fixture gen_withdrawn_doc \
               gen_club_memberships; do
        python3 "tools/$gen.py" >/dev/null || die "tools/$gen.py failed"
    done
    echo "  [3/3] git diff --exit-code: regenerated artifacts against HEAD"
    rc=0
    git diff --exit-code --stat -- "${FRESHNESS_ARTIFACTS[@]}" || rc=$?
    printf '%s\t%s\n' "$rc" "git diff --exit-code -- ${FRESHNESS_ARTIFACTS[*]}" >> "$GATE_REC"
    if [ "$rc" -ne 0 ]; then
        echo "FRESHNESS FAIL: git diff --exit-code"
        die "regeneration changed committed artifacts; commit them first"
    fi
}
# END artifact-freshness

# --- step 0: preflight -------------------------------------------------

step "0/7 preflight"

: > "$GATE_REC"

# The gate fetches the ISO 4217 source itself (gen_iso4217_snapshot.py
# --check --at-tag reads the vendored tag from the snapshot's meta file).
# A hand-fed file is no longer read, so a variable that names one is refused.
if [ -n "${CURRENCY_SOURCE+set}" ]; then
    die "CURRENCY_SOURCE is retired; the gate fetches slimissa/iso4217 at the vendored tag"
fi

# BEGIN python-environment
# The interpreter is checked before anything else runs Python (v1.14.5). On
# 2026-12-08 a run outside the virtualenv reported a missing pyarrow as
# "committed artifact is stale". python3 on PATH must be this repository's
# .venv/bin/python3: its directory, symlinks resolved, is .venv/bin, and its
# sys.prefix is .venv. ISO3166_ALLOW_SYSTEM_PYTHON=1 accepts another
# interpreter with a WARN. Either way the modules the gate imports must load.
VENV_DIR="$REPO_ROOT/.venv"
PY_BIN="$(command -v python3 || true)"
[ -n "$PY_BIN" ] || die "python3 is not on PATH; run: source .venv/bin/activate"
PY_PREFIX="$(python3 -c 'import sys; print(sys.prefix)' 2>/dev/null || true)"
if [ "$(realpath -m "$(dirname "$PY_BIN")")" = "$(realpath -m "$VENV_DIR/bin")" ] \
        && [ -n "$PY_PREFIX" ] \
        && [ "$(realpath -m "$PY_PREFIX")" = "$(realpath -m "$VENV_DIR")" ]; then
    echo "  python3: $PY_BIN (this repository's .venv)"
elif [ "${ISO3166_ALLOW_SYSTEM_PYTHON:-0}" = "1" ]; then
    echo "WARN: python3 is $PY_BIN (sys.prefix ${PY_PREFIX:-unknown}), not $VENV_DIR/bin/python3; accepted because ISO3166_ALLOW_SYSTEM_PYTHON=1"
else
    die "python3 is $PY_BIN (sys.prefix ${PY_PREFIX:-unknown}), not this repository's $VENV_DIR/bin/python3; run: source .venv/bin/activate (or set ISO3166_ALLOW_SYSTEM_PYTHON=1 to accept it)"
fi
PY_MISSING="$(python3 -c '
import importlib, sys
bad = []
for name in sys.argv[1:]:
    try:
        importlib.import_module(name)
    except Exception as exc:
        bad.append(f"{name} ({type(exc).__name__}: {exc})")
print("; ".join(bad))
' pyarrow pandas jsonschema yaml 2>&1 || echo "python3 could not run")"
if [ -n "$PY_MISSING" ]; then
    die "python3 ($PY_BIN) cannot import: $PY_MISSING; run: pip install -r requirements-dev.txt -c constraints.txt"
fi
# END python-environment

# BEGIN gh-attestation
# The attest-verify block after step 6 runs `gh attestation verify
# --signer-workflow`. A GitHub CLI without that subcommand (before 2.49;
# Ubuntu 24.04 ships 2.45) would let the release be tagged and published,
# then stop before its report. So it is checked here, before anything is
# tagged: a real run dies, a dry run warns. (Help text is captured, not
# piped into grep -q, which races under pipefail.)
GH_ATTEST_HELP="$(gh attestation verify --help 2>/dev/null || true)"
case "$GH_ATTEST_HELP" in
    *--signer-workflow*)
        echo "  gh: attestation verify --signer-workflow available" ;;
    *)
        GH_ATTEST_MSG="gh $(gh --version 2>/dev/null | head -1 | awk '{print $3}') has no 'gh attestation verify --signer-workflow' (GitHub CLI 2.49 or later); install it from https://cli.github.com"
        if [ "$DRY_RUN" = "1" ]; then
            echo "WARN: $GH_ATTEST_MSG; a real run stops here"
        else
            die "$GH_ATTEST_MSG"
        fi ;;
esac
# END gh-attestation

[ -d .git ] || die "not in a git repository"

if [ -n "$(git status --porcelain)" ]; then
    git status --short
    die "working tree is dirty; commit or stash first"
fi

BRANCH=$(git rev-parse --abbrev-ref HEAD)
[ "$BRANCH" = "main" ] || die "must be on main (currently on $BRANCH)"

git fetch origin main --quiet
LOCAL_SHA=$(git rev-parse HEAD)
REMOTE_SHA=$(git rev-parse origin/main)
[ "$LOCAL_SHA" = "$REMOTE_SHA" ] || die "main is not up to date with origin/main"
# Refuse if CI on HEAD has not completed green.
# The pre-release commit must be CI-verified before the release commit is created;
# otherwise the release commit inherits any red state and CI fails at step 4.
# Only push runs of the validate workflow count (Rule 32): a run of any other
# trigger (pull_request, schedule, workflow_dispatch) or of another workflow on
# the same commit is not the CI this release waits for.
HEAD_RUNS=$(gh run list --limit 20 --json headSha,status,conclusion,event,workflowName \
    --jq ".[] | select(.headSha == \"$LOCAL_SHA\" and .event == \"push\" and .workflowName == \"validate\") | \"\(.status) \(.conclusion)\"" \
    2>/dev/null || echo "")
if [ -z "$HEAD_RUNS" ]; then
    die "no CI runs found for HEAD ($LOCAL_SHA); push first and wait for CI"
fi
if echo "$HEAD_RUNS" | grep -qE '^(queued|in_progress|pending|waiting) '; then
    die "CI on HEAD ($LOCAL_SHA) is still running; wait for it to complete"
fi
# Every run on HEAD must have concluded "success". The named conclusions
# first, for a clear message; GitHub's "cancelled" is what cancel-in-progress
# produces, and "startup_failure" is a runner that never started.
if echo "$HEAD_RUNS" | grep -qE ' (failure|cancelled|timed_out|startup_failure)$'; then
    die "CI on HEAD ($LOCAL_SHA) is not green (failure, cancelled, timed_out, or startup_failure); fix and push before releasing"
fi
# Anything else that is not exactly "completed success" (skipped, neutral,
# action_required, stale, a status such as "requested") did not verify HEAD
# either; a list of bad conclusions cannot be complete, so this one is not.
if echo "$HEAD_RUNS" | grep -qvx 'completed success'; then
    BAD_RUNS=$(echo "$HEAD_RUNS" | grep -vx 'completed success' | sort -u | paste -sd, -)
    die "CI on HEAD ($LOCAL_SHA) did not conclude 'success' (got: $BAD_RUNS); fix and push before releasing"
fi
echo "  CI on HEAD is green"
# BEGIN scheduled-checks
# The latest run of the scheduled workflow on main (Rule 35): network checks
# that can turn red without a commit. One line, never a stop; a dry run and
# a real run print the same. A failure gets a WARN: prefix; no run, or a gh
# that cannot answer, prints "unavailable".
SCHED_RUN=$(gh run list --workflow scheduled-checks.yml --branch main --limit 1 \
    --json status,conclusion,createdAt,databaseId \
    --jq '.[0] // empty | "\(.status),\(.conclusion),\(.createdAt[0:10]),\(.databaseId)"' \
    2>/dev/null || true)
SCHED_STATUS="" SCHED_CONCLUSION="" SCHED_DAY="" SCHED_ID=""
IFS=, read -r SCHED_STATUS SCHED_CONCLUSION SCHED_DAY SCHED_ID <<< "$SCHED_RUN" || true
if [ "$SCHED_STATUS" = "completed" ]; then
    SCHED_RESULT="$SCHED_CONCLUSION"
else
    SCHED_RESULT="$SCHED_STATUS"
fi
if [[ ! "$SCHED_DAY" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || [[ ! "$SCHED_ID" =~ ^[0-9]+$ ]] \
        || [ -z "$SCHED_RESULT" ]; then
    echo "  scheduled checks: unavailable"
elif [ "$SCHED_RESULT" = "failure" ]; then
    echo "WARN: scheduled checks: failure ($SCHED_DAY, run $SCHED_ID)"
else
    echo "  scheduled checks: $SCHED_RESULT ($SCHED_DAY, run $SCHED_ID)"
fi
# END scheduled-checks

# The heading of the version being released must be dated (Rule 33):
# '## [X.Y.Z] — YYYY-MM-DD' with a real date, not a placeholder.
python3 tools/check_version_consistency.py --released-heading "$VERSION" \
    || die "CHANGELOG.md needs '## [$VERSION] — YYYY-MM-DD' with a real date before releasing (see above)"
# BEGIN release-date
# ... and that date must be the release date, today (Rule 34): v1.14.2 was
# headed 2026-12-03 and tagged 2026-12-06. A real run (and a --force resume)
# stops; a dry run may happen days before the release, so it warns.
RELEASE_DATE="$(date +%F)"
if ! python3 tools/check_version_consistency.py --released-heading "$VERSION" \
        --release-date "$RELEASE_DATE"; then
    if [ "$DRY_RUN" = "1" ]; then
        echo "WARN: the '## [$VERSION]' heading is not dated $RELEASE_DATE; a real run today would stop here (Rule 34)"
    else
        die "the '## [$VERSION]' heading must carry the release date, $RELEASE_DATE (Rule 34; see above)"
    fi
fi
# END release-date
# BEGIN release-claims
# The claims for the version being released must exist and hold before the
# tree is touched. 2026-12-14: v1.15.1 had none; step 2 stopped on it after
# step 1 had already bumped seven version sites.
python3 tools/check_release_claims.py "$VERSION" > /dev/null \
    || die "tools/release_claims.json: the claims for $VERSION are missing or fail; add or fix them before releasing (run: python3 tools/check_release_claims.py $VERSION)"
echo "  release claims for $VERSION verified"
# END release-claims

# Current version must differ from target, unless --force.
CURRENT_VERSION=$(cat VERSION)
RESUME_MODE=0
if [ "$CURRENT_VERSION" = "$VERSION" ]; then
    if [ "$FORCE" = "0" ]; then
        die "VERSION already reads $VERSION; nothing to do (use --force to resume from post-commit state)"
    fi
    RESUME_MODE=1
    echo "  VERSION already $VERSION; resuming in post-commit mode (--force)"
    # The tag lands on HEAD, so HEAD must BE the release commit. A commit on
    # top of it would be tagged as the release. When no release commit exists
    # at all, step 3 reports that.
    HEAD_SUBJECT=$(git log -1 --format=%s)
    if [ "$HEAD_SUBJECT" != "chore: release v$VERSION" ] \
       && [ -n "$(git log -n 1 --format=%H --grep="^chore: release v$VERSION\$")" ]; then
        die "resume mode: HEAD is not the release commit (HEAD subject: '$HEAD_SUBJECT'; expected subject: 'chore: release v$VERSION'); --force tags HEAD, so it refuses to tag a different commit"
    fi
else
    if [ "$FORCE" = "1" ]; then
        echo "  --force given but VERSION ($CURRENT_VERSION) != target ($VERSION); running as normal release"
    fi
fi

# Tag must not exist locally or on origin.
if git rev-parse -q --verify "refs/tags/v$VERSION" >/dev/null 2>&1; then
    die "tag v$VERSION already exists locally; delete it or pick a different version"
fi
if [ -n "$(git ls-remote --tags origin "refs/tags/v$VERSION")" ]; then
    die "tag v$VERSION already exists on origin; pick a different version"
fi

check_no_orphan_variables
check_workflows_covered
if [ "$RESUME_MODE" = "1" ]; then
    echo "  artifact freshness: checked in step 2 (resume mode)"
elif [ "$DRY_RUN" = "1" ]; then
    artifact_freshness check-only
else
    artifact_freshness full
fi
echo "  tree clean"
echo "  on main at $LOCAL_SHA"
echo "  CHANGELOG has section for $VERSION"
echo "  current version: $CURRENT_VERSION; tag v$VERSION is free"

# --- step 1: bump ------------------------------------------------------

step "1/7 bump version sites to $VERSION"

if [ "$RESUME_MODE" = "1" ]; then
    echo "  (skipped: VERSION already $VERSION, resume mode)"
elif [ "$DRY_RUN" = "0" ]; then
    # v1.12.6: the version sites are DATA. tools/version_axes.json lists them;
    # every site with bumped: true is written here by its named bumper.
    python3 tools/check_version_consistency.py --bump "$VERSION" \
        || die "could not bump the version sites listed in tools/version_axes.json"

    python3 - "$VERSION" <<'PYEOF'
import json, re, sys
from pathlib import Path

version = sys.argv[1]

# v1.12.5: the other README sites that carry the version, and the report
# count. tools/check_docs_match_tree.py checks all of them in the gate.
def sub_readme(pattern, replacement):
    p = Path("README.md")
    text = p.read_text(encoding="utf-8")
    new, n = re.subn(pattern, replacement, text, flags=re.MULTILINE)
    if n == 0:
        sys.exit(f"README.md has no site matching {pattern!r}")
    p.write_text(new, encoding="utf-8")

sub_readme(r'^(\| \*\*Version\*\* \| )[0-9.]+', lambda m: m.group(1) + version)
sub_readme(r'("version": ")[0-9.]+(")', lambda m: m.group(1) + version + m.group(2))
sub_readme(r"(b')[0-9.]+(')", lambda m: m.group(1) + version + m.group(2))

# The report for this release is written after the gate (step 7), so the
# count here is the number of reports that exist now.
have = sorted(
    (tuple(int(x) for x in q.name[1:].split("-")[0].split(".")), q.name[1:].split("-")[0])
    for q in Path("docs").glob("v*-verification.md")
    if re.fullmatch(r"v\d+\.\d+\.\d+-verification\.md", q.name))
count, newest = len(have), have[-1][1]
ONES = "zero one two three four five six seven eight nine ten eleven twelve " \
       "thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty", 6: "sixty",
        7: "seventy", 8: "eighty", 9: "ninety"}
def spell(n):
    if n < 20:
        return ONES[n]
    return TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")
sub_readme(r"\b[A-Z][a-z]+(?:-[a-z]+)? verification reports exist, `docs/v1\.0\.0-verification\.md` through "
           r"\[`docs/v[0-9.]+-verification\.md`\]\(\./docs/v[0-9.]+-verification\.md\)",
           f"{spell(count).capitalize()} verification reports exist, `docs/v1.0.0-verification.md` through "
           f"[`docs/v{newest}-verification.md`](./docs/v{newest}-verification.md)")
sub_readme(r"# \d+ release gate records, v1\.0\.0 to v[0-9.]+",
           f"# {count} release gate records, v1.0.0 to v{newest}")
sub_readme(r"The \d+ verification reports are collapsed",
           f"The {count} verification reports are collapsed")
PYEOF

    (cd wrappers/rust && cargo build --quiet)   # regenerates Cargo.lock
else
    echo "[dry-run] would bump every bumped: true site of tools/version_axes.json to $VERSION"
fi

# Verify every site in tools/version_axes.json agrees (the same list the
# bump step and tools/check_version_consistency.py read). Sites with
# generated_by are rewritten by step 2 and are asserted by the gate.
if [ "$RESUME_MODE" = "1" ]; then
    echo "  (sites already verified by the previous release attempt, resume mode)"
elif [ "$DRY_RUN" = "0" ]; then
    python3 tools/check_version_consistency.py --expect "$VERSION" \
        || die "version site mismatch: a site in tools/version_axes.json does not read $VERSION"
fi

# --- step 2: regenerate + gate -----------------------------------------

step "2/7 regenerate artifacts and run the gate"

if [ "$DRY_RUN" = "0" ]; then
    if [ "$RESUME_MODE" = "1" ]; then
        artifact_freshness full
    fi
    python3 tools/export_sql.py
    python3 tools/export_csv.py
    python3 tools/export_parquet.py
    python3 tools/export_aggregated.py
    python3 tools/sync_wrappers.py
    python3 tools/gen_consistency_fixture.py
    python3 tools/gen_withdrawn_doc.py
    python3 tools/gen_state_doc.py
    python3 tools/gen_club_memberships.py
    python3 tools/gen_datapackage.py
    python3 tools/gen_registry_release.py

    # Resume mode skips the commit step, so anything regeneration changed
    # stays uncommitted while the tag lands on HEAD without it.
    if [ "$RESUME_MODE" = "1" ]; then
        DIRTY="$(git status --porcelain)"
        if [ -n "$DIRTY" ]; then
            printf '%s\n' "$DIRTY" >&2
            die "resume mode: regeneration changed files that the release commit does not contain: $(printf '%s\n' "$DIRTY" | sed 's/^...//' | tr '\n' ' ')- the tag would point at a tree without them; discard them (git checkout -- <file>) or release a new version"
        fi
    fi

    GATE_LOG="$RELEASE_TMP/gate.log"
    echo "  gate record: $GATE_REC"
    echo "  gate log:    $GATE_LOG"
    # Run the gate as a plain statement and read its status from $?. A
    # subshell on the left of `||` (or inside `if`) ignores `set -e` in bash,
    # so only its last command would count (docs/RELEASE_PATTERN.md, Rule 29).
    GATE_RC=0
    set +e
    (
        set -e
        gate python3 tools/check_version_consistency.py
        gate python3 tools/check_release_claims.py "$VERSION"
        gate python3 tools/check_mojibake.py
        gate python3 tools/check_snapshot_freshness.py
        gate python3 tools/check_registry_freshness.py
        gate python3 tools/check_iso4217_snapshot.py
        gate python3 tools/gen_iso4217_snapshot.py --check --at-tag
        gate python3 tools/validate.py iso3166.json --strict-count --strict-independent --require-schema
        gate python3 tools/parse_source.py --verify iso3166.json
        gate python3 tools/check_introduced.py
        gate python3 tools/check_introduced_meta.py
        gate python3 tools/check_introduced_evidence.py
        gate python3 tools/check_withdrawal_evidence.py
        gate python3 tools/check_club_evidence.py
        gate python3 tools/check_state_doc.py --strict
        gate python3 tools/check_docs_match_tree.py
        gate python3 tools/check_doc_status.py
        gate python3 tools/enrich_official_name.py --check
        gate python3 tools/enrich_withdrawn.py --check
        gate python3 tools/enrich_field.py --field currency_codes --check
        gate python3 tools/enrich_field.py --field calling_codes --check
        gate python3 tools/enrich_field.py --field tlds --check
        gate python3 tools/enrich_field.py --field languages --check
        gate python3 tools/enrich_field.py --field borders --check
        gate python3 tools/enrich_field.py --field subregion --check
        gate python3 tools/enrich_field.py --field intermediate_region --check
        gate python3 tools/enrich_field.py --only-value
        gate python3 tools/enrich_club_memberships.py --check
        gate python3 tools/check_release_diff.py
        gate python3 -m pytest tests/ -v
        gate python3 -m pytest wrappers/python/tests/ -q
        gate python3 tools/build_introduced_snapshot.py --check
        gate python3 tools/build_club_snapshots.py --check
        gate bash tests/test_release_force.sh
        gate bash tools/check_cross_language.sh --probe-list
        gate bash -c 'cd wrappers/rust && cargo clippy --all-targets -- -D warnings'
        gate python3 tools/gen_registry_release.py --check --release --version "$VERSION"
    ) > "$GATE_LOG" 2>&1
    GATE_RC=$?
    set -e
    [ "$GATE_RC" -eq 0 ] || { tail -20 "$GATE_LOG"; die "gate failed (exit $GATE_RC); see $GATE_LOG"; }

    echo "  gate passed"
    tail -3 "$GATE_LOG"
else
    echo "[dry-run] would regenerate artifacts and run the gate"
fi

# --- step 3: commit ----------------------------------------------------

step "3/7 commit release"

if [ "$RESUME_MODE" = "1" ]; then
    if ! grep -Fqx "chore: release v$VERSION" <(git log --format=%s); then
        die "resume mode: no 'chore: release v$VERSION' commit in history; --force can only resume from a post-commit state"
    fi
    echo "  (skipped: release commit already in history, HEAD at $(git rev-parse --short HEAD), resume mode)"
elif [ "$DRY_RUN" = "0" ]; then
    # Stage exactly what steps 1 and 2 wrote (docs/RELEASE_PATTERN.md,
    # Rule 31). tools/release_paths.py derives the list from the tree:
    # the bumped sites of tools/version_axes.json and every output of the
    # step-2 generators. Never stage the whole tree (git add with -A, -u,
    # --all or "."): anything else in it (a stray file, an edit made while
    # the gate ran) would ride along into the release commit.
    RELEASE_PATHS_TXT=$(python3 tools/release_paths.py) \
        || die "tools/release_paths.py could not derive the release paths"
    RELEASE_PATHS=()
    while IFS= read -r p; do
        [ -n "$p" ] && RELEASE_PATHS+=("$p")
    done <<< "$RELEASE_PATHS_TXT"
    [ "${#RELEASE_PATHS[@]}" -gt 0 ] || die "tools/release_paths.py printed no paths"
    git add -- "${RELEASE_PATHS[@]}"
    echo "  staged (git diff --cached --stat):"
    git diff --cached --stat
    # Anything still modified in the work tree, or untracked and not
    # ignored, is not part of the release: stop. In `git status
    # --porcelain` the second column is the work tree; a staged-only entry
    # has a space there, an untracked one has "??".
    STATUS_TXT=$(git status --porcelain --untracked-files=all) \
        || die "git status failed after staging"
    LEFT_OVER=$(printf '%s\n' "$STATUS_TXT" | awk 'NF && substr($0, 2, 1) != " "')
    if [ -n "$LEFT_OVER" ]; then
        printf '%s\n' "$LEFT_OVER" >&2
        die "files outside the release paths are modified or untracked (above); the release commit stages only the output of tools/release_paths.py. Commit, remove or ignore them, then re-run"
    fi
    if [ -z "$(git diff --cached --name-only)" ]; then
        die "nothing staged; version sites may already be correct"
    fi

    # validate.yml ignores pushes that touch only these root paths
    # (paths-ignore). A release commit made only of them would not
    # trigger CI, and step 4 would wait for runs that never appear.
    # Keep this list in sync with paths-ignore in validate.yml.
    CI_RELEVANT="$(git diff --cached --name-only \
        | grep -v -F -x -e .gitignore -e .gitattributes -e LICENSE || true)"
    [ -n "$CI_RELEVANT" ] \
        || die "staged changes touch only paths ignored by validate.yml; CI will not run on this commit. Inspect: git diff --cached --stat"

    git commit -F - <<MSG
chore: release v$VERSION

See CHANGELOG.md for the full list.
MSG

    RELEASE_SHA=$(git rev-parse HEAD)
    echo "  release commit: $RELEASE_SHA"
else
    echo "[dry-run] would commit release"
fi

# --- step 4: push and wait for CI --------------------------------------

step "4/7 push and wait for CI"

if [ "$RESUME_MODE" = "1" ]; then
    git fetch origin main --quiet
    LOCAL_SHA=$(git rev-parse HEAD)
    ORIGIN_SHA=$(git rev-parse origin/main)
    if [ "$LOCAL_SHA" != "$ORIGIN_SHA" ]; then
        die "resume mode: HEAD $LOCAL_SHA is not on origin/main ($ORIGIN_SHA); push first"
    fi
    echo "  (skipped: HEAD already pushed at $LOCAL_SHA, resume mode)"
elif [ "$DRY_RUN" = "0" ]; then
    git push origin main

    RELEASE_SHA=$(git rev-parse HEAD)
    echo "  pushed $RELEASE_SHA; waiting for CI"

    elapsed=0
    while [ "$elapsed" -lt $((CI_POLL_INTERVAL * CI_POLL_MAX)) ]; do
        sleep "$CI_POLL_INTERVAL"
        elapsed=$((elapsed + CI_POLL_INTERVAL))

        # Only push runs of validate count (Rule 32), as in preflight.
        RUNS=$(gh run list --limit 30 \
            --json databaseId,headSha,status,conclusion,event,workflowName \
            --jq ".[] | select(.headSha == \"$RELEASE_SHA\" and .event == \"push\" and .workflowName == \"validate\") | \"\(.databaseId)|\(.status)|\(.conclusion // \"pending\")|\(.workflowName)\"" \
            2>/dev/null || echo "")

        if [ -z "$RUNS" ]; then
            if [ "$elapsed" -ge "$CI_START_TIMEOUT" ]; then
                die "no CI run for $RELEASE_SHA appeared within ${CI_START_TIMEOUT}s; check paths-ignore, Actions status, and gh auth (gh errors are suppressed here)"
            fi
            echo "  no runs yet (${elapsed}s)"
            continue
        fi

        ALL_COMPLETE=true
        FAILED=false
        while IFS='|' read -r id status conclusion name; do
            if [ "$status" != "completed" ]; then
                ALL_COMPLETE=false
                break
            fi
            if [ "$conclusion" != "success" ]; then
                FAILED=true
                echo "  workflow '$name' (run $id) concluded '$conclusion'" >&2
            fi
        done <<< "$RUNS"

        if [ "$FAILED" = "true" ]; then
            die "CI failed on $RELEASE_SHA"
        fi

        if [ "$ALL_COMPLETE" = "true" ]; then
            echo "  CI passed after ${elapsed}s"
            break
        fi

        echo "  waiting... (${elapsed}s)"
    done

    if [ "$elapsed" -ge $((CI_POLL_INTERVAL * CI_POLL_MAX)) ]; then
        die "CI did not complete within $((CI_POLL_INTERVAL * CI_POLL_MAX))s"
    fi
fi

# --- step 5: tag -------------------------------------------------------

step "5/7 tag v$VERSION"

if [ "$DRY_RUN" = "0" ]; then
    # Derive the tag message from the CHANGELOG section.
    python3 - "$VERSION" > "$TAG_MESSAGE_FILE" <<'PYEOF'
import re, sys
from pathlib import Path
version = sys.argv[1]
text = Path("CHANGELOG.md").read_text(encoding="utf-8")
pattern = rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|\Z)"
m = re.search(pattern, text, re.M | re.S)
if not m: sys.exit(f"CHANGELOG section for {version} not found")
print(f"ISO 3166 Country Registry v{version}")
print()
print(m.group(1).strip())
PYEOF

    echo "  tag message written to $TAG_MESSAGE_FILE"
    echo "  ---"
    head -6 "$TAG_MESSAGE_FILE"
    echo "  ---"

    # Guard: an empty tag message means the CHANGELOG extraction failed.
    [ -s "$TAG_MESSAGE_FILE" ] \
        || die "tag message file is empty: $TAG_MESSAGE_FILE"

    # Delete the local tag and die. Used by every post-create check
    # below so that a failed verification never leaves a tag behind
    # and never reaches the push (rule 8: pushed tags are immutable).
    drop_local_tag_and_die() {
        if ! git tag -d "v$VERSION" >/dev/null 2>&1; then
            die "$1; git tag -d also failed; tag may still exist locally"
        fi
        die "$1; local tag deleted before push"
    }

    git tag -a "v$VERSION" -F "$TAG_MESSAGE_FILE" --cleanup=verbatim

    TAG_SHA=$(git rev-list -n1 "v$VERSION")
    [ "$TAG_SHA" = "$(git rev-parse HEAD)" ] \
        || drop_local_tag_and_die "tag points at $TAG_SHA, not HEAD ($(git rev-parse HEAD))"

    if ! git for-each-ref "refs/tags/v$VERSION" --format='%(contents)' > "$RECORDED_TAG"; then
        drop_local_tag_and_die "could not read tag message from git"
    fi

    set +e
    # Normalize trailing newlines to prevent false positives
    diff -q <(printf '%s' "$(cat "$RECORDED_TAG")") <(printf '%s' "$(cat "$TAG_MESSAGE_FILE")") > /dev/null
    diff_status=$?
    set -e

    if [ "$diff_status" -eq 2 ]; then
        drop_local_tag_and_die "diff command failed to compare tag messages"
    elif [ "$diff_status" -eq 1 ]; then
        drop_local_tag_and_die "tag message in git does not match the file"
    fi

    # Push only after every local verification has passed.
    git push origin "v$VERSION"
    echo "  tag v$VERSION -> $TAG_SHA (verified before push)"
fi

# --- step 6: GitHub release --------------------------------------------

step "6/7 GitHub release"

if [ "$DRY_RUN" = "0" ]; then
    python3 - "$VERSION" > "$RELNOTES" <<'PYEOF'
import re, sys
from pathlib import Path

version = sys.argv[1]
text = Path("CHANGELOG.md").read_text(encoding="utf-8")
pattern = rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|\Z)"
m = re.search(pattern, text, re.M | re.S)
if not m:
    sys.exit(f"CHANGELOG section for {version} not found")
print(m.group(1).strip())
PYEOF

    gh release create "v$VERSION" \
        --title "ISO 3166 Country Registry v$VERSION" \
        --notes-file "$RELNOTES" \
        --verify-tag

    # Verify the body isn't a placeholder.
    BODY=$(gh release view "v$VERSION" --json body --jq .body)
    if printf '%s' "$BODY" | grep -qE '<clean release text here>|<release text>|<your version here>'; then
        echo "release body looks wrong:" >&2
        printf '%s\n' "$BODY" | head -10 >&2
        die "release body contains placeholder text; fix with 'gh release edit v$VERSION --notes-file $RELNOTES'"
    fi
    echo "  release created and verified"
fi

# BEGIN attest-verify
# Publishing the release triggers .github/workflows/attest-release.yml, which
# attests the tag's data files with Sigstore (keyless signing needs the
# workflow's OIDC identity, so it cannot run here). Wait for that run, bounded
# like the CI poll, then verify iso3166.json and registry_release.json from
# the tag. A failure stops the release before its report; the tag is never
# moved, and the attestation is run again by hand.
ATTEST_WORKFLOW="attest-release"
ATTEST_REPO="slimissa/iso3166"
ATTEST_SUBJECTS=(iso3166.json registry_release.json)
# --signer-workflow: the attestation must come from attest-release.yml, not
# from any workflow of the repository (--repo alone accepts any).
ATTEST_SIGNER="$ATTEST_REPO/.github/workflows/$ATTEST_WORKFLOW.yml"
ATTEST_POLL_INTERVAL="${ATTEST_POLL_INTERVAL:-15}"
ATTEST_POLL_MAX="${ATTEST_POLL_MAX:-40}"   # 10 minutes
ATTEST_START_TIMEOUT="${ATTEST_START_TIMEOUT:-180}"
ATTEST_RERUN="gh workflow run $ATTEST_WORKFLOW.yml -f tag=v$VERSION"
ATTEST_RESULT=""
if [ "$DRY_RUN" = "1" ]; then
    echo "  would wait for the $ATTEST_WORKFLOW run (event release) on v$VERSION, at most $((ATTEST_POLL_INTERVAL * ATTEST_POLL_MAX))s"
    for f in "${ATTEST_SUBJECTS[@]}"; do
        echo "  would verify: gh attestation verify <$f at v$VERSION> --repo $ATTEST_REPO --signer-workflow $ATTEST_SIGNER"
    done
else
    ATTEST_SHA=$(git rev-list -n1 "v$VERSION")
    ATTEST_URL="https://github.com/$ATTEST_REPO/actions/workflows/$ATTEST_WORKFLOW.yml"
    attest_fail() {
        die "attestation of v$VERSION: $1; run: $ATTEST_URL; attest again with: $ATTEST_RERUN (the tag is not moved)"
    }
    elapsed=0
    ATTEST_DONE=""
    while [ "$elapsed" -lt $((ATTEST_POLL_INTERVAL * ATTEST_POLL_MAX)) ]; do
        sleep "$ATTEST_POLL_INTERVAL"
        elapsed=$((elapsed + ATTEST_POLL_INTERVAL))
        RUN=$(gh run list --workflow "$ATTEST_WORKFLOW.yml" --event release --limit 20 \
            --json headSha,status,conclusion,event,workflowName,url \
            --jq "[.[] | select(.headSha == \"$ATTEST_SHA\" and .event == \"release\" and .workflowName == \"$ATTEST_WORKFLOW\")][0] | select(. != null) | \"\(.status)|\(.conclusion // \"pending\")|\(.url)\"" \
            2>/dev/null || echo "")
        if [ -z "$RUN" ]; then
            if [ "$elapsed" -ge "$ATTEST_START_TIMEOUT" ]; then
                attest_fail "no $ATTEST_WORKFLOW run for v$VERSION appeared within ${ATTEST_START_TIMEOUT}s"
            fi
            echo "  no attestation run yet (${elapsed}s)"
            continue
        fi
        IFS='|' read -r a_status a_conclusion ATTEST_URL <<< "$RUN"
        if [ "$a_status" != "completed" ]; then
            echo "  attestation run $a_status (${elapsed}s)"
            continue
        fi
        [ "$a_conclusion" = "success" ] || attest_fail "the $ATTEST_WORKFLOW run concluded '$a_conclusion'"
        ATTEST_DONE=1
        break
    done
    [ -n "$ATTEST_DONE" ] || attest_fail "the $ATTEST_WORKFLOW run did not complete within $((ATTEST_POLL_INTERVAL * ATTEST_POLL_MAX))s"
    mkdir -p "$RELEASE_TMP/attest"
    for f in "${ATTEST_SUBJECTS[@]}"; do
        git show "v$VERSION:$f" > "$RELEASE_TMP/attest/$f" || attest_fail "cannot read $f at v$VERSION"
        gh attestation verify "$RELEASE_TMP/attest/$f" --repo "$ATTEST_REPO" \
            --signer-workflow "$ATTEST_SIGNER" > /dev/null \
            || attest_fail "gh attestation verify failed for $f"
    done
    ATTEST_RESULT="verified ${ATTEST_SUBJECTS[*]} at v$VERSION with gh attestation verify --repo $ATTEST_REPO --signer-workflow $ATTEST_SIGNER (run $ATTEST_URL)"
    echo "  attestation $ATTEST_RESULT"
fi
# END attest-verify

# --- step 7: verification report ---------------------------------------

step "7/7 verification report"

if [ "$DRY_RUN" = "0" ]; then
    REPORT=docs/v"$VERSION"-verification.md
    TAG_SHA=$(git rev-list -n1 "v$VERSION")
    TODAY=$(date +%Y-%m-%d)

    python3 tools/write_verification_report.py \
        --version "$VERSION" --commit "$TAG_SHA" --tag "v$VERSION" \
        --date "$TODAY" --workflows "${POLLED_WORKFLOWS[*]}" \
        --gate-rec "$GATE_REC" --gate-log "$GATE_LOG" --out "$REPORT" \
        --attestation "$ATTEST_RESULT" \
        || die "could not write the verification report (no gate evidence recorded?)"

    # released_at is the tag date: written after the tag, in this commit, and
    # ignored by `gen_registry_release.py --check`. The tagged tree has null:
    # step 2 writes null for a new version and its gate runs --check --release.
    python3 tools/gen_registry_release.py --stamp-released-at "$TODAY" \
        || die "could not stamp released_at in registry_release.json"
    python3 tools/gen_registry_release.py --check --version "$VERSION" \
        || die "registry_release.json does not match the tree after stamping released_at"

    git add "$REPORT" "$REPORT.sha256" registry_release.json
    git commit -m "docs: v$VERSION verification report"
    git push origin main
    echo "  verification report committed"
fi

# BEGIN final-banner
# A dry run released nothing, so its last line says so; a log that ends in
# "released" comes from a real run.
if [ "$DRY_RUN" = "1" ]; then
    step "dry run complete — nothing released (v$VERSION)"
else
    step "done — v$VERSION released"
fi
# END final-banner
