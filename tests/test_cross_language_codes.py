"""CI, the release gate and `make test` probe the same cross-language codes.

The codes live in one file, tools/cross_language_codes.txt, which
`tools/check_cross_language.sh --probe-list` reads. This test works out the
codes each caller really probes (from its own command line, expanding
--probe-list) and fails if any two differ, or if TW or XK, the two codes
with a null region, is missing. Before v1.14.2 the gate probed US GB JP
while CI probed US GB JP TW XK UK.
"""
from __future__ import annotations

import re
import shlex
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
LIST = ROOT / "tools" / "cross_language_codes.txt"
CALLERS = {
    "CI (.github/workflows/validate.yml)": ROOT / ".github" / "workflows" / "validate.yml",
    "release gate (scripts/release.sh)": ROOT / "scripts" / "release.sh",
    "make test (Makefile)": ROOT / "Makefile",
}
INVOCATION = re.compile(r"check_cross_language\.sh(?P<args>[^\n'\"]*)")


def list_codes(text: str) -> list[str]:
    codes = [line.split("#", 1)[0].strip() for line in text.splitlines()]
    return [c for c in codes if c]


def probed(text: str, probe_list: list[str]) -> list[list[str]]:
    """The codes of every check_cross_language.sh call in TEXT (comments skipped)."""
    out = []
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        for m in INVOCATION.finditer(line):
            args = shlex.split(m.group("args"))
            if args == ["--probe-list"]:
                out.append(list(probe_list))
            else:
                out.append(args or ["US"])
    return out


def disagreements(texts: dict[str, str], probe_list: list[str]) -> list[str]:
    problems = []
    seen = {}
    for name, text in texts.items():
        calls = probed(text, probe_list)
        if len(calls) != 1:
            problems.append(f"{name}: {len(calls)} check_cross_language.sh calls, expected 1")
            continue
        seen[name] = calls[0]
    for name, codes in seen.items():
        for needed in ("TW", "XK"):
            if needed not in codes:
                problems.append(f"{name}: probes {codes}, without {needed}")
    if len({tuple(v) for v in seen.values()}) > 1:
        problems.append("callers probe different codes: " + "; ".join(f"{k}: {v}" for k, v in seen.items()))
    return problems


def _texts() -> dict[str, str]:
    return {name: path.read_text(encoding="utf-8") for name, path in CALLERS.items()}


def test_the_list_has_tw_and_xk():
    codes = list_codes(LIST.read_text(encoding="utf-8"))
    assert {"TW", "XK"} <= set(codes)
    assert len(codes) == len(set(codes))
    assert all(re.fullmatch(r"[A-Z]{2}", c) for c in codes)


def test_ci_gate_and_make_probe_the_same_codes():
    codes = list_codes(LIST.read_text(encoding="utf-8"))
    assert disagreements(_texts(), codes) == []


def test_every_caller_reads_the_list():
    for name, text in _texts().items():
        assert "check_cross_language.sh --probe-list" in text, name


@pytest.mark.parametrize("caller, old, new, expect", [
    ("release gate (scripts/release.sh)", "check_cross_language.sh --probe-list",
     "check_cross_language.sh US GB JP", "without TW"),
    ("CI (.github/workflows/validate.yml)", "check_cross_language.sh --probe-list",
     "check_cross_language.sh US GB JP TW XK", "callers probe different codes"),
])
def test_a_divergent_caller_is_caught(caller, old, new, expect):
    codes = list_codes(LIST.read_text(encoding="utf-8"))
    texts = _texts()
    assert texts[caller].count(old) == 1
    texts[caller] = texts[caller].replace(old, new)
    assert any(expect in p for p in disagreements(texts, codes))
