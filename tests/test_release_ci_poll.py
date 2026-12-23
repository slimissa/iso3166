"""Both CI polls of release.sh count only push runs of validate (Rule 32).

Preflight (CI on HEAD must be green) and step 4 (wait for CI on the release
commit) select runs from `gh run list`. Selecting by headSha alone counts a
run of any trigger or workflow on that commit: a pull_request or scheduled
run, or another workflow, could turn a green release red or a red one
green. Each poll must ask gh for the event and workflowName fields and keep
only event == "push" and workflowName == "validate".
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELEASE_SH = ROOT / "scripts" / "release.sh"
VALIDATE_YML = ROOT / ".github" / "workflows" / "validate.yml"

FILTER = re.compile(
    r'select\(\.headSha == \\"\$(?P<sha>[A-Z_]+)\\" and \.event == \\"push\\" '
    r'and \.workflowName == \\"validate\\"\)')


def gh_run_list_calls(text: str) -> list[str]:
    """Each `gh run list ...` command, continuation lines joined."""
    joined = re.sub(r"\\\n\s*", " ", text)
    return [m.group(0) for m in re.finditer(r"gh run list[^\n]*", joined)
            if not m.group(0).rstrip().endswith("`")]  # skip prose in comments


# The preflight line of Rule 35 reads the scheduled workflow; it waits for
# nothing and decides nothing, so it is not one of the two CI polls.
SCHEDULED_QUERY = "gh run list --workflow scheduled-checks.yml"
# The attestation poll after step 6 waits for the release's attest-release run
# (Rule 32 amendment): it keeps only release runs of that workflow on the tag.
ATTEST_QUERY = 'gh run list --workflow "$ATTEST_WORKFLOW.yml" --event release'
ATTEST_FILTER = (r'select(.headSha == \"$ATTEST_SHA\" and .event == \"release\" '
                 r'and .workflowName == \"$ATTEST_WORKFLOW\")')


def poll_problems(text: str) -> list[str]:
    calls = [c for c in gh_run_list_calls(text)
             if "--jq" in c and not c.startswith((SCHEDULED_QUERY, ATTEST_QUERY))]
    problems = []
    if len(calls) != 2:
        problems.append(f"expected 2 gh run list polls (preflight, step 4), found {len(calls)}")
    shas = []
    for c in calls:
        fields = re.search(r"--json (\S+)", c)
        have = set(fields.group(1).split(",")) if fields else set()
        for f in ("headSha", "event", "workflowName"):
            if f not in have:
                problems.append(f"poll does not request {f}: {c[:120]}")
        m = FILTER.search(c)
        if not m:
            problems.append(f"poll does not filter on push runs of validate: {c[:160]}")
        else:
            shas.append(m.group("sha"))
    if shas and sorted(shas) != ["LOCAL_SHA", "RELEASE_SHA"]:
        problems.append(f"the polls select {shas}, expected LOCAL_SHA and RELEASE_SHA")
    return problems


def test_both_polls_count_only_push_runs_of_validate():
    assert poll_problems(RELEASE_SH.read_text(encoding="utf-8")) == []


def test_the_old_headsha_only_filter_is_caught():
    old = RELEASE_SH.read_text(encoding="utf-8").replace(
        ' and .event == \\"push\\" and .workflowName == \\"validate\\")', ")")
    problems = poll_problems(old)
    assert sum("does not filter on push runs of validate" in p for p in problems) == 2


def test_the_workflow_is_named_validate_and_runs_on_push():
    text = VALIDATE_YML.read_text(encoding="utf-8")
    assert re.search(r"^name: validate$", text, re.M)
    on = text[text.index("\non:"):text.index("\njobs:")]
    assert re.search(r"^  push:$", on, re.M), "validate.yml lost its push trigger"


def test_the_scheduled_query_is_the_only_other_run_list_call():
    calls = [c for c in gh_run_list_calls(RELEASE_SH.read_text(encoding="utf-8")) if "--jq" in c]
    assert sum(c.startswith(SCHEDULED_QUERY) for c in calls) == 1
    assert sum(c.startswith(ATTEST_QUERY) for c in calls) == 1
    assert len(calls) == 4


def test_the_attestation_poll_counts_only_release_runs_of_attest_release():
    text = RELEASE_SH.read_text(encoding="utf-8")
    (call,) = [c for c in gh_run_list_calls(text) if c.startswith(ATTEST_QUERY)]
    assert ATTEST_FILTER in call
    assert 'ATTEST_WORKFLOW="attest-release"' in text
    fields = set(re.search(r"--json (\S+)", call).group(1).split(","))
    assert {"headSha", "event", "workflowName", "status", "conclusion", "url"} <= fields
