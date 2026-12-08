"""release.sh preflight checks the interpreter before anything runs Python.

The block between "# BEGIN python-environment" and "# END python-environment"
runs here on its own, in a scratch repository root. python3 on PATH must be
the root's .venv/bin/python3 (symlinks resolved, sys.prefix the .venv);
ISO3166_ALLOW_SYSTEM_PYTHON=1 accepts another one with a WARN; and pyarrow,
pandas, jsonschema and yaml must import (stub modules stand in for them).
The end-to-end proof is tests/test_release_force.sh, scenario 13.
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
MODULES = ("pyarrow", "pandas", "jsonschema", "yaml")
BASH = shutil.which("bash") or "/bin/bash"


def block() -> str:
    return RELEASE[RELEASE.index("# BEGIN python-environment"):RELEASE.index("# END python-environment")]


@pytest.fixture(scope="module")
def venv(tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("venv") / "v"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(path)], check=True)
    return path


@pytest.fixture()
def stubs(tmp_path) -> Path:
    d = tmp_path / "stubs"
    d.mkdir()
    for m in MODULES:
        (d / f"{m}.py").write_text("# stub\n", encoding="utf-8")
    return d


def run(root: Path, path: str, stubs: Path, **env) -> subprocess.CompletedProcess:
    script = ("set -euo pipefail\n"
              "die() { printf 'ERROR: %s\\n' \"$*\" >&2; exit 1; }\n"
              f"REPO_ROOT='{root}'\n" + block() + "\necho 'after the block'\n")
    full = {k: v for k, v in os.environ.items() if k != "ISO3166_ALLOW_SYSTEM_PYTHON"}
    full.update(PATH=path, PYTHONPATH=str(stubs), **env)
    return subprocess.run([BASH, "-c", script], capture_output=True, text=True, env=full, cwd=root)


def _root(tmp_path: Path, venv: Path, link: bool) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    if link:
        (root / ".venv").symlink_to(venv)
    else:
        shutil.copytree(venv, root / ".venv", symlinks=True)
    return root


@pytest.mark.parametrize("link", [False, True], ids=["venv-dir", "venv-symlink"])
def test_the_repository_venv_passes_silently_but_for_one_line(tmp_path, venv, stubs, link):
    root = _root(tmp_path, venv, link)
    r = run(root, f"{root / '.venv' / 'bin'}:{os.environ['PATH']}", stubs)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout == (f"  python3: {root / '.venv' / 'bin' / 'python3'} (this repository's .venv)\n"
                        "after the block\n")


def test_another_python3_stops_naming_it(tmp_path, venv, stubs):
    root = _root(tmp_path, venv, link=False)
    other = Path(sys.executable).parent
    r = run(root, f"{other}:{os.environ['PATH']}", stubs)
    assert r.returncode == 1
    assert "after the block" not in r.stdout
    assert f"python3 is {other / 'python3'}" in r.stderr
    assert f"not this repository's {root / '.venv'}/bin/python3" in r.stderr
    assert "ISO3166_ALLOW_SYSTEM_PYTHON=1" in r.stderr


def test_the_override_warns_and_continues(tmp_path, venv, stubs):
    root = _root(tmp_path, venv, link=False)
    other = Path(sys.executable).parent
    r = run(root, f"{other}:{os.environ['PATH']}", stubs, ISO3166_ALLOW_SYSTEM_PYTHON="1")
    assert r.returncode == 0, r.stderr
    assert r.stdout.startswith(f"WARN: python3 is {other / 'python3'} ")
    assert "accepted because ISO3166_ALLOW_SYSTEM_PYTHON=1" in r.stdout
    assert r.stdout.endswith("after the block\n")


@pytest.mark.parametrize("missing", MODULES)
def test_a_module_that_does_not_import_stops_naming_it(tmp_path, venv, stubs, missing):
    root = _root(tmp_path, venv, link=True)
    (stubs / f"{missing}.py").write_text(f"raise ImportError('no {missing} here')\n", encoding="utf-8")
    r = run(root, f"{root / '.venv' / 'bin'}:{os.environ['PATH']}", stubs)
    assert r.returncode == 1
    assert f"cannot import: {missing} (ImportError: no {missing} here)" in r.stderr
    assert "pip install -r requirements-dev.txt -c constraints.txt" in r.stderr


def test_no_python3_on_path(tmp_path, venv, stubs):
    root = _root(tmp_path, venv, link=True)
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    r = run(root, str(empty), stubs)
    assert r.returncode == 1
    assert "python3 is not on PATH" in r.stderr


def test_it_runs_before_any_other_python_in_preflight():
    pre = RELEASE.index('step "0/7 preflight"')
    begin = RELEASE.index("# BEGIN python-environment")
    end = RELEASE.index("# END python-environment")
    assert pre < begin
    assert "python3 " not in RELEASE[pre:begin]
    assert RELEASE.index("python3 tools/", end) > end
    # No python3 call at the top level before preflight either (functions
    # defined there only run later).
    head = RELEASE[:pre]
    top_level = [l for l in head.splitlines() if l.startswith("python3")]
    assert not top_level, top_level


def test_a_dry_run_and_a_real_run_check_the_same():
    assert "DRY_RUN" not in block()
