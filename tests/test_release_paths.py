"""The release commit stages a derived list, and the list is complete (Rule 31).

scripts/release.sh step 3 stages the output of tools/release_paths.py, never
the whole tree. test_the_list_is_exactly_what_a_release_writes proves the
list complete rather than plausible: in a copy of the tree (the tracked
files only, so .gitignore applies and .venv is never copied) it runs the
step-1 bump to the next patch version, the step-1 README rewrite block
(extracted verbatim from release.sh) and every step-2 generator, then
compares the files that changed with the list.
"""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
RELEASE_SH = ROOT / "scripts" / "release.sh"

_spec = importlib.util.spec_from_file_location("release_paths", ROOT / "tools" / "release_paths.py")
release_paths = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(release_paths)

# Files in the list that a version bump alone does not change, and why. The
# release still stages them: step 2 writes them, and they change whenever the
# data does. Every entry must be in the derived list (no stale reasons).
NOT_CHANGED_BY_A_BUMP = {
    "iso3166.csv": "the CSV exports carry no version",
    "iso3166.excel.csv": "the CSV exports carry no version",
    "iso3166.european.csv": "the CSV exports carry no version",
    "iso3166.tsv": "the CSV exports carry no version",
    "tests/cross_language_consistency.json": "the fixture carries no version",
    "club_memberships.csv": ("gen_club_memberships.py's rows come from the club snapshots "
                             "and the evidence ledger and carry no version"),
    "tableschema.json": ("gen_datapackage.py's Table Schema carries no version and "
                         "changes only with the CSV columns"),
    "registry_release.schema.json": (
        "the contract gen_registry_release.py --check validates against; no step "
        "writes it (release_paths.py lists it as 'contract')"),
    "docs/withdrawn-completeness.md": (
        "gen_withdrawn_doc.py writes only its generated succession section, "
        "which carries no version"),
    "wrappers/rust/Cargo.lock": (
        "written by `cargo build` in step 1, which this test does not run (no "
        "Rust toolchain or network needed); test_cargo_lock_holds_the_crate_version "
        "shows that a bump must rewrite it"),
}
# Files a bump may or may not change, depending on the environment.
MAY_CHANGE = {
    "countries_by_region.parquet": (
        "carries no version, but export_aggregated.py rewrites its bytes, which "
        "vary with the pyarrow version (its --check compares tables)"),
}

BANNED_ADD = re.compile(r"git\s+add\s+(?:-A|--all|-u|--update|\.)(?=\s|$|[\"';|&)])")


def _release_sh() -> str:
    return RELEASE_SH.read_text(encoding="utf-8")


# --- release.sh ----------------------------------------------------------------

def test_release_sh_never_stages_the_whole_tree():
    hits = [f"{i}: {l.strip()}" for i, l in enumerate(_release_sh().splitlines(), 1)
            if BANNED_ADD.search(l)]
    assert hits == [], f"release.sh stages the whole tree: {hits}"


@pytest.mark.parametrize("line", ["git add -A", "git add .", "git add --all", "git add -u",
                                  "    git add -A && git commit", 'git add . "x"'])
def test_the_ban_catches_every_form(line):
    assert BANNED_ADD.search(line)


@pytest.mark.parametrize("line", ['git add -- "${RELEASE_PATHS[@]}"',
                                  'git add "$REPORT" "$REPORT.sha256" registry_release.json',
                                  "git add with -A, -u, --all or \".\""])
def test_the_ban_lets_explicit_paths_through(line):
    assert not BANNED_ADD.search(line)


def test_step_3_stages_the_derived_list_and_refuses_leftovers():
    text = _release_sh()
    step3 = text[text.index('step "3/7 commit release"'):text.index('step "4/7 ')]
    for needle in (
        "RELEASE_PATHS_TXT=$(python3 tools/release_paths.py)",
        'git add -- "${RELEASE_PATHS[@]}"',
        "git diff --cached --stat",
        "git status --porcelain --untracked-files=all",
        "awk 'NF && substr($0, 2, 1) != \" \"'",
        'die "nothing staged; version sites may already be correct"',
        "CI_RELEVANT=",
    ):
        assert needle in step3, f"step 3 lost: {needle}"
    # The leftover check runs after staging and before the commit.
    assert step3.index('git add -- "${RELEASE_PATHS[@]}"') < step3.index("LEFT_OVER=") \
        < step3.index("git commit -F -")


# --- the derivation ------------------------------------------------------------

def test_the_list_has_the_bumped_sites_and_the_generator_outputs():
    paths = release_paths.derive(ROOT)
    axes = json.loads((ROOT / "tools" / "version_axes.json").read_text(encoding="utf-8"))
    for s in axes["sites"]:
        if s["bumped"] or "generated_by" in s:
            assert s["path"] in paths, s["name"]
    assert "CHANGELOG.md" not in paths  # written before the release, by hand
    assert release_paths.step2_generators(ROOT)[-1] == "gen_registry_release"


def _fake_root(tmp_path: Path, generator_src: str, axes_sites: list[dict]) -> Path:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "tools").mkdir()
    (tmp_path / "scripts" / "release.sh").write_text(
        'step "2/7 regenerate"\n    python3 tools/gen_x.py\n    GATE_LOG=x\n', encoding="utf-8")
    (tmp_path / "tools" / "gen_x.py").write_text(generator_src, encoding="utf-8")
    (tmp_path / "tools" / "version_axes.json").write_text(
        json.dumps({"sites": axes_sites}), encoding="utf-8")
    (tmp_path / "out.txt").write_text("x", encoding="utf-8")
    return tmp_path


def test_a_generator_with_no_output_constant_is_an_error(tmp_path):
    root = _fake_root(tmp_path, "WHATEVER = 1\n", [])
    with pytest.raises(release_paths.DerivationError, match="names none of"):
        release_paths.derive(root)


def test_a_generated_by_site_must_be_an_output_of_its_generator(tmp_path):
    root = _fake_root(tmp_path, "from pathlib import Path\nOUTPUT = Path(__file__).parent.parent / 'out.txt'\n",
                      [{"name": "s", "path": "other.txt", "bumped": False, "generated_by": "tools/gen_x.py"}])
    with pytest.raises(release_paths.DerivationError, match="generated_by"):
        release_paths.derive(root)


def test_the_cli_exits_2_on_a_broken_derivation(tmp_path):
    root = _fake_root(tmp_path, "WHATEVER = 1\n", [])
    assert release_paths.main(["--root", str(root)]) == 2


def test_cargo_lock_holds_the_crate_version():
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    lock = (ROOT / "wrappers" / "rust" / "Cargo.lock").read_text(encoding="utf-8")
    assert f'name = "iso3166-registry"\nversion = "{version}"' in lock


# --- completeness --------------------------------------------------------------

def _next_patch(version: str) -> str:
    major, minor, patch = (int(x) for x in version.split("."))
    return f"{major}.{minor}.{patch + 1}"


def _run(cmd: list[str], cwd: Path) -> None:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, f"{' '.join(cmd)} failed ({r.returncode}):\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}"


def test_the_list_is_exactly_what_a_release_writes(tmp_path):
    scratch = tmp_path / "tree"
    files = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True,
                           check=True).stdout.decode().split("\0")
    for rel in filter(None, files):
        src = ROOT / rel
        if src.is_file():
            (scratch / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, scratch / rel)
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    _run(["git", "init", "-q"], scratch)
    _run(git + ["add", "-A"], scratch)
    _run(git + ["commit", "-q", "-m", "copy"], scratch)

    py = sys.executable
    nxt = _next_patch((scratch / "VERSION").read_text(encoding="utf-8").strip())
    # gen_registry_release.py refuses a version with no release claims; give
    # the copy one. This file is the test's own edit, not the release's.
    claims_path = scratch / "tools" / "release_claims.json"
    claims = json.loads(claims_path.read_text(encoding="utf-8"))
    claims[nxt] = [{"file": "VERSION", "contains": nxt}]
    claims_path.write_text(json.dumps(claims, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    # The maintainer adds the dated heading before release.sh runs (its
    # preflight requires one); gen_state_doc.py reads its version from it.
    changelog = scratch / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8")
    top = re.search(r"^## \[\d+\.\d+\.\d+\]", text, re.M)
    assert top, "CHANGELOG.md has no released heading"
    changelog.write_text(text[:top.start()] + f"## [{nxt}] \u2014 2000-01-01\n\nTest.\n\n"
                         + text[top.start():], encoding="utf-8")
    _run(git + ["commit", "-q", "-am", "pre-release edits for the test version"], scratch)

    # Step 1: the bump and the README rewrite block, verbatim from release.sh.
    _run([py, "tools/check_version_consistency.py", "--bump", nxt], scratch)
    block = re.search(r"^    python3 - \"\$VERSION\" <<'PYEOF'\n(.*?)^PYEOF$", _release_sh(), re.M | re.S)
    assert block, "release.sh step 1 lost its README rewrite block"
    (tmp_path / "readme_block.py").write_text(block.group(1), encoding="utf-8")
    _run([py, str(tmp_path / "readme_block.py"), nxt], scratch)
    # Step 2: every generator release.sh runs.
    for gen in release_paths.step2_generators(scratch):
        _run([py, f"tools/{gen}.py"], scratch)

    status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"],
                            cwd=scratch, capture_output=True, text=True, check=True).stdout
    changed = {line[3:] for line in status.splitlines() if line}
    derived = set(release_paths.derive(scratch))

    assert changed - derived == set(), f"a release writes files outside the list: {sorted(changed - derived)}"
    unchanged = derived - changed
    unexplained = unchanged - set(NOT_CHANGED_BY_A_BUMP) - set(MAY_CHANGE)
    assert unexplained == set(), f"listed but never written by a release: {sorted(unexplained)}"
    stale = (set(NOT_CHANGED_BY_A_BUMP) | set(MAY_CHANGE)) - derived
    assert stale == set(), f"documented files missing from the list: {sorted(stale)}"
    wrongly_documented = set(NOT_CHANGED_BY_A_BUMP) & changed
    assert wrongly_documented == set(), f"documented as unchanged, but changed: {sorted(wrongly_documented)}"
