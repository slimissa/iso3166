#!/usr/bin/env python3
"""
tools/release_paths.py

Print the files a release commit may contain, one path per line, sorted:
every file that steps 1 and 2 of scripts/release.sh write. release.sh step 3
stages exactly these (docs/RELEASE_PATTERN.md, Rule 31), instead of
`git add -A`.

The list is derived from the tree, never kept by hand:

  step 1  every site of tools/version_axes.json with "bumped": true (the
          bump; README.md is also the file the README rewrite block edits),
          and the Cargo.lock next to each bumped Cargo.toml (`cargo build`
          rewrites the crate's own version there);
  step 2  every output of every generator step 2 runs. The generators are
          read from release.sh itself (the `python3 tools/X.py` lines of
          step 2); each generator's outputs are read from its own module
          constants (OUTPUT_NAME, OUTPUT, AGGREGATED_OUTPUT, TARGETS,
          FIXTURE, OUT, OUT_NAME). A generator that names none of them is an
          error, so a new generator cannot be left out silently;
  contract the schema a step-2 generator validates its output against
          (module constant SCHEMA_NAME: registry_release.schema.json for
          tools/gen_registry_release.py). No step writes it; it is listed so
          the release commit's file list names the contract its manifest
          was checked against, and staging it is a no-op on a clean tree.

Every site with "generated_by" must be among its generator's outputs.
tests/test_release_paths.py proves the list complete: in a copy of the tree
it runs the bump, the README rewrite and every step-2 generator, and
compares the files that changed with this list.

Usage:
    python3 tools/release_paths.py            # one path per line
    python3 tools/release_paths.py --explain  # path, then where it comes from

Exit codes:
    0  Printed the list.
    2  The derivation failed (a generator with no known output constant,
       a missing file, an unreadable release.sh or version_axes.json).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Module constants that name a generator's output, and how to read them.
OUTPUT_CONSTANTS = ("OUTPUT_NAME", "OUTPUT", "AGGREGATED_OUTPUT", "TARGETS",
                    "FIXTURE", "OUT", "OUT_NAME")
# Module constants that name the schema a generator's --check validates against.
CONTRACT_CONSTANTS = ("SCHEMA_NAME",)
STEP2_START = re.compile(r'^step "2/7 ')
STEP2_END = re.compile(r'^\s*GATE_LOG=')
GENERATOR_LINE = re.compile(r'^\s+python3 tools/([A-Za-z0-9_]+)\.py\s*$')


class DerivationError(Exception):
    pass


def step2_generators(root: Path) -> list[str]:
    """The generators release.sh step 2 runs, in order."""
    path = root / "scripts" / "release.sh"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise DerivationError(f"{path}: {exc}") from exc
    start = next((i for i, l in enumerate(lines) if STEP2_START.match(l)), None)
    if start is None:
        raise DerivationError(f"{path}: no 'step \"2/7 ...\"' line")
    end = next((i for i in range(start, len(lines)) if STEP2_END.match(lines[i])), None)
    if end is None:
        raise DerivationError(f"{path}: step 2 has no GATE_LOG= line after it")
    gens = [m.group(1) for l in lines[start:end] if (m := GENERATOR_LINE.match(l))]
    if not gens:
        raise DerivationError(f"{path}: step 2 runs no 'python3 tools/X.py' generator")
    return gens


def _load(root: Path, name: str):
    path = root / "tools" / f"{name}.py"
    if not path.is_file():
        raise DerivationError(f"{path}: step-2 generator not found")
    tools = str(root / "tools")
    added = tools not in sys.path
    if added:
        sys.path.insert(0, tools)
    try:
        spec = importlib.util.spec_from_file_location(f"_release_paths_{name}", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except SystemExit as exc:
        raise DerivationError(f"{path}: exits on import ({exc.code})") from exc
    finally:
        if added:
            sys.path.remove(tools)
    return module


def _rel(root: Path, p) -> str:
    q = Path(p)
    if not q.is_absolute():
        q = root / q
    try:
        return q.resolve().relative_to(root.resolve()).as_posix()
    except ValueError as exc:
        raise DerivationError(f"output {q} is outside the repository") from exc


def generator_outputs(root: Path, name: str) -> list[str]:
    module = _load(root, name)
    out: list[str] = []
    for const in OUTPUT_CONSTANTS:
        if not hasattr(module, const):
            continue
        value = getattr(module, const)
        if isinstance(value, dict):
            out += [_rel(root, v) for v in value.values()]
        elif isinstance(value, (tuple, list)):
            out += [_rel(root, v) for v in value]
        else:
            out.append(_rel(root, value))
    if not out:
        raise DerivationError(
            f"tools/{name}.py names none of {', '.join(OUTPUT_CONSTANTS)}; "
            "release_paths.py cannot tell what it writes")
    return out


def derive(root: Path = PROJECT_ROOT) -> dict[str, str]:
    """{path: where it comes from}, for every file steps 1 and 2 write."""
    axes_path = root / "tools" / "version_axes.json"
    try:
        sites = json.loads(axes_path.read_text(encoding="utf-8"))["sites"]
    except (OSError, ValueError, KeyError) as exc:
        raise DerivationError(f"{axes_path}: {exc}") from exc
    paths: dict[str, str] = {}
    for s in sites:
        if s.get("bumped") is True:
            paths[s["path"]] = f"step 1: bumped site {s['name']}"
            if Path(s["path"]).name == "Cargo.toml":
                lock = (Path(s["path"]).parent / "Cargo.lock").as_posix()
                if (root / lock).is_file():
                    paths[lock] = f"step 1: cargo build after the {s['name']} bump"
    by_generator: dict[str, list[str]] = {}
    for gen in step2_generators(root):
        by_generator[gen] = generator_outputs(root, gen)
        for p in by_generator[gen]:
            paths.setdefault(p, f"step 2: tools/{gen}.py")
    for gen in by_generator:
        module = _load(root, gen)
        for const in CONTRACT_CONSTANTS:
            if hasattr(module, const):
                paths.setdefault(_rel(root, getattr(module, const)),
                                 f"contract: the schema tools/{gen}.py --check validates against")
    for s in sites:
        g = s.get("generated_by")
        if g is None:
            continue
        name = Path(g).stem
        if s["path"] not in by_generator.get(name, []):
            raise DerivationError(
                f"site {s['name']}: {s['path']} is generated_by {g}, which step 2 "
                "does not run or which does not name that output")
    for p in paths:
        if not (root / p).is_file():
            raise DerivationError(f"{p}: derived release path does not exist")
    return dict(sorted(paths.items()))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Print the files a release commit may contain.")
    ap.add_argument("--explain", action="store_true", help="Also print where each path comes from.")
    ap.add_argument("--root", type=Path, default=PROJECT_ROOT, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    try:
        paths = derive(args.root.resolve())
    except DerivationError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for p, why in paths.items():
        print(f"{p}\t{why}" if args.explain else p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
