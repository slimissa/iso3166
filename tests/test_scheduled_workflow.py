"""The scheduled workflow: advisory network checks, off the release path (Rule 35).

.github/workflows/scheduled-checks.yml runs the checks that can turn red
without a commit (upstream drift, advisories, review dates ahead) on a
schedule. These tests parse it offline and pin its triggers, permissions,
jobs and commands, and prove with release.sh's own check_workflows_covered
that a release never polls it.
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "scheduled-checks.yml"
RELEASE_SH = ROOT / "scripts" / "release.sh"
TEXT = WORKFLOW.read_text(encoding="utf-8")
DOC = yaml.safe_load(TEXT)

COMMANDS = {
    "freshness-lookahead":
        """python3 tools/check_snapshot_freshness.py --today "$(date -u -d '+30 days' +%F)\"""",
    "iso4217-tag-pinned": "python3 tools/gen_iso4217_snapshot.py --check --at-tag",
    "iso4217-content-drift": "python3 tools/gen_iso4217_snapshot.py --check --at-latest",
    "list-one-drift": "python3 tools/check_list_one_upstream.py",
    "consumers-current": "python3 tools/check_consumers_current.py",
    "audit-rust": "cargo audit",
    "audit-python": "pip-audit -r requirements-dev.txt --strict",
    "audit-go": '"$(go env GOPATH)/bin/govulncheck" ./...',
    "audit-js": "npm audit --omit=dev",
}
WORKDIR = {"audit-rust": "wrappers/rust", "audit-go": "wrappers/go",
           "audit-js": "wrappers/javascript"}


def _on():
    # YAML 1.1 reads the bare key `on` as True.
    return DOC.get("on", DOC.get(True))


def _check_step(job):
    """The step that runs the job's check: the last one with `run`."""
    return [s for s in DOC["jobs"][job]["steps"] if "run" in s][-1]


def test_triggers_are_the_schedule_and_manual_dispatch_only():
    on = _on()
    assert set(on) == {"schedule", "workflow_dispatch"}
    assert on["schedule"] == [{"cron": "41 5 * * *"}]
    assert not on["workflow_dispatch"]


def test_read_only_by_default_no_secrets_no_pushes():
    assert DOC["permissions"] == {"contents": "read"}
    assert "secrets." not in TEXT
    for word in ("git push", "git commit"):
        assert word not in TEXT


def test_only_escalate_gains_a_write_permission_and_it_is_issues():
    for name, job in DOC["jobs"].items():
        if name == "escalate":
            assert job["permissions"] == {"contents": "read", "issues": "write"}
        else:
            assert "permissions" not in job, name
    writes = {name for name, job in DOC["jobs"].items()
              for level in (job.get("permissions") or {}).values() if level == "write"}
    assert writes == {"escalate"}


def test_the_escalate_job():
    job = DOC["jobs"]["escalate"]
    assert list(DOC["jobs"])[-1] == "escalate"
    assert job["needs"] == list(COMMANDS), "escalate needs every other job, in order"
    assert job["if"] == "always()"
    assert job["env"]["TITLE"] == "Scheduled checks failing"
    assert job["env"]["NEEDS"] == "${{ toJSON(needs) }}"
    assert job["env"]["GH_TOKEN"] == "${{ github.token }}"
    run = [s for s in job["steps"] if "run" in s][-1]["run"]
    assert "python3 tools/scheduled_escalate.py" in run
    assert 'if [ "$EVENT" = schedule ]; then' in run
    for cmd in ("gh issue create", "gh issue comment", "gh issue close"):
        assert cmd in run
    # gh issue appears nowhere else in the workflow.
    others = TEXT.split("\n  escalate:\n", 1)[0]
    assert "gh issue" not in others and "issues:" not in others


def test_the_tool_and_the_workflow_agree_on_the_title():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "scheduled_escalate", ROOT / "tools" / "scheduled_escalate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert DOC["jobs"]["escalate"]["env"]["TITLE"] == mod.TITLE
    assert mod.ADVISORY == {"consumers-current"}


def test_consumers_current_exports_its_exit_code():
    job = DOC["jobs"]["consumers-current"]
    assert job["outputs"] == {"rc": "${{ steps.check.outputs.rc }}"}
    step = _check_step("consumers-current")
    assert step["id"] == "check"
    assert 'echo "rc=$rc" >> "$GITHUB_OUTPUT"' in step["run"]


def test_the_jobs_and_their_commands():
    assert list(DOC["jobs"]) == [*COMMANDS, "escalate"]
    # Only a consumer's lag, which this repository cannot fix, may fail
    # without failing the run (Rule 35).
    lenient = {j for j, body in DOC["jobs"].items() if body.get("continue-on-error")}
    assert lenient == {"consumers-current"}, lenient
    for job, cmd in COMMANDS.items():
        step = _check_step(job)
        lines = [l.strip() for l in step["run"].splitlines()]
        assert any(l.startswith(cmd + " >") for l in lines), (job, step["run"])
        assert step.get("working-directory") == WORKDIR.get(job), job


def test_each_job_writes_one_summary_line_and_keeps_the_exit_code():
    for job in COMMANDS:
        run = _check_step(job)["run"]
        assert run.count('>> "$GITHUB_STEP_SUMMARY"') == 1, job
        assert f'echo "{job}: $result: $last"' in run, job
        assert run.rstrip().endswith('exit "$rc"'), job
        assert "|" not in run.replace("||", ""), f"{job}: no pipe (Rule 27)"


def test_the_summary_block_runs(tmp_path):
    """Run one job's block for real with a stub check: one line, the exit code."""
    run = _check_step("consumers-current")["run"].replace(
        COMMANDS["consumers-current"], "{ printf '  [BEHIND] X\\n===\\n\\n'; false; }")
    summary = tmp_path / "summary.md"
    env = dict(os.environ, RUNNER_TEMP=str(tmp_path), GITHUB_STEP_SUMMARY=str(summary))
    r = subprocess.run(["bash", "-e", "-c", run], capture_output=True, text=True, env=env)
    assert r.returncode == 1
    assert summary.read_text() == "consumers-current: FAILED (exit 1):   [BEHIND] X\n"


def test_actions_are_pinned_as_in_validate():
    validate = (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
    pinned = set(re.findall(r"uses: (\S+)", validate))
    used = set(re.findall(r"uses: (\S+)", TEXT))
    assert used and used <= pinned, used - pinned


def test_the_header_says_advisory_email_and_the_60_day_rule():
    header = TEXT.split("\nname:", 1)[0]
    flat = " ".join(header.replace("#", " ").split())
    assert "Advisory, never a release gate (Rule 35)" in flat
    assert "A failed run emails the maintainer" in flat
    assert "A manual run never touches issues" in flat
    assert "GitHub disables a scheduled workflow after 60 days without repository activity" in flat


def _covered_function() -> str:
    text = RELEASE_SH.read_text(encoding="utf-8")
    start = text.index("check_workflows_covered() {")
    return text[start:text.index("\n}\n", start) + 3]


def _polled() -> list[str]:
    text = RELEASE_SH.read_text(encoding="utf-8")
    block = re.search(r"POLLED_WORKFLOWS=\(\n(.*?)\n\)", text, re.S).group(1)
    return re.findall(r'"([^"]+)"', block)


def test_release_sh_exempts_the_file_and_does_not_poll_it(tmp_path):
    """check_workflows_covered, read from release.sh, passes with the file present."""
    assert WORKFLOW.name not in _polled()
    wf = tmp_path / ".github" / "workflows"
    wf.mkdir(parents=True)
    for name in ("validate.yml", WORKFLOW.name):
        (wf / name).write_text("name: x\n", encoding="utf-8")
    polled = " ".join(f'"{p}"' for p in _polled())
    script = ("set -euo pipefail\ndie() { printf 'ERROR: %s\\n' \"$*\" >&2; exit 1; }\n"
              f"POLLED_WORKFLOWS=({polled})\n" + _covered_function()
              + "check_workflows_covered\necho covered\n")
    r = subprocess.run(["bash", "-c", script], capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 0 and r.stdout == "covered\n", r.stdout + r.stderr
    # The same function stops on a workflow it neither polls nor exempts.
    (wf / "nightly.yml").write_text("name: x\n", encoding="utf-8")
    r = subprocess.run(["bash", "-c", script], capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 1 and "nightly.yml is not in POLLED_WORKFLOWS" in r.stderr
