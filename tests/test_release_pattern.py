from pathlib import Path

def test_release_pattern_sections():
    """Pin the presence of key rules in RELEASE_PATTERN.md."""
    text = Path("docs/RELEASE_PATTERN.md").read_text(encoding="utf-8")
    
    assert "Non-zero exit halts the release" in text, "Missing Rule A"
    assert "proves its own reachability" in text, "Missing Rule B"
    assert "The `[Unreleased]` convention" in text, "Missing [Unreleased] rule"
    assert "Absence claims" in text, "Missing absence-claims corollary"
    assert "grep on structured data" in text, "Missing 6d diagnostic note"


def test_rule_24_present():
    """Pin rule 24 (state docs) in both the pattern and the receipts."""
    pattern = Path("docs/RELEASE_PATTERN.md").read_text(encoding="utf-8")
    notes = Path("docs/README-AUDIT-NOTES.md").read_text(encoding="utf-8")
    assert "Rule 24" in pattern, "Missing Rule 24 in RELEASE_PATTERN.md"
    assert "Rule 24" in notes, "Missing Rule 24 receipt in README-AUDIT-NOTES.md"


def test_rules_25_and_26_present():
    """Pin rules 25 and 26 in both the pattern and the receipts."""
    pattern = Path("docs/RELEASE_PATTERN.md").read_text(encoding="utf-8")
    notes = Path("docs/README-AUDIT-NOTES.md").read_text(encoding="utf-8")
    for rule in ("Rule 25", "Rule 26"):
        assert rule in pattern, f"Missing {rule} in RELEASE_PATTERN.md"
        assert rule in notes, f"Missing {rule} receipt in README-AUDIT-NOTES.md"


def test_rules_26_to_29_pin_one_sentence_each():
    """Pin one sentence of each of Rules 26, 27, 28 and 29.

    The presence tests above only find the words "Rule 26". These pin the
    claim each rule makes, so softening a rule's body fails here even when its
    heading survives. The text is hard-wrapped, so whitespace is normalised.
    """
    text = " ".join(Path("docs/RELEASE_PATTERN.md").read_text(encoding="utf-8").split())
    assert "A derived file that the release does not regenerate drifts silently." in text, \
        "Rule 26 lost its sentence: an unregenerated derived file drifts"
    assert "`grep -q` exits at the first match" in text, \
        "Rule 27 lost its sentence: grep -q exits at the first match (SIGPIPE)"
    assert "A command that takes a run ID from that output gets an empty ID" in text, \
        "Rule 28 lost its sentence: an empty gh run list gives an empty run ID"
    assert "bash ignores `set -e` inside any compound command whose exit status is tested" in text, \
        "Rule 29 lost its sentence: set -e is ignored where the status is tested"


def test_rule_30_external_findings_are_rechecked():
    """Pin Rule 30 in the pattern, its receipt, and its CONTRIBUTING line."""
    pattern = " ".join(Path("docs/RELEASE_PATTERN.md").read_text(encoding="utf-8").split())
    notes = Path("docs/README-AUDIT-NOTES.md").read_text(encoding="utf-8")
    contributing = " ".join(Path("CONTRIBUTING.md").read_text(encoding="utf-8").split())
    assert "### 30. Re-check a Finding From Outside Against `origin/main`" in pattern
    assert "a finding against a stale copy is re-checked, not applied" in pattern, \
        "Rule 30 lost its sentence: a finding against a stale copy is re-checked"
    assert "A finding that names no SHA counts as stale." in pattern
    assert "### Rule 30" in notes, "Missing Rule 30 receipt in README-AUDIT-NOTES.md"
    assert "A finding against a stale copy is re-checked, not applied" in contributing
    assert "Rule 30" in contributing


def test_rules_31_to_33_release_safety():
    """Pin Rules 31, 32 and 33: heading, one sentence each, and the receipts."""
    pattern = " ".join(Path("docs/RELEASE_PATTERN.md").read_text(encoding="utf-8").split())
    notes = Path("docs/README-AUDIT-NOTES.md").read_text(encoding="utf-8")
    assert "### 31. The Release Commit Stages a Derived List, Never the Whole Tree" in pattern
    assert "`git add -A` stages whatever else is in the work tree" in pattern, \
        "Rule 31 lost its sentence: git add -A stages whatever else is in the tree"
    assert "### 32. A CI Poll Counts Only the Runs It Waits For" in pattern
    assert "A poll that selects by `headSha` alone counts every run on that commit" in pattern, \
        "Rule 32 lost its sentence: a headSha-only poll counts every run"
    assert "### 33. A Released CHANGELOG Heading Carries a Real Date" in pattern
    assert "A placeholder date passes every check that only reads the version." in pattern, \
        "Rule 33 lost its sentence: a placeholder date passes version-only checks"
    for rule in ("### Rule 31", "### Rule 32", "### Rule 33"):
        assert rule in notes, f"Missing {rule} receipt in README-AUDIT-NOTES.md"


def test_rule_34_release_date():
    """Pin Rule 34: heading, its sentence, the reference, the receipt, the preflight line."""
    pattern = " ".join(Path("docs/RELEASE_PATTERN.md").read_text(encoding="utf-8").split())
    notes = Path("docs/README-AUDIT-NOTES.md").read_text(encoding="utf-8")
    release = Path("scripts/release.sh").read_text(encoding="utf-8")
    assert "### 34. The Released Heading Carries the Release Date" in pattern
    assert "A real date that is not the release date passes Rule 33" in pattern, \
        "Rule 34 lost its sentence: a real date that is not the release date passes Rule 33"
    assert "`## [1.14.2] — 2026-12-03` (`a441a21`, 2026-12-03)" in pattern, \
        "Rule 34 lost its reference: v1.14.2 headed 2026-12-03, tagged 2026-12-06"
    assert "### Rule 34" in notes, "Missing Rule 34 receipt in README-AUDIT-NOTES.md"
    assert '--release-date "$RELEASE_DATE"' in release


def test_rule_35_scheduled_checks():
    """Pin Rule 35: heading, its sentence, Rule 25's relation, the reference, the receipt."""
    pattern = " ".join(Path("docs/RELEASE_PATTERN.md").read_text(encoding="utf-8").split())
    notes = Path("docs/README-AUDIT-NOTES.md").read_text(encoding="utf-8")
    release = Path("scripts/release.sh").read_text(encoding="utf-8")
    assert "### 35. Checks That Can Turn Red Without a Commit Run on a Schedule" in pattern
    assert ("runs on a schedule, in a workflow whose file name starts with `schedule`, "
            "never on push and never as a release blocker") in pattern, \
        "Rule 35 lost its sentence: network checks run on a schedule, never on push or as a blocker"
    assert "Rule 25 is unchanged and complementary." in pattern
    assert "The push-time audits in `validate.yml` stay" in pattern
    assert "`2705d3f` moved `wrappers/rust/Cargo.lock` to `serde_json` 1.0.157" in pattern, \
        "Rule 35 lost its reference: v1.14.3, the serde_json advisories of 2026-12-06"
    assert "### Rule 35" in notes, "Missing Rule 35 receipt in README-AUDIT-NOTES.md"
    assert "Amendment (2026-12-23): a third poll waits for the release's attestation." in pattern
    assert "### Rule 32 amendment — The attestation poll counts only the release's run" in notes
    assert ("Amendment (2026-12-23): a failing scheduled run opens or updates one "
            "issue, and the next green run closes it.") in pattern, \
        "Rule 35 lost its amendment: one issue for a failing scheduled run"
    assert "### Rule 35 amendment — A failing scheduled run opens one issue" in notes
    assert "# BEGIN scheduled-checks" in release
    assert Path(".github/workflows/scheduled-checks.yml").is_file()


def test_a_check_that_could_not_run_is_not_a_finding():
    """Pin the v1.14.5 amendment to "Every tool proves its own reachability"."""
    pattern = " ".join(Path("docs/RELEASE_PATTERN.md").read_text(encoding="utf-8").split())
    notes = Path("docs/README-AUDIT-NOTES.md").read_text(encoding="utf-8")
    release = Path("scripts/release.sh").read_text(encoding="utf-8")
    start = pattern.index("### Every tool proves its own reachability")
    section = pattern[start:pattern.index("###", start + 3)]
    assert "**A check that could not run is not a finding** (v1.14.5 amendment)" in section
    assert ("exits 0 when the committed file equals a fresh build, 1 when it differs, "
            "and 2 when nothing was compared") in section
    assert "ISO 3166, 2026-12-08" in section, "the amendment lost its reference"
    assert "### Rule B amendment — A check that could not run is not a finding" in notes
    assert "could not run; nothing was compared" in release
    assert "# BEGIN python-environment" in release


def test_rule_26_a_stamp_belongs_to_its_release():
    """Pin the v1.15.0 amendment to Rule 26 (released_at null in every tagged tree)."""
    pattern = " ".join(Path("docs/RELEASE_PATTERN.md").read_text(encoding="utf-8").split())
    notes = Path("docs/README-AUDIT-NOTES.md").read_text(encoding="utf-8")
    release = Path("scripts/release.sh").read_text(encoding="utf-8")
    start = pattern.index("### 26. Every Derived Artifact Is Regenerated by release.sh Step 2")
    section = pattern[start:pattern.index("### 27.", start)]
    assert "**A stamp belongs to the release it was made for** (v1.15.0 amendment)" in section
    assert "`95b020a` (v1.14.5) 2026-12-08" in section, "the amendment lost its reference"
    assert "### Rule 26 amendment — A stamp belongs to the release it was made for" in notes
    assert 'gen_registry_release.py --check --release --version "$VERSION"' in release
