"""tools/scheduled_escalate.py and the escalate job, offline.

The tool decides what a scheduled-checks run does to the one issue titled
"Scheduled checks failing" (upsert, close or none) and writes its text. The
workflow's escalate step is run for real here against a fake `gh` on PATH, so
the shell that turns a decision into gh calls is tested without the network.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "scheduled_escalate.py"
WORKFLOW = ROOT / ".github" / "workflows" / "scheduled-checks.yml"
sys.path.insert(0, str(ROOT / "tools"))
import scheduled_escalate as esc  # noqa: E402

URL = "https://github.com/slimissa/iso3166/actions/runs/42"
JOBS = ["freshness-lookahead", "iso4217-tag-pinned", "iso4217-content-drift",
        "list-one-drift", "consumers-current", "audit-rust", "audit-python",
        "audit-go", "audit-js"]


def needs(**results):
    """Every job green unless named; consumers-current=('success', '1') sets rc."""
    out = {}
    for job in JOBS:
        value = results.get(job.replace("-", "_"), "success")
        result, rc = value if isinstance(value, tuple) else (value, None)
        out[job] = {"result": result, "outputs": {} if rc is None else {"rc": rc}}
    return out


# ---- the decision table -------------------------------------------------

@pytest.mark.parametrize("event", ["workflow_dispatch", "push"])
@pytest.mark.parametrize("issue_open", [False, True])
def test_a_manual_run_never_touches_issues(event, issue_open):
    assert esc.decide(needs(audit_go="failure"), event, URL, issue_open) == ("none", "")
    assert esc.decide(needs(), event, URL, issue_open) == ("none", "")


@pytest.mark.parametrize("issue_open", [False, True])
@pytest.mark.parametrize("result", ["failure", "cancelled"])
def test_a_failing_job_upserts_one_issue_listing_it(issue_open, result):
    decision, body = esc.decide(needs(iso4217_tag_pinned=result, audit_js="failure"),
                                "schedule", URL, issue_open)
    assert decision == "upsert"
    assert URL in body
    assert f"- `iso4217-tag-pinned` ({result})" in body
    assert "- `audit-js` (failure)" in body
    assert "audit-go" not in body and "Advisory" not in body


def test_consumers_current_alone_never_opens_an_issue():
    for c in ("failure", ("success", "1")):
        assert esc.decide(needs(consumers_current=c), "schedule", URL, False) == ("none", "")


def test_consumers_current_never_keeps_an_issue_open():
    decision, body = esc.decide(needs(consumers_current=("success", "1")), "schedule", URL, True)
    assert decision == "close"
    assert URL in body


def test_consumers_current_is_listed_as_advisory_next_to_a_real_failure():
    decision, body = esc.decide(needs(audit_rust="failure", consumers_current=("success", "1")),
                                "schedule", URL, True)
    assert decision == "upsert"
    failing, advisory = body.split("Advisory (does not open or keep this issue):")
    assert "`audit-rust` (failure)" in failing and "consumers-current" not in failing
    assert "- `consumers-current` (exit 1)" in advisory


def test_all_green_closes_an_open_issue_naming_the_run():
    assert esc.decide(needs(), "schedule", URL, True) == (
        "close", f"Every non-advisory scheduled check passed in {URL}; closing (Rule 35).\n")


def test_all_green_without_an_issue_does_nothing():
    assert esc.decide(needs(), "schedule", URL, False) == ("none", "")


def test_a_skipped_job_neither_opens_nor_closes():
    assert esc.decide(needs(audit_go="skipped"), "schedule", URL, True) == ("none", "")
    assert esc.decide(needs(audit_go="skipped"), "schedule", URL, False) == ("none", "")


def test_a_non_zero_rc_output_is_a_failure_for_any_job():
    decision, body = esc.decide(needs(list_one_drift=("success", "1")), "schedule", URL, False)
    assert decision == "upsert" and "- `list-one-drift` (exit 1)" in body


@pytest.mark.parametrize("bad", [{}, {"audit-go": {"result": "neutral"}}, {"audit-go": "failure"}])
def test_bad_needs_are_input_errors(bad):
    with pytest.raises(esc.InputError):
        esc.decide(bad, "schedule", URL, False)


# ---- the command line ---------------------------------------------------

def run_tool(tmp_path, data, event="schedule", issue_body=None):
    nf = tmp_path / "needs.json"
    nf.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    out = tmp_path / "body.md"
    cmd = [sys.executable, str(TOOL), "--needs", str(nf), "--event", event,
           "--run-url", URL, "--body-out", str(out)]
    if issue_body is not None:
        ib = tmp_path / "issue.md"
        ib.write_text(issue_body, encoding="utf-8")
        cmd += ["--issue-body", str(ib)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r, (out.read_text(encoding="utf-8") if out.exists() else None)


def test_cli_prints_the_decision_alone_and_writes_the_body(tmp_path):
    r, body = run_tool(tmp_path, needs(audit_python="failure"))
    assert (r.returncode, r.stdout) == (0, "upsert\n")
    assert body.startswith(esc.MARKER) and "`audit-python` (failure)" in body
    r, body = run_tool(tmp_path, needs(), issue_body="")   # an open issue with an empty body
    assert (r.returncode, r.stdout) == (0, "close\n")
    r, body = run_tool(tmp_path, needs(audit_python="failure"), event="workflow_dispatch")
    assert (r.returncode, r.stdout, body) == (0, "none\n", "")


@pytest.mark.parametrize("data", ["not json", json.dumps({"audit-go": {"result": "neutral"}})])
def test_cli_bad_input_exits_2(tmp_path, data):
    r, _ = run_tool(tmp_path, data)
    assert r.returncode == 2 and r.stderr.startswith("error: ")


# ---- the workflow step, against a fake gh -------------------------------

FAKE_GH = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$GH_LOG"
case "$1 $2" in
  "issue list") printf '%s\\n' "${FAKE_OPEN:-}" ;;
  "issue view") printf 'old body\\n' ;;
esac
"""


def _step() -> str:
    doc = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return [s for s in doc["jobs"]["escalate"]["steps"] if "run" in s][-1]["run"]


def run_step(tmp_path, data, event="schedule", open_issue=""):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text(FAKE_GH, encoding="utf-8")
    gh.chmod(0o755)
    (bin_dir / "python3").symlink_to(sys.executable)
    log, summary = tmp_path / "gh.log", tmp_path / "summary.md"
    log.write_text("")
    env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
               GH_LOG=str(log), FAKE_OPEN=open_issue, NEEDS=json.dumps(data),
               EVENT=event, RUN_URL=URL, TITLE=esc.TITLE, RUNNER_TEMP=str(tmp_path),
               GITHUB_STEP_SUMMARY=str(summary))
    r = subprocess.run(["bash", "-eo", "pipefail", "-c", _step()], cwd=ROOT,
                       capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    calls = [c.split(" --")[0] for c in log.read_text().splitlines()]
    return calls, summary.read_text()


def test_step_a_failure_with_no_open_issue_creates_it(tmp_path):
    calls, summary = run_step(tmp_path, needs(audit_go="failure"))
    assert calls == ["issue list", "issue create"]
    assert summary == "escalate: upsert\n"
    raw = (tmp_path / "gh.log").read_text()
    assert f"issue create --title {esc.TITLE} --body-file {tmp_path}/body.md" in raw
    assert "`audit-go` (failure)" in (tmp_path / "body.md").read_text()


def test_step_a_failure_with_an_open_issue_comments_on_it(tmp_path):
    calls, summary = run_step(tmp_path, needs(audit_go="failure"), open_issue="7")
    assert calls == ["issue list", "issue view 7", "issue comment 7"]
    assert summary == "escalate: upsert (issue #7)\n"


def test_step_a_green_run_comments_then_closes(tmp_path):
    calls, summary = run_step(tmp_path, needs(), open_issue="7")
    assert calls == ["issue list", "issue view 7", "issue comment 7", "issue close 7"]
    assert summary == "escalate: close (issue #7)\n"


def test_step_a_manual_run_makes_no_gh_call(tmp_path):
    calls, summary = run_step(tmp_path, needs(audit_go="failure"), event="workflow_dispatch",
                              open_issue="7")
    assert calls == []
    assert summary == "escalate: none\n"
