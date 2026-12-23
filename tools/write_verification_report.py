#!/usr/bin/env python3
"""Write docs/vX.Y.Z-verification.md with the evidence of the gate.

release.sh records every gate command and its exit code in a record file
(one `<exit code><TAB><command>` line per command) and keeps the gate's
output in a log. This tool turns them into the verification report:

  - the date, commit, tag, the CI workflows that were polled and the
    attestation result (--attestation, one line from release.sh);
  - "Gate commands:" and "Exit codes:", numbered the same, one per command
    that ran (the artifact freshness checks, then the gate);
  - the SHA-256 of the gate log, so that the log kept by the operator can be
    shown to be the one this report describes.

The report's own SHA-256 goes into a sibling file, `<report>.sha256`, in the
format `sha256sum -c` reads (run it from the repository root). It cannot sit
in the report, because the hash would change the report.

The tool records what happened; it does not judge. A non-zero exit code in
the record is written as it is and the Result line says FAIL.

A record SHORTER than the release script is refused too. The expected
length is computed from scripts/release.sh, never hardcoded:

    gate_count       indented `gate ...` lines (the gate)
    freshness_count  `"python3 tools/X.py --check"` entries of the
                     artifact-freshness block
    expected         gate_count + freshness_count

v1.12.3 shipped a report with 11 of 38 commands: the empty-record check
caught nothing, because 11 rows are not zero rows.

Exit codes: 0 = written; 2 = no evidence to record (record missing, empty
or shorter than release.sh), or release.sh unreadable.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

DEFAULT_RELEASE_SH = Path(__file__).resolve().parent.parent / "scripts" / "release.sh"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_record(path: Path) -> list[tuple[int, str]]:
    rows: list[tuple[int, str]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        code, _, cmd = raw.partition("\t")
        if not cmd or not code.strip().lstrip("-").isdigit():
            raise ValueError(f"malformed record line: {raw!r}")
        rows.append((int(code), cmd))
    return rows


def expected_rows(release_sh: Path) -> tuple[int, int]:
    """(gate_count, freshness_count) read from release.sh.

    Raises ValueError when either block cannot be found: a script this
    tool cannot read gives no basis for judging a record complete.
    """
    text = release_sh.read_text(encoding="utf-8")
    gate_count = len(re.findall(r"^[ \t]+gate[ \t]", text, re.M))
    if "# BEGIN artifact-freshness" not in text or \
            "# END artifact-freshness" not in text:
        raise ValueError("no '# BEGIN/END artifact-freshness' block")
    block = text.split("# BEGIN artifact-freshness", 1)[1].split(
        "# END artifact-freshness", 1)[0]
    freshness_count = len(re.findall(r'"python3 tools/[a-z_0-9]+\.py --check"',
                                     block))
    if gate_count == 0 or freshness_count == 0:
        raise ValueError(f"found {gate_count} gate lines and "
                         f"{freshness_count} freshness checks")
    return gate_count, freshness_count


def render(version: str, commit: str, tag: str, date: str, workflows: str,
           rows: list[tuple[int, str]], log_sha: str, log_path: str,
           attestation: str | None = None) -> str:
    failed = [r for r in rows if r[0] != 0]
    result = (f"PASS: all {len(rows)} commands exited 0" if not failed
              else f"FAIL: {len(failed)} of {len(rows)} commands exited non-zero")
    out = [
        f"# v{version} verification",
        "",
        f"Date: {date}",
        f"Commit: {commit}",
        f"Tag: {tag}",
        "",
        "## What changed",
        "",
        f"See the release notes for v{version} at",
        f"https://github.com/slimissa/iso3166/releases/tag/v{version}",
        "",
        "## CI at the tag",
        "",
        f"Workflows: {workflows}",
        "The release commit's CI completed green before the tag was pushed.",
        f"Attestation: {attestation or 'not recorded'}",
        "",
        "## Gate evidence",
        "",
        f"Result: {result}",
        f"Gate log SHA-256: {log_sha}",
        "",
        f"The gate log is `{log_path}` on the machine that ran the",
        "release. It is not committed; keep it, and compare its SHA-256 with",
        "the line above. The report's own SHA-256 is in the sibling file",
        f"`docs/v{version}-verification.md.sha256`.",
        "",
        "Gate commands:",
        "",
    ]
    out += [f"{i:>3}. {cmd}" for i, (_, cmd) in enumerate(rows, 1)]
    out += ["", "Exit codes:", ""]
    out += [f"{i:>3}. {code}" for i, (code, _) in enumerate(rows, 1)]
    out += [
        "",
        "## Notes",
        "",
        "This report is generated by `scripts/release.sh` through",
        "`tools/write_verification_report.py`. Edit by hand if additional",
        "context is needed; the `.sha256` file will then no longer match,",
        "which is the point of it.",
        "",
    ]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--version", required=True)
    p.add_argument("--commit", required=True)
    p.add_argument("--tag", required=True)
    p.add_argument("--date", required=True)
    p.add_argument("--workflows", required=True)
    p.add_argument("--gate-rec", type=Path, required=True,
                   help="Record file: '<exit code>\\t<command>' per line.")
    p.add_argument("--gate-log", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--attestation", default=None,
                   help="One line: the result of release.sh's attest-verify block.")
    p.add_argument("--release-script", type=Path, default=DEFAULT_RELEASE_SH,
                   help="release.sh to count the expected commands in "
                        "(default: scripts/release.sh next to tools/).")
    a = p.parse_args(argv)

    try:
        rows = read_record(a.gate_rec)
    except (OSError, ValueError) as exc:
        print(f"write_verification_report: cannot read the gate record: {exc}",
              file=sys.stderr)
        return 2
    if not rows:
        print("write_verification_report: the gate record is empty; refusing "
              "to write a report with no evidence", file=sys.stderr)
        return 2
    try:
        gate_count, freshness_count = expected_rows(a.release_script)
    except (OSError, ValueError) as exc:
        print(f"write_verification_report: cannot count the expected "
              f"commands in {a.release_script}: {exc}", file=sys.stderr)
        return 2
    expected = gate_count + freshness_count
    if len(rows) < expected:
        print(f"write_verification_report: the gate record has {len(rows)} "
              f"commands, but {a.release_script.name} runs {expected} "
              f"({gate_count} gate + {freshness_count} freshness); refusing "
              f"to write a report that records {len(rows)} of {expected}",
              file=sys.stderr)
        return 2
    if not a.gate_log.is_file():
        print(f"write_verification_report: gate log not found: {a.gate_log}",
              file=sys.stderr)
        return 2

    report = render(a.version, a.commit, a.tag, a.date, a.workflows, rows,
                    sha256_file(a.gate_log), str(a.gate_log), a.attestation)
    a.out.write_text(report, encoding="utf-8")
    sidecar = a.out.with_name(a.out.name + ".sha256")
    sidecar.write_text(f"{sha256_file(a.out)}  {a.out.as_posix()}\n",
                       encoding="utf-8")
    print(f"wrote {a.out} ({len(rows)} commands) and {sidecar.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
