# Audit notes

This file holds the receipts: for each rule in
[`RELEASE_PATTERN.md`](./RELEASE_PATTERN.md) and each gap in
[`AUDIT.md`](./AUDIT.md), the specific failure that motivated it.

It is append-only. An entry is never edited after it is written; a
correction is a new entry. Facts about this repository trace to
`CHANGELOG.md` and the `docs/vX.Y.Z-verification.md` reports. Facts about
other registries (F31, and ISO 4217 in A11) come from cross-registry
coordination and cannot be checked from this repository.

### Rule 16 — Never reset VERSION to re-run release.sh

v1.7.2's first release attempt (`86b799f`) was cancelled. For the second
attempt `VERSION` was reset to 1.7.1 in `a269aaf` while every other
version site stayed at 1.7.2, so CI on HEAD went red and the release was
blocked. The reset was reverted in `1c31328` and the tag was created by
hand (`docs/v1.7.2-verification.md`).

### Rule 17 — Never Ctrl+C during the CI wait in step 4

v1.7.2's first release attempt (`86b799f`) was cancelled when the CI wait
was interrupted. That left `main` holding an untagged release commit and
started the partial-release recovery described in
`docs/v1.7.2-verification.md`.

### Rule 18 — CI queueing latency: CI_START_TIMEOUT of at least 180 seconds

v1.7.3's release commit (`845807a`) was pushed by `release.sh`, but the
60-second CI-start timeout fired before GitHub registered the run, which
started at about 90 seconds. The tag was created by hand once CI was
green. v1.7.4 raised `CI_START_TIMEOUT` from 60 to 180 seconds.

### Rule 19 — Split releases by decision dependency

v1.7.2 shipped the `enrich_field.py` citation fix and the note migration,
which needed no data decision, and deferred the `independent` correction.
v1.7.3 then carried that data, harvested from 249 manually saved ISO OBP
pages. The rule was codified in v1.7.4 from these two recoveries.

### Rule 20 — Bundle layout guard

v1.7.3, v1.8.0, and v1.8.1 all shipped with `commit-messages/*.txt`
flat in the bundle root instead of in `commit-messages/`. The
delivery pipeline flattens subdirectories. `apply.sh`'s layout check
caught each case and refused before applying anything. v1.8.2's
`apply.sh` self-heals (moves the files into `commit-messages/`)
rather than refusing, because the layout is a delivery artifact,
not a content defect.

### Rule 21 — Bundle delivery format

The three flat-layout incidents were delivery-mechanism failures,
not bundle-content failures. Delivering as `vX.Y.Z-patches.tar.gz`
preserves subdirectory structure through extraction; delivering as
loose files does not. v1.8.2 is the first bundle delivered as a
`.tar.gz`.

### Rule 22 — Preflight "CI running" is normal

v1.8.1 hit three consecutive `release.sh` refusals within 10 seconds
of pushing. The script correctly saw `CI on HEAD is still running`
each time. The script is not stuck; CI takes 3-4 minutes (Rust test
dominates). Attempting to retry or cancel interrupts a working run
and makes the wait longer. Use `gh run watch` and wait for green.

### A10 — Three-file split: rules, audit, receipts

From v1.6.5 through v1.6.8 the CHANGELOG records repeated additions to
`RELEASE_PATTERN.md` (rule 6b, the attribution convention, the
`[Unreleased]` convention, reviewer-block updates). By v1.8.0 the file
mixed rules, incident narratives and tool state, and the tool state had
drifted: its opening list gives ISO 3166 eight version sites and its
closing section says eleven. v1.8.1 splits it into `RELEASE_PATTERN.md`,
`AUDIT.md` and this file.

### A11 — CURATED vs AGGREGATED checks

v1.7.0 added the AGGREGATED layer and the CURATED (byte) versus
AGGREGATED (content) distinction to the pattern. In this repository
`tools/export_parquet.py --check` compares bytes (`read_bytes()`), but the
module docstring still says it compares "logical content, not bytes".
A11 fixes which reading is correct (CURATED compares exactly), so the
docstring is the error; v1.8.1 changes no code and does not correct it.

### A12 — Verify the tag message before pushing the tag

In v1.7.0, `release.sh` was interrupted during tag-message verification by
a trailing-newline false positive, and the GitHub release was created by
hand. v1.7.1 adopted ISO 4217's A12: verify the tag message before push
and delete the local tag on any verification failure. The v1.7.2 and
v1.7.3 tags were created by hand for other reasons, and the v1.7.1, v1.7.4
and v1.8.0 reports record CI green before the tag but not the tag-message
check, so this repository holds no recorded confirmation of it.

### F31 — Upstream-drift detection

ISO 4217 held its vendored copy of this registry at v1.6.9 through
v1.8.0, a gap of six releases (v1.7.0 to v1.7.4, then v1.8.0). Its
`review_by` check is calendar-based, not release-based, so it did not flag
the gap. Upstream-drift detection is deferred to v1.9.1.

### Rule 23 — Preflight refuses any non-success CI conclusion

The CI check in the `release.sh` preflight was added in v1.7.2, after a
run was cancelled when the release commit pushed, but it matched only
`failure`, so `cancelled`, `timed_out` and `startup_failure` still
passed. Found in v1.8.2 verification by reading the script, and
reproduced in v1.8.3: a `--dry-run` in a scratch repo with a fake `gh`
printed "CI on HEAD is green" for a `cancelled` run. Step 4 already
refused non-success conclusions, so no tag could be created on unverified
code; the cost was a release commit pushed to `main` first.

### Rule 24 — State docs are generated and verified

`docs/PROVENANCE.md` still described the known gaps in v1.0.0 while the
registry shipped v1.8.x. `docs/ENRICHMENT.md` said "four enriched fields"
while the registry carried more. Neither was checked by any tool.
STATE.md plus `check_state_doc.py` (v1.9.0) close the class: a single
state doc that is machine-verified on every push.

### Rule 25 — Registry freshness is a gate check, not a CI check

v1.9.0 shipped `check_registry_freshness.py` but wired it into neither CI
nor the release gate, so a registry whose `last_verified` values had aged
past 365 days would still have released. v1.9.1 adds it to the gate only: a
CI check would turn every push red on day 366 with no data change behind it.

### Rule 26 — Every derived artifact is regenerated by release.sh step 2

v1.9.0's AI subregion fix changed `countries_by_region.parquet`, which
`release.sh` step 2 did not regenerate; the file was regenerated by hand.
Only the gate's `export_aggregated.py --check` would have caught a
forgotten regeneration, and only after the release was already under way.
The same gap applied to `docs/STATE.md`. v1.9.1 regenerates both in step 2.

### Doc truth 1 — README gate count

The README said "Fourteen checks run in sequence" and listed eleven
groups, while the gate subshell in `scripts/release.sh` runs 26. The count
had been written once and never checked; v1.9.2 corrects it and
`check_docs_match_tree.py` compares it on every push.

### Doc truth 2 — ENRICHMENT.md field count

`docs/ENRICHMENT.md` said "four enriched fields" and its tables listed
four, while it documents eight sections and `check-fields` runs eight
checks. This is the same drift Rule 24's receipt records; v1.9.2 fixes the
text and the checker derives the count from `tools/enrich_field.py`.

### Doc truth 3 — PROVENANCE.md was a v1.0.0 snapshot

`docs/PROVENANCE.md` marked populated fields "(future)", named the wrong
source for `languages`, omitted `official_name` and `borders`, and set an
18-month audit threshold while the freshness gate enforces 365 days.
v1.9.2 keeps the v1.0.0 sections as history and adds a current-as-of
version that the checker ties to VERSION.

### Doc truth 4 — CONTRIBUTING.md CI job list

`CONTRIBUTING.md` said every push runs 14 jobs; `validate.yml` had 20.
Six jobs were unlisted. v1.9.2 lists them all and the checker requires
every job id to be named.

### Doc truth 5 — Decisions drifted without a record

D2's approximate counts, D3's field count and D7's five version sites no
longer match the tree, and nothing recorded it. `docs/decisions/
v1.9.2-amendments.md` records the divergence and the release where the
repository evidences it; it does not edit the original decisions.

### Rule 27 — `set -euo pipefail` with `if ! cmd | grep` is broken

v1.10.0 needed six `release.sh` attempts. One failed in the `--force`
resume path: the check that a `chore: release v1.10.0` commit exists was
`git log --format=%s | grep -Fqx ...`. With `pipefail`, `grep -q` exiting on
its first match made `git log` die of SIGPIPE, the pipeline status was
non-zero, `if !` ran the error branch, and the script reported no release
commit on a tree that had one. Commit `63e9d1c` replaced the pipeline with
process substitution. The bug was only found by running `--force` on the
real tree, because `--force` had no test; v1.10.1 adds
`tests/test_release_force.sh`.

### Rule 28 — `gh run list` can be empty right after a push

v1.10.0 and v1.10.1 each hit this during the release push. A manual
`gh run watch` taken straight after `git push` failed with `HTTP 404: Not
Found`, because `gh run list` returned no run for the new commit yet and the
run ID was empty. `release.sh` was never affected: it polls and allows
`CI_START_TIMEOUT` seconds. The rule documents the delay and the wait loop
for manual use.

### Rule 25 — v1.12.6 amendment: registry freshness also runs in CI

Rule 25 (v1.9.1) kept `check_registry_freshness.py` out of CI, because a CI
check turns every push red on day 366 with no data change behind it. v1.12.6
moves it into the `validate-json` job as well, and keeps it in the release
gate. The reason is that the gate is too infrequent to be the only check:
between two releases, a `last_verified` can cross the 365-day threshold and
CI stays green, so nothing says the registry is stale until the next release
attempt fails. The cost Rule 25 named is accepted: for the current data CI
goes red on 2027-09-23, the day the entries verified on 2026-09-22 pass 365
days, whether or not the tree changed. Rule 25's entry above is not edited;
this entry amends it. `docs/RELEASE_PATTERN.md` rule 25 and
`docs/PROVENANCE.md` still describe the gate-only design.

### Rule 30 — Findings from outside are re-checked against `origin/main`

The brief for the v1.12.14 work said ISO 4217 v1.9.5 was untagged. Reading
`slimissa/iso4217` showed the annotated tag `v1.9.5`, dated 2026-11-24,
pointing at `ef094d9`. The same brief cited `check_doc_facts.py`,
`check_doc_links.py` and `facts.json`, which this repository has never had.
Both claims came from copies older than, or other than, the tree being
changed. Acting on them would have changed the wrong thing. Rule 30 makes
the comparison with `origin/main` the first step.

### Rule 31 — The release commit stages a derived list, never the whole tree

Until v1.14.2, `release.sh` step 3 ran `git add -A`, so whatever was in the
work tree when the gate finished went into the release commit. Of the 64
release commits up to v1.14.1, 57 hold only files on today's derived list.
Seven carried files that steps 1 and 2 do not write: v1.0.0
(`tools/check_version_consistency.py`, `CHANGELOG.md`), v1.2.0
(`.github/workflows/validate.yml`, `CHANGELOG.md`) and v1.0.1, v1.3.0,
v1.4.0, v1.5.0 and v1.5.1 (`CHANGELOG.md`). Whether each file was meant to
be there, the commit cannot say: `git add -A` took what it found. The gap
was named in the ISO 10383 planner's gap report; ISO 10383's own
`release.sh` (at `db454bc`) stages a fixed list. This registry derives its
list with `tools/release_paths.py` instead, and
`tests/test_release_paths.py` proves it complete.

### Rule 32 — A CI poll counts only the runs it waits for

Both CI polls selected runs by `headSha` alone: preflight with
`--json headSha,status,conclusion`, step 4 with the same plus
`workflowName`, which it printed but did not filter on. Today
`validate.yml` is the only workflow, and a release commit pushed to `main`
gets only push runs, so no release has yet counted a foreign run. The first
scheduled workflow, or a `pull_request` or `workflow_dispatch` run on the
same commit, would have been counted. The ISO 10383 planner's gap report
named the gap; v1.14.2 closes it before any scheduled workflow exists.

### Rule 33 — A released CHANGELOG heading carries a real date

The v1.14.1 section was committed as `## [1.14.1] — YYYY-MM-DD` (`b0089fb`,
2026-11-29). CI passed, `check_version_consistency.py` passed (it reads
only the version in the brackets), and `release.sh --dry-run` passed (it
grepped for `## [1.14.1]`). The date was written by hand in `bdb4de7`
before the tag. One older released heading fails the new rule:
`## [1.12.5]`, tagged on 2026-11-08 with no date. Released headings are not
edited, so v1.14.2 lists it by name in `UNDATED_RELEASED` in
`tools/check_version_consistency.py`, and the entry must keep matching it.

### Rule 34 — The released heading carries the release date

The v1.14.2 section was committed as `## [1.14.2] — 2026-12-03`
(`a441a21`, 2026-12-03), and the release commit (`49be06a`) and the
annotated tag `v1.14.2` were made on 2026-12-06. Rule 33 passed: the
heading carried a real date. The CHANGELOG therefore records a release
date three days before the release. v1.14.3 adds `--release-date` to
`tools/check_version_consistency.py --released-heading` and passes the
current date from `release.sh` preflight: a real run stops, a dry run
warns. The 1.14.2 heading is not edited.

### Rule 35 — Checks that can turn red without a commit run on a schedule

On 2026-12-06 RustSec published RUSTSEC-2026-0649 and RUSTSEC-2026-0650
against `serde_json`. The next push, the seven v1.14.3 commits
`73b623c..3e8dd67` (2026-12-07), changed no file under `wrappers/rust/`,
and `cargo audit` in `validate.yml` failed it. `2705d3f` updated
`wrappers/rust/Cargo.lock` to `serde_json` 1.0.157 before the release
commit. The same class of check already existed outside CI with no
schedule: `check_snapshot_freshness.py --check-upstream` and
`check_consumers_current.py` ran only when someone remembered them, and
ISO 4217 content drift and SIX List One drift had no check at all.
v1.14.4 adds `.github/workflows/scheduled-checks.yml` (daily, advisory),
`gen_iso4217_snapshot.py --check --at-latest`,
`tools/check_list_one_upstream.py` and a preflight line that prints the
scheduled run's last conclusion without stopping. The push-time audits
in `validate.yml` are kept.

### Rule 32 amendment — The attestation poll counts only the release's run

Keyless Sigstore signing needs a CI identity, so the release's files are
attested by `attest-release.yml` on `release: published`, after
`release.sh` has created the GitHub release on the maintainer's machine.
`release.sh` now waits for that run before writing the report. Selecting it
by commit alone would also count a manual `workflow_dispatch` run that
attests the same tag again, the same mistake Rule 32 removed from the CI
polls; the poll filters on `event == "release"` and the workflow's name.

### Rule 35 amendment — A failing scheduled run opens one issue

Until 2026-12-23 a red scheduled run only emailed the maintainer (GitHub
notifies whoever last changed the cron line), and nothing in the
repository recorded that a scheduled check was failing or since when. ISO
10383's `check-sources.yml` upserts one issue by title with `gh issue`;
Exchange Calendar's `tools/cargo_audit_escalate.py` puts the decision in
an offline-tested Python tool and leaves only the `gh` calls to the
workflow, and its manual runs never touch issues. This registry follows
the second shape: `tools/scheduled_escalate.py` and a final `escalate` job
with `issues: write` on that job only. The paragraph is an amendment to
Rule 35 in `docs/RELEASE_PATTERN.md`, not a new number.

### Rule B amendment — A check that could not run is not a finding

On 2026-12-08 `scripts/release.sh 1.14.4` was started without the
repository's virtualenv. The interpreter on `PATH` had no `pyarrow`.
Preflight printed `FRESHNESS FAIL: python3 tools/export_aggregated.py
--check` and `committed artifact is stale (...)`; the artifact was
current, and the cause was the missing module. The same run showed a
second fault: `export_parquet.py --check` exits 0 without `pyarrow` (a
documented skip), so its comparison passed without running. On
2026-12-06 the test suite had run under another repository's virtualenv
(38 failures). v1.14.5 makes the four `--check` tools that could fail
without saying why (`export_parquet.py`, `export_aggregated.py`,
`gen_consistency_fixture.py`, `gen_withdrawn_doc.py`) exit 2 when
nothing was compared; `release.sh` reports any exit other than 0 and 1
as `TOOL ERROR`, and preflight checks the interpreter and the gate's
modules before anything runs Python. The rule is an amendment to
"Every tool proves its own reachability" in `docs/RELEASE_PATTERN.md`,
not a new number.

### Rule 26 amendment — A stamp belongs to the release it was made for

`tools/gen_registry_release.py`'s docstring said `released_at` is null in
the tagged tree, and its write mode kept any stamped value. The
verification-report commit of each release stamps the tag date; the next
release's step 2 regenerated the manifest and kept it. The tagged trees
show it: `49be06a` (v1.14.2) holds 2026-11-29, the date of v1.14.1;
`63da2ed` (v1.14.3) 2026-12-06; `9f37401` (v1.14.4) 2026-12-07; `95b020a`
(v1.14.5) 2026-12-08, the date of v1.14.4, which is also its own tag date,
so v1.14.5's report commit changed nothing in the file and touched two
files instead of three. The first stamped tree is v1.12.7's report commit;
every tag from v1.12.8 to v1.14.5 carries the previous release's date. The
tags are not moved. v1.15.0 keeps a stamp only for the same version, and
the step-2 gate runs `--check --release`, which requires null.
