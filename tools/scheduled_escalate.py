#!/usr/bin/env python3
"""
tools/scheduled_escalate.py

Decide what a scheduled-checks run does to the one issue that tracks failing
scheduled checks, and write that issue's text. The decision is made here, in
code the test suite runs offline; the workflow's `escalate` job only fetches
the open issue and runs the `gh` command the decision names (Rule 35).
Modelled on Exchange Calendar's tools/cargo_audit_escalate.py.

Inputs
------
  --needs FILE       the JSON of `${{ toJSON(needs) }}`: one object per job,
                     {"result": success|failure|cancelled|skipped,
                      "outputs": {...}}. A job whose outputs carry "rc" other
                     than "0" failed even when its result is success: that
                     is how a continue-on-error job (consumers-current)
                     reports its check's exit code.
  --event NAME       github.event_name
  --run-url URL      the run's URL
  --issue-body FILE  the open issue's body. Given only when an issue titled
                     TITLE is open; its presence is what this tool reads.
  --body-out FILE    where the issue text or the closing comment is written

Decision (printed alone on stdout)
----------------------------------
  event is not "schedule" (a manual run)              none
  a job other than an advisory one failed             upsert
  every non-advisory job succeeded, an issue is open  close
  anything else                                       none

A job failed when its result is failure or cancelled, or when its rc output
is non-zero. A skipped job is neither failed nor green: it never opens an
issue and it keeps an open one from closing. consumers-current is advisory: it
is listed, under its own heading, in the body of an issue that another job
opens or updates, and it never opens one or keeps one open.

upsert: the workflow creates the issue when none is open and comments on it
otherwise, with --body-out as the text. close: the workflow comments with
--body-out, which names the green run, then closes the issue.

Exit codes
----------
  0  decided
  2  usage error or unreadable input (bad JSON, an unknown job result)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

TITLE = "Scheduled checks failing"
ADVISORY = frozenset({"consumers-current"})
RESULTS = frozenset({"success", "failure", "cancelled", "skipped"})
MARKER = "<!-- scheduled-escalate -->"


class InputError(Exception):
    pass


def status(job: str, entry: Any) -> str:
    """failure, success or skipped for one job of `needs`."""
    if not isinstance(entry, dict) or entry.get("result") not in RESULTS:
        raise InputError(f"needs.{job}: result is not one of {sorted(RESULTS)}: {entry!r}")
    result = entry["result"]
    rc = (entry.get("outputs") or {}).get("rc")
    if result in ("failure", "cancelled"):
        return "failure"
    if result == "skipped":
        return "skipped"
    if rc not in (None, "", "0"):
        return "failure"
    return "success"


def _label(job: str, entry: dict[str, Any]) -> str:
    result = entry["result"]
    rc = (entry.get("outputs") or {}).get("rc")
    if result == "success" and rc not in (None, "", "0"):
        return f"`{job}` (exit {rc})"
    return f"`{job}` ({result})"


def decide(needs: dict[str, Any], event: str, run_url: str,
           issue_open: bool) -> tuple[str, str]:
    """(decision, text) for one run."""
    if not isinstance(needs, dict) or not needs:
        raise InputError("needs: expected a non-empty object of jobs")
    states = {job: status(job, entry) for job, entry in needs.items()}
    if event != "schedule":
        return "none", ""
    failing = [j for j in needs if states[j] == "failure" and j not in ADVISORY]
    advisory = [j for j in needs if states[j] == "failure" and j in ADVISORY]
    required = [j for j in needs if j not in ADVISORY]
    if failing:
        lines = [MARKER, f"The scheduled checks failed in {run_url}.", "", "Failing:"]
        lines += [f"- {_label(j, needs[j])}" for j in failing]
        if advisory:
            lines += ["", "Advisory (does not open or keep this issue):"]
            lines += [f"- {_label(j, needs[j])}" for j in advisory]
        lines += ["", "Each failing scheduled run comments here; the next run in which "
                  "every non-advisory job passes closes this issue (Rule 35)."]
        return "upsert", "\n".join(lines) + "\n"
    if issue_open and all(states[j] == "success" for j in required):
        text = (f"Every non-advisory scheduled check passed in {run_url}; "
                "closing (Rule 35).\n")
        return "close", text
    return "none", ""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Decide the scheduled-checks issue action.")
    ap.add_argument("--needs", type=Path, required=True)
    ap.add_argument("--event", required=True)
    ap.add_argument("--run-url", required=True)
    ap.add_argument("--issue-body", type=Path)
    ap.add_argument("--body-out", type=Path, required=True)
    args = ap.parse_args(argv)
    try:
        try:
            needs = json.loads(args.needs.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise InputError(f"{args.needs}: {exc}") from exc
        if args.issue_body is not None and not args.issue_body.is_file():
            raise InputError(f"{args.issue_body}: not found")
        decision, text = decide(needs, args.event, args.run_url,
                                issue_open=args.issue_body is not None)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    args.body_out.write_text(text, encoding="utf-8")
    print(decision)
    return 0


if __name__ == "__main__":
    sys.exit(main())
