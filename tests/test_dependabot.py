""".github/dependabot.yml: five ecosystems, weekly, grouped, at most 5 PRs each.

Pinned by parsing the file: the ecosystems and their directories, the weekly
schedule, one group of minor and patch updates per ecosystem, the limit of 5
open pull requests per ecosystem, and that each directory holds the
manifest that ecosystem reads.
"""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DOC = yaml.safe_load((ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8"))

ECOSYSTEMS = {
    "cargo": "/wrappers/rust",
    "gomod": "/wrappers/go",
    "npm": "/wrappers/javascript",
    "pip": "/",
    "github-actions": "/",
}
MANIFESTS = {
    "cargo": "wrappers/rust/Cargo.toml",
    "gomod": "wrappers/go/go.mod",
    "npm": "wrappers/javascript/package.json",
    "pip": "requirements-dev.txt",
    "github-actions": ".github/workflows/validate.yml",
}


def test_version_and_the_five_ecosystems_with_their_directories():
    assert DOC["version"] == 2
    assert {u["package-ecosystem"]: u["directory"] for u in DOC["updates"]} == ECOSYSTEMS
    assert len(DOC["updates"]) == len(ECOSYSTEMS)


def test_weekly_grouped_minor_and_patch_and_five_open_at_most():
    for u in DOC["updates"]:
        eco = u["package-ecosystem"]
        assert u["schedule"] == {"interval": "weekly"}, eco
        assert u["open-pull-requests-limit"] == 5, eco
        (name, group), = u["groups"].items()
        assert name == f"{eco}-minor-and-patch"
        assert group == {"update-types": ["minor", "patch"]}, eco


def test_each_directory_holds_its_manifest():
    for eco, manifest in MANIFESTS.items():
        assert (ROOT / manifest).is_file(), manifest
        assert ("/" + manifest).startswith(ECOSYSTEMS[eco].rstrip("/") + "/"), eco


def test_contributing_says_how_a_dependabot_pull_request_is_handled():
    text = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    assert "## Dependabot pull requests" in text
    assert "CI must be green" in text
    assert "### Security" in text and "### Changed" in text
    assert "serde_json" in text
