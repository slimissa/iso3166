"""Release provenance attestations: the workflow, its subjects, release.sh.

.github/workflows/attest-release.yml attests a tag's data files with GitHub
artifact attestations (Sigstore). Its subjects come from
tools/release_paths.py --attest-subjects. release.sh, after publishing the
release, waits for that run and verifies iso3166.json and
registry_release.json with `gh attestation verify`; the block between
"# BEGIN attest-verify" and "# END attest-verify" runs here against a fake
`gh`, in a scratch repository with a real tag. Nothing touches the network.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "attest-release.yml"
RELEASE = (ROOT / "scripts" / "release.sh").read_text(encoding="utf-8")
TEXT = WORKFLOW.read_text(encoding="utf-8")
DOC = yaml.safe_load(TEXT)
ON = DOC.get("on", DOC.get(True))
sys.path.insert(0, str(ROOT / "tools"))
import release_paths  # noqa: E402

SUBJECTS = [
    "club_memberships.csv", "countries_by_region.parquet", "datapackage.json", "iso3166.csv", "iso3166.european.csv",
    "iso3166.excel.csv", "iso3166.json", "iso3166.mysql.sql", "iso3166.parquet",
    "iso3166.postgresql.sql", "iso3166.sql", "iso3166.sqlite.sql", "iso3166.tsv",
    "registry_release.json", "tableschema.json", "wrappers/go/iso3166.json",
    "wrappers/javascript/iso3166.json", "wrappers/python/iso3166/iso3166.json",
    "wrappers/rust/iso3166.json",
]


# ---- the workflow -----------------------------------------------------------

def _steps():
    return DOC["jobs"]["attest"]["steps"]


def test_triggers_are_release_published_and_dispatch_with_a_tag():
    assert set(ON) == {"release", "workflow_dispatch"}
    assert ON["release"] == {"types": ["published"]}
    tag = ON["workflow_dispatch"]["inputs"]["tag"]
    assert tag["required"] is True and tag["type"] == "string"


def test_permissions_only_on_the_job():
    assert DOC["permissions"] == {}
    assert list(DOC["jobs"]) == ["attest"]
    assert DOC["jobs"]["attest"]["permissions"] == {
        "contents": "read", "id-token": "write", "attestations": "write"}


def test_the_tag_and_the_actions():
    job = DOC["jobs"]["attest"]
    assert job["env"]["TAG"] == "${{ github.event.release.tag_name || inputs.tag }}"
    assert '[[ "$TAG" =~ ^v[0-9]+\\.[0-9]+\\.[0-9]+$ ]]' in _steps()[0]["run"]
    uses = [s["uses"] for s in _steps() if "uses" in s]
    assert uses == ["actions/checkout@v5", "actions/checkout@v5",
                    "actions/setup-python@v6", "actions/attest-build-provenance@v4"]
    checkouts = [s for s in _steps() if s.get("uses") == "actions/checkout@v5"]
    assert [c["with"].get("path") for c in checkouts] == ["src", "tagged"]
    assert checkouts[1]["with"]["ref"] == "refs/tags/${{ env.TAG }}"
    assert all(c["with"]["persist-credentials"] is False for c in checkouts)


def test_subjects_are_derived_and_attested_by_checksum():
    run = [s for s in _steps() if s.get("name") == "subjects from release_paths.py"][0]["run"]
    assert "python3 src/tools/release_paths.py --root tagged --attest-subjects" in run
    assert '(cd tagged && sha256sum -- "${subjects[@]}")' in run
    attest = _steps()[-1]
    assert attest["with"] == {"subject-checksums": "${{ runner.temp }}/subjects.sha256"}


def test_the_tools_dependencies_are_installed_before_the_derivation():
    names = [s.get("name") or s.get("uses") for s in _steps()]
    install = names.index("install the tools' dependencies")
    assert names.index("actions/setup-python@v6") < install < names.index("subjects from release_paths.py")
    assert _steps()[install]["run"] == "pip install -r src/requirements-dev.txt -c src/constraints.txt"


def test_the_derivation_needs_pandas():
    # Why the install step exists: without pandas, export_aggregated.py exits 2
    # on import and the derivation stops (the first run on GitHub, v1.15.5).
    code = ("import runpy, sys; sys.modules['pandas'] = None; "
            f"sys.argv = ['release_paths.py', '--attest-subjects']; "
            f"runpy.run_path({str(ROOT / 'tools' / 'release_paths.py')!r}, run_name='__main__')")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 2
    assert "export_aggregated.py: exits on import (2)" in r.stderr


def test_no_expression_is_expanded_inside_a_shell_script():
    for step in _steps():
        assert "${{" not in step.get("run", ""), step.get("name")


# ---- the subjects -------------------------------------------------------------

def test_the_subjects_are_the_registry_the_exports_the_copies_and_the_manifest():
    assert release_paths.attest_subjects(release_paths.derive(ROOT)) == SUBJECTS


def test_cli_prints_the_subjects_and_they_all_exist():
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "release_paths.py"),
                        "--attest-subjects"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == SUBJECTS


def test_a_new_export_is_attested_without_a_second_list():
    paths = {"iso3166.json": "step 1: bumped site registry-meta-version",
             "iso3166.xml": "step 2: tools/export_csv.py",
             "docs/STATE.md": "step 2: tools/gen_state_doc.py",
             "VERSION": "step 1: bumped site version-file"}
    assert release_paths.attest_subjects(paths) == ["iso3166.json", "iso3166.xml"]


def test_a_missing_subject_fails(tmp_path):
    (tmp_path / "iso3166.json").write_text("{}\n")
    problems = release_paths.subject_problems(tmp_path, ["iso3166.json", "iso3166.csv"])
    assert problems == ["registry_release.json: required subject not derived",
                        f"iso3166.csv: missing under {tmp_path}"]


# ---- release.sh ---------------------------------------------------------------

def test_release_sh_polls_the_attest_workflow():
    block = RELEASE[RELEASE.index("POLLED_WORKFLOWS=("):]
    block = block[:block.index(")")]
    assert '"validate.yml"' in block and '"attest-release.yml"' in block
    assert 'grep -v -E \'^(monitor|fetch|refresh|update|schedule)\'' in RELEASE


def _block() -> str:
    begin = RELEASE.index("# BEGIN attest-verify")
    return RELEASE[begin:RELEASE.index("# END attest-verify")]


def test_the_block_sits_between_step_6_and_step_7():
    assert (RELEASE.index('step "6/7 GitHub release"') < RELEASE.index("# BEGIN attest-verify")
            < RELEASE.index('step "7/7 verification report"'))
    assert '--attestation "$ATTEST_RESULT"' in RELEASE


FAKE_GH = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$GH_LOG"
case "$1 $2" in
  "run list") printf '%s' "${FAKE_RUN:-}"; [ -n "${FAKE_RUN:-}" ] && echo ;;
  "attestation verify") exit "${FAKE_VERIFY_RC:-0}" ;;
esac
"""
URL = "https://github.com/slimissa/iso3166/actions/runs/99"


@pytest.fixture
def scratch(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    for f in ("iso3166.json", "registry_release.json"):
        (repo / f).write_text(f'{{"file": "{f}"}}\n')
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-qm", "x"], check=True)
    subprocess.run([*git, "tag", "v9.9.9"], check=True)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text(FAKE_GH)
    gh.chmod(0o755)
    nap = bin_dir / "sleep"   # the poll's sleep returns at once
    nap.write_text("#!/bin/sh\nexit 0\n")
    nap.chmod(0o755)
    return tmp_path, repo, bin_dir


def run_block(scratch, dry_run="0", run="", verify_rc="0"):
    tmp, repo, bin_dir = scratch
    rel_tmp = tmp / "rt"
    rel_tmp.mkdir(exist_ok=True)
    log = tmp / "gh.log"
    log.write_text("")
    script = ("die() { printf 'ERROR: %s\\n' \"$*\" >&2; exit 1; }\n"
              "step() { printf '\\n=== %s ===\\n' \"$*\"; }\n" + _block()
              + 'echo "RESULT=$ATTEST_RESULT"\n')
    env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
               GH_LOG=str(log), FAKE_RUN=run, FAKE_VERIFY_RC=verify_rc,
               VERSION="9.9.9", DRY_RUN=dry_run, RELEASE_TMP=str(rel_tmp),
               ATTEST_POLL_INTERVAL="1", ATTEST_POLL_MAX="3", ATTEST_START_TIMEOUT="2")
    r = subprocess.run(["bash", "-c", "set -euo pipefail\n" + script], cwd=repo,
                       capture_output=True, text=True, env=env)
    return r, log.read_text().splitlines()


def test_dry_run_prints_what_it_would_wait_for_and_verify(scratch):
    r, calls = run_block(scratch, dry_run="1")
    assert r.returncode == 0, r.stderr
    assert calls == []
    assert r.stdout.splitlines()[:3] == [
        "  would wait for the attest-release run (event release) on v9.9.9, at most 3s",
        "  would verify: gh attestation verify <iso3166.json at v9.9.9> --repo slimissa/iso3166"
        " --signer-workflow slimissa/iso3166/.github/workflows/attest-release.yml",
        "  would verify: gh attestation verify <registry_release.json at v9.9.9> --repo slimissa/iso3166"
        " --signer-workflow slimissa/iso3166/.github/workflows/attest-release.yml",
    ]


def test_a_green_run_then_both_files_verify(scratch):
    r, calls = run_block(scratch, run=f"completed|success|{URL}")
    assert r.returncode == 0, r.stderr
    assert calls[0].startswith("run list --workflow attest-release.yml --event release --limit 20")
    sha = subprocess.run(["git", "-C", str(scratch[1]), "rev-list", "-n1", "v9.9.9"],
                         capture_output=True, text=True).stdout.strip()
    assert f'select(.headSha == "{sha}" and .event == "release" and .workflowName == "attest-release")' in calls[0]
    verify = [c for c in calls if c.startswith("attestation verify")]
    assert [c.split()[2].rsplit("/", 1)[1] for c in verify] == ["iso3166.json", "registry_release.json"]
    assert all(c.endswith("--repo slimissa/iso3166 --signer-workflow "
                          "slimissa/iso3166/.github/workflows/attest-release.yml") for c in verify)
    assert (scratch[0] / "rt" / "attest" / "iso3166.json").read_text() == '{"file": "iso3166.json"}\n'
    assert (f"RESULT=verified iso3166.json registry_release.json at v9.9.9 with "
            f"gh attestation verify --repo slimissa/iso3166 --signer-workflow "
            f"slimissa/iso3166/.github/workflows/attest-release.yml (run {URL})") in r.stdout


@pytest.mark.parametrize("run, verify_rc, reason", [
    (f"completed|failure|{URL}", "0", "the attest-release run concluded 'failure'"),
    ("", "0", "no attest-release run for v9.9.9 appeared within 2s"),
    (f"in_progress|pending|{URL}", "0", "the attest-release run did not complete within 3s"),
    (f"completed|success|{URL}", "1", "gh attestation verify failed for iso3166.json"),
], ids=["run-failed", "no-run", "never-completes", "verify-fails"])
def test_a_failure_dies_with_the_run_url_and_the_re_attest_command(scratch, run, verify_rc, reason):
    r, _ = run_block(scratch, run=run, verify_rc=verify_rc)
    assert r.returncode == 1
    assert f"ERROR: attestation of v9.9.9: {reason}" in r.stderr
    assert "attest again with: gh workflow run attest-release.yml -f tag=v9.9.9" in r.stderr
    assert "(the tag is not moved)" in r.stderr
    url = URL if run else "https://github.com/slimissa/iso3166/actions/workflows/attest-release.yml"
    assert f"run: {url};" in r.stderr
    assert "git tag" not in _block() and "git push" not in _block()


# ---- the verification report --------------------------------------------------

def test_the_report_records_the_attestation(tmp_path):
    import write_verification_report as w
    rows = [(0, "python3 tools/validate.py")]
    text = w.render("9.9.9", "a" * 40, "v9.9.9", "2026-12-23", "validate.yml attest-release.yml",
                    rows, "b" * 64, "/tmp/gate.log", "verified iso3166.json registry_release.json")
    assert "Attestation: verified iso3166.json registry_release.json\n" in text
    assert "Attestation: not recorded\n" in w.render(
        "9.9.9", "a" * 40, "v9.9.9", "2026-12-23", "validate.yml", rows, "b" * 64, "/tmp/g")


# ---- preflight: the GitHub CLI can verify ---------------------------------------

def _gh_block() -> str:
    return RELEASE[RELEASE.index("# BEGIN gh-attestation"):RELEASE.index("# END gh-attestation")]


def test_the_gh_check_is_in_preflight_before_anything_is_tagged():
    assert (RELEASE.index('step "0/7 preflight"') < RELEASE.index("# BEGIN gh-attestation")
            < RELEASE.index('step "1/7')
            < RELEASE.index("# BEGIN attest-verify"))


def _run_gh_block(tmp_path, help_text, help_rc, dry_run):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "gh").write_text(
        "#!/usr/bin/env bash\n"
        'case "$1" in\n'
        '  --version) echo "gh version 2.45.0 (2025-07-18)" ;;\n'
        f'  attestation) printf %s {help_text!r}; exit {help_rc} ;;\n'
        "esac\n")
    (bindir / "gh").chmod(0o755)
    script = ("set -euo pipefail\n"
              "die() { printf 'ERROR: %s\\n' \"$*\" >&2; exit 1; }\n"
              f"DRY_RUN={dry_run}\n" + _gh_block())
    env = dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}")
    return subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=env)


HELP = "Verify an artifact\n  --signer-workflow string   Workflow that signed\n"


@pytest.mark.parametrize("dry_run", ["0", "1"])
def test_a_gh_that_can_verify_passes(tmp_path, dry_run):
    r = _run_gh_block(tmp_path, HELP, 0, dry_run)
    assert r.returncode == 0, r.stderr
    assert "gh: attestation verify --signer-workflow available" in r.stdout


@pytest.mark.parametrize("help_text, help_rc", [("", 1), ("Verify an artifact\n  --repo string\n", 0)],
                         ids=["no-subcommand", "no-signer-flag"])
def test_an_old_gh_stops_a_real_run_and_warns_a_dry_run(tmp_path, help_text, help_rc):
    (tmp_path / "real").mkdir()
    (tmp_path / "dry").mkdir()
    real = _run_gh_block(tmp_path / "real", help_text, help_rc, "0")
    assert real.returncode == 1
    assert "gh 2.45.0 has no 'gh attestation verify --signer-workflow' (GitHub CLI 2.49 or later)" in real.stderr
    dry = _run_gh_block(tmp_path / "dry", help_text, help_rc, "1")
    assert dry.returncode == 0
    assert "WARN: gh 2.45.0 has no" in dry.stdout and "a real run stops here" in dry.stdout
