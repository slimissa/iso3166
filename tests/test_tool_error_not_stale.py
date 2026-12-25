"""A check that could not run is not a finding (v1.14.5).

The nine --check commands of release.sh's artifact freshness block follow
one convention: exit 1 when the committed file differs, exit 2 when nothing
could be compared (a usage, read or dependency error). The block reports
exit 1 as "committed artifact is stale" and any other non-zero exit as
"TOOL ERROR: <cmd> (exit N): could not run; nothing was compared".

On 2026-12-08 a release run outside the virtualenv had no pyarrow:
export_parquet.py --check passed without comparing anything, and
export_aggregated.py --check failed and was reported as a stale artifact.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
RELEASE = (ROOT / "scripts" / "release.sh").read_text(encoding="utf-8")
TOOLS = ("export_sql", "export_csv", "export_parquet", "export_aggregated",
         "sync_wrappers", "gen_consistency_fixture", "gen_withdrawn_doc",
         "gen_club_memberships", "gen_datapackage")


def freshness_block() -> str:
    return RELEASE[RELEASE.index("# BEGIN artifact-freshness"):RELEASE.index("# END artifact-freshness")]


def _blocked(tmp_path: Path, *modules: str) -> Path:
    """A directory that, first on PYTHONPATH, makes MODULES fail to import."""
    d = tmp_path / "blocked"
    for m in modules:
        (d / m).mkdir(parents=True, exist_ok=True)
        (d / m / "__init__.py").write_text(f'raise ImportError("No module named {m} (blocked)")\n',
                                           encoding="utf-8")
    return d


def _tool(name: str, *args: str, pythonpath: Path | None = None, root: Path = ROOT):
    env = dict(os.environ)
    if pythonpath is not None:
        env["PYTHONPATH"] = f"{pythonpath}{os.pathsep}{env.get('PYTHONPATH', '')}"
    return subprocess.run([sys.executable, str(root / "tools" / f"{name}.py"), *args],
                          capture_output=True, text=True, env=env)


# --- the tools: exit 2 when nothing was compared ------------------------------

def test_the_block_runs_exactly_these_nine_checks():
    block = freshness_block()
    for t in TOOLS:
        assert f'"python3 tools/{t}.py --check"' in block
    assert block.count(' --check" \\') + block.count(' --check"\n') == len(TOOLS)


@pytest.mark.parametrize("tool", ["export_sql", "export_csv", "export_parquet",
                                  "gen_consistency_fixture", "gen_withdrawn_doc"])
def test_an_unreadable_registry_is_exit_2(tmp_path, tool):
    bad = tmp_path / "iso3166.json"
    bad.write_text('{"countries": ', encoding="utf-8")
    r = _tool(tool, "--check", "--registry", str(bad))
    assert r.returncode == 2, r.stdout + r.stderr
    assert "Traceback" not in r.stderr


def test_export_aggregated_missing_input_is_exit_2(tmp_path):
    r = _tool("export_aggregated", "--check", "--input", str(tmp_path / "none.parquet"))
    assert r.returncode == 2, r.stderr


def test_sync_wrappers_outside_a_checkout_is_exit_2(tmp_path):
    (tmp_path / "tools").mkdir()
    shutil.copy2(ROOT / "tools" / "sync_wrappers.py", tmp_path / "tools")
    r = _tool("sync_wrappers", "--check", root=tmp_path)
    assert r.returncode == 2, r.stderr


def test_export_parquet_check_without_pyarrow_is_exit_2_not_a_pass(tmp_path):
    r = _tool("export_parquet", "--check", pythonpath=_blocked(tmp_path, "pyarrow"))
    assert r.returncode == 2, r.stdout + r.stderr
    assert "nothing was compared" in r.stderr


def test_export_parquet_write_without_pyarrow_still_skips(tmp_path):
    """The write mode's documented skip is unchanged; only --check is refused."""
    root = tmp_path / "root"
    (root / "tools").mkdir(parents=True)
    for f in ("export_parquet.py", "club_format.py"):
        shutil.copy2(ROOT / "tools" / f, root / "tools" / f)
    shutil.copy2(ROOT / "iso3166.json", root / "iso3166.json")
    r = _tool("export_parquet", pythonpath=_blocked(tmp_path, "pyarrow"), root=root)
    assert r.returncode == 0, r.stderr
    assert "skipping Parquet generation" in r.stderr
    assert not (root / "iso3166.parquet").exists()


@pytest.mark.parametrize("module", ["pandas", "pyarrow"])
def test_export_aggregated_without_a_dependency_is_exit_2(tmp_path, module):
    r = _tool("export_aggregated", "--check", pythonpath=_blocked(tmp_path, module))
    assert r.returncode == 2, r.stdout + r.stderr
    assert "STALE" not in r.stderr
    assert "Traceback" not in r.stderr


def test_a_fixture_that_cannot_be_built_is_exit_2(tmp_path):
    """A typed expectation that disagrees with the data stops the build: exit 2."""
    import json
    reg = json.loads((ROOT / "iso3166.json").read_text(encoding="utf-8"))
    reg["countries"]["active"] = [e for e in reg["countries"]["active"] if e["alpha_2"] != "US"]
    bad = tmp_path / "iso3166.json"
    bad.write_text(json.dumps(reg), encoding="utf-8")
    r = _tool("gen_consistency_fixture", "--check", "--registry", str(bad))
    assert r.returncode == 2, r.stderr
    assert "cannot build the fixture: independent fixture: not active entries: ['US']" in r.stderr


# --- the block: exit 1 is stale, anything else is a TOOL ERROR ----------------

def _stub_repo(tmp_path: Path, codes: dict[str, int]) -> Path:
    repo = tmp_path / "repo"
    (repo / "tools").mkdir(parents=True)
    for t in TOOLS:
        (repo / "tools" / f"{t}.py").write_text(
            f"import sys\nprint('{t} says hello')\nsys.exit({codes.get(t, 0)})\n", encoding="utf-8")
    return repo


def _run_block(repo: Path, mode: str = "check-only"):
    rec = repo.parent / "gate.rec"
    script = ("set -euo pipefail\n"
              "die() { printf 'ERROR: %s\\n' \"$*\" >&2; exit 1; }\n"
              f"GATE_REC='{rec}'\n" + freshness_block() + f"\nartifact_freshness {mode}\n")
    shim = repo.parent / "shim"
    shim.mkdir(exist_ok=True)
    (shim / "python3").write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n', encoding="utf-8")
    (shim / "python3").chmod(0o755)
    env = dict(os.environ, PATH=f"{shim}{os.pathsep}{os.environ['PATH']}")
    r = subprocess.run(["bash", "-c", script], cwd=repo, capture_output=True, text=True, env=env)
    return r, rec.read_text(encoding="utf-8") if rec.exists() else ""


def test_exit_1_is_reported_as_stale(tmp_path):
    r, rec = _run_block(_stub_repo(tmp_path, {"export_aggregated": 1}))
    assert r.returncode == 1
    assert "FRESHNESS FAIL: python3 tools/export_aggregated.py --check" in r.stdout
    assert "committed artifact is stale (python3 tools/export_aggregated.py --check)" in r.stderr
    assert "TOOL ERROR" not in r.stdout + r.stderr
    assert "1\tpython3 tools/export_aggregated.py --check" in rec


@pytest.mark.parametrize("code", [2, 3, 127])
def test_any_other_exit_is_a_tool_error_never_stale(tmp_path, code):
    r, rec = _run_block(_stub_repo(tmp_path, {"export_aggregated": code}))
    line = (f"TOOL ERROR: python3 tools/export_aggregated.py --check (exit {code}): "
            "could not run; nothing was compared")
    assert r.returncode == 1
    assert line in r.stdout
    assert f"ERROR: {line}" in r.stderr
    assert "stale" not in r.stdout + r.stderr
    assert "export_aggregated says hello" in r.stdout
    assert f"{code}\tpython3 tools/export_aggregated.py --check" in rec


def test_all_zero_passes_check_only(tmp_path):
    r, _ = _run_block(_stub_repo(tmp_path, {}))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "check-only: regeneration and diff skipped" in r.stdout


def test_the_2026_12_08_run_is_a_tool_error(tmp_path):
    """The real tools without pyarrow: the first to need it stops the run as TOOL ERROR."""
    blocked = _blocked(tmp_path, "pyarrow")
    rec = tmp_path / "gate.rec"
    script = ("set -euo pipefail\n"
              "die() { printf 'ERROR: %s\\n' \"$*\" >&2; exit 1; }\n"
              f"GATE_REC='{rec}'\n" + freshness_block() + "\nartifact_freshness check-only\n")
    shim = tmp_path / "shim"
    shim.mkdir()
    (shim / "python3").write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n', encoding="utf-8")
    (shim / "python3").chmod(0o755)
    env = dict(os.environ, PATH=f"{shim}{os.pathsep}{os.environ['PATH']}",
               PYTHONPATH=f"{blocked}{os.pathsep}{os.environ.get('PYTHONPATH', '')}")
    r = subprocess.run(["bash", "-c", script], cwd=ROOT, capture_output=True, text=True, env=env)
    assert r.returncode == 1
    assert ("TOOL ERROR: python3 tools/export_parquet.py --check (exit 2): "
            "could not run; nothing was compared") in r.stdout
    assert "stale" not in r.stderr
