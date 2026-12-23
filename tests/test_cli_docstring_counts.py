"""Each CLI's module docstring states how many subcommands it registers.

The packaged CLI's docstring said twenty-three subcommands from v1.12.0 to
v1.15.3 while it registered twenty-six. This test counts what argparse
registers in each CLI and checks the docstring's number word and its list
of commands against it, so the two cannot drift again.
"""
from __future__ import annotations

import argparse
import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

CLIS = {
    "repo": ROOT / "tools" / "iso3166_cli.py",
    "packaged": ROOT / "wrappers" / "python" / "iso3166" / "cli.py",
}

WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40,
}


def _number(word: str) -> int:
    parts = word.lower().split("-")
    if len(parts) == 1:
        return WORDS[parts[0]]
    tens, unit = parts
    assert WORDS[tens] % 10 == 0 and WORDS[unit] < 10, word
    return WORDS[tens] + WORDS[unit]


def _load(path: Path):
    if path == CLIS["packaged"]:
        # Relative imports: load it as the installed package's module.
        import iso3166.cli as mod
        assert Path(mod.__file__).resolve() == path, (
            f"iso3166.cli resolves to {mod.__file__}; reinstall the editable "
            "wrapper (python -m pip install -e wrappers/python)")
        return mod
    spec = importlib.util.spec_from_file_location(f"_cli_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _registered(mod) -> list[str]:
    parser = mod.build_parser()
    (action,) = [a for a in parser._actions
                 if isinstance(a, argparse._SubParsersAction)]
    return list(action.choices)


def _stated(doc: str) -> tuple[int, list[str]]:
    m = re.search(r"^([A-Z][a-z]+(?:-[a-z]+)?) subcommands\b.*?:\n\n(.*?)\n\n",
                  doc, re.M | re.S)
    assert m, "no '<Number> subcommands' paragraph in the module docstring"
    listed = [line.split()[0] for line in m.group(2).splitlines()
              if line.startswith("    ") and not line.startswith("     ")]
    return _number(m.group(1)), listed


@pytest.mark.parametrize("name", sorted(CLIS))
def test_docstring_number_matches_registered_subcommands(name):
    mod = _load(CLIS[name])
    count, _ = _stated(mod.__doc__)
    assert count == len(_registered(mod)), (
        f"{name} CLI docstring says {count} subcommands; "
        f"argparse registers {len(_registered(mod))}")


@pytest.mark.parametrize("name", sorted(CLIS))
def test_docstring_lists_every_registered_subcommand_in_order(name):
    mod = _load(CLIS[name])
    _, listed = _stated(mod.__doc__)
    assert listed == _registered(mod)


def test_both_clis_register_the_same_subcommands():
    repo, packaged = (_registered(_load(CLIS[n])) for n in ("repo", "packaged"))
    assert repo == packaged


def test_number_words():
    assert _number("Twenty-six") == 26
    assert _number("eight") == 8
    with pytest.raises(AssertionError):
        _number("six-twenty")
