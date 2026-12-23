"""scheduled-scorecard.yml: OpenSSF Scorecard, weekly, SARIF to code scanning.

Pinned by parsing the YAML: the triggers (weekly cron and manual dispatch,
no push), the one job and its only permission (security-events: write, to
upload SARIF), the actions and their pins, results not published (so no
id-token and no badge), and that release.sh exempts it by its name.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "scheduled-scorecard.yml"
TEXT = WORKFLOW.read_text(encoding="utf-8")
DOC = yaml.safe_load(TEXT)
ON = DOC.get("on", DOC.get(True))
RELEASE = (ROOT / "scripts" / "release.sh").read_text(encoding="utf-8")


def test_weekly_and_manual_never_on_push():
    assert set(ON) == {"schedule", "workflow_dispatch"}
    (cron,) = [c["cron"] for c in ON["schedule"]]
    minute, hour, dom, month, dow = cron.split()
    assert (dom, month) == ("*", "*") and re.fullmatch(r"[0-6]", dow), "weekly"
    assert "push" not in ON and "pull_request" not in ON


def test_permissions_are_security_events_on_the_job_only():
    assert DOC["permissions"] == {}
    assert list(DOC["jobs"]) == ["analysis"]
    job = DOC["jobs"]["analysis"]
    assert job["permissions"] == {"security-events": "write"}
    assert all("id-token" not in (j.get("permissions") or {}) for j in DOC["jobs"].values())


def test_the_actions_and_the_sarif_upload():
    job = DOC["jobs"]["analysis"]
    assert job["if"] == "github.event.repository.default_branch == github.ref_name"
    assert "env" not in job and "env" not in DOC and "defaults" not in DOC
    steps = job["steps"]
    assert [s["uses"] for s in steps] == [
        "actions/checkout@v5", "ossf/scorecard-action@v2.6.0",
        "github/codeql-action/upload-sarif@v4"]
    assert steps[0]["with"] == {"persist-credentials": False}
    assert steps[1]["with"] == {"results_file": "results.sarif",
                                "results_format": "sarif", "publish_results": False}
    assert steps[2]["if"] == "always()"
    assert steps[2]["with"] == {"sarif_file": "results.sarif"}
    assert not any("run" in s for s in steps)


def _covered_function() -> str:
    start = RELEASE.index("check_workflows_covered() {")
    return RELEASE[start:RELEASE.index("\n}\n", start) + 3]


def test_release_sh_exempts_it_by_its_schedule_prefix(tmp_path):
    wf = tmp_path / ".github" / "workflows"
    wf.mkdir(parents=True)
    for name in (WORKFLOW.name, "validate.yml", "attest-release.yml", "scheduled-checks.yml"):
        (wf / name).write_text("name: x\n")
    polled = re.search(r"POLLED_WORKFLOWS=\(\n(.*?)\n\)", RELEASE, re.S).group(1)
    script = ("die() { echo \"$*\" >&2; exit 1; }\n"
              f"POLLED_WORKFLOWS=({polled})\n" + _covered_function() + "check_workflows_covered\n")
    r = subprocess.run(["bash", "-c", script], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "scheduled-scorecard" not in polled


def test_no_score_is_written_into_the_docs():
    for doc in ("README.md", "SECURITY.md", "docs/AUDIT.md"):
        text = (ROOT / doc).read_text(encoding="utf-8")
        assert not re.search(r"[Ss]corecard[^\n]{0,40}\b\d+(\.\d+)?\s*/\s*10\b", text), doc
        assert "api.scorecard.dev/projects" not in text, doc
