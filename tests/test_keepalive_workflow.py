"""scheduled-keepalive.yml: monthly, enables every scheduled workflow.

Pinned by parsing the YAML: the triggers (a monthly cron and manual
dispatch, nothing else), the one job and its only permission (actions:
write), the enable call (gh api -X PUT .../actions/workflows/<file>/enable),
no commit and no push, and that release.sh exempts it by its name. The list
it enables is derived from the files with `grep -l -E '^  schedule:'`; this
test applies the same pattern to every workflow file and requires it to
select exactly the files whose parsed `on:` has `schedule`, itself included.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
WORKFLOW = WORKFLOWS / "scheduled-keepalive.yml"
TEXT = WORKFLOW.read_text(encoding="utf-8")
DOC = yaml.safe_load(TEXT)
ON = DOC.get("on", DOC.get(True))
STEPS = DOC["jobs"]["enable"]["steps"]
RUN = next(s["run"] for s in STEPS if "run" in s)
RELEASE = (ROOT / "scripts" / "release.sh").read_text(encoding="utf-8")
SELECT = "grep -l -E '^  schedule:' .github/workflows/*.yml"


def _on(path: Path):
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    return doc.get("on", doc.get(True))


def scheduled_by_yaml() -> set[str]:
    return {p.name for p in WORKFLOWS.glob("*.yml")
            if isinstance(_on(p), dict) and "schedule" in _on(p)}


def selected_by_pattern() -> set[str]:
    pattern = re.compile(r"^  schedule:", re.M)
    return {p.name for p in WORKFLOWS.glob("*.yml")
            if pattern.search(p.read_text(encoding="utf-8"))}


def test_monthly_and_manual_only():
    assert set(ON) == {"schedule", "workflow_dispatch"}
    (cron,) = [c["cron"] for c in ON["schedule"]]
    minute, hour, dom, month, dow = cron.split()
    assert re.fullmatch(r"\d+", minute) and re.fullmatch(r"\d+", hour)
    assert re.fullmatch(r"([1-9]|1\d|2[0-8])", dom), "a day every month has"
    assert (month, dow) == ("*", "*"), "monthly"


def test_permissions_are_actions_write_on_the_job_only():
    assert DOC["permissions"] == {}
    assert list(DOC["jobs"]) == ["enable"]
    assert DOC["jobs"]["enable"]["permissions"] == {"actions": "write"}


def test_the_list_is_derived_from_the_files():
    assert SELECT in RUN
    assert selected_by_pattern() == scheduled_by_yaml()


def test_every_scheduled_workflow_is_covered_itself_included():
    covered = selected_by_pattern()
    assert {"scheduled-checks.yml", "scheduled-scorecard.yml",
            "scheduled-keepalive.yml"} <= covered
    assert scheduled_by_yaml() <= covered


def test_it_enables_through_the_rest_endpoint_and_prints_each_result():
    assert 'gh api -X PUT "repos/$REPO/actions/workflows/$name/enable"' in RUN
    assert 'echo "enabled: $name"' in RUN and 'echo "FAILED: $name: $out"' in RUN
    env = next(s["env"] for s in STEPS if "run" in s)
    assert env == {"GH_TOKEN": "${{ github.token }}", "REPO": "${{ github.repository }}"}


def test_no_commit_no_push():
    for word in ("git commit", "git push", "contents: write"):
        assert word not in TEXT
    checkout = next(s for s in STEPS if s.get("uses", "").startswith("actions/checkout@"))
    assert checkout["with"] == {"persist-credentials": False}


def test_release_sh_exempts_it_by_name():
    m = re.search(r"grep -v -E '\^\(([^)]*)\)'", RELEASE)
    assert m and "schedule" in m.group(1).split("|")
    polled = re.search(r"POLLED_WORKFLOWS=\(([^)]*)\)", RELEASE).group(1)
    assert "scheduled-keepalive" not in polled
