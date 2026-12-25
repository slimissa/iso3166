# Tool audit

This file is the tool inventory for the registry: which tools exist,
whether each has a `--check` mode, and whether it runs in CI
(`.github/workflows/validate.yml`) and in the release gate
(`scripts/release.sh`). It is the counterpart to two other files:

- [`RELEASE_PATTERN.md`](./RELEASE_PATTERN.md) holds the rules.
- [`README-AUDIT-NOTES.md`](./README-AUDIT-NOTES.md) holds the receipts:
  the specific failure behind each rule and each gap listed here.

This file changes when a tool is added, removed, or wired into (or out
of) CI or the gate. State as of v1.8.0.

Since v1.14.4 a third place runs checks:
`.github/workflows/scheduled-checks.yml`, daily and advisory, never a
gate (Rule 35). It runs `check_snapshot_freshness.py --today` (30 days
ahead), `gen_iso4217_snapshot.py --check --at-tag` and `--check
--at-latest`, `check_list_one_upstream.py`, `check_consumers_current.py`,
and the four dependency audits that CI also runs on push.

A fourth place runs on a release: `.github/workflows/attest-release.yml`
(`release: published`, and manual dispatch with a `tag`) attests the
tag's data files; its subjects are `release_paths.py --attest-subjects`.
`release.sh` waits for that run after step 6 and runs `gh attestation
verify` on `iso3166.json` and `registry_release.json` from the tag
(block `attest-verify`).

`.github/workflows/scheduled-scorecard.yml` runs OpenSSF Scorecard weekly
and uploads SARIF to code scanning. It checks the repository's practices,
not a tool's output, and is never a gate.

`.github/workflows/scheduled-keepalive.yml` runs monthly and enables every
workflow with a `schedule:` trigger, itself included, through the REST
enable endpoint, because GitHub disables the schedules of a public
repository after 60 days without activity. It checks nothing and is never a
gate.

## Category A — Producers

Tools that write committed artifacts.

| Tool | --check | CI | Gate |
|------|---------|----|------|
| `export_sql.py` | yes | yes | yes |
| `export_csv.py` | yes | yes | yes |
| `export_parquet.py` | yes | yes | yes |
| `export_aggregated.py` | yes | yes | yes |
| `sync_wrappers.py` | yes | yes | yes |
| `gen_consistency_fixture.py` | yes | yes | yes |
| `gen_withdrawn_doc.py` | yes | yes | yes |
| `gen_club_memberships.py` | yes | yes (`tests/test_club_memberships.py` runs `--check`) | yes (release preflight) |
| `gen_datapackage.py` | yes | yes (`tests/test_datapackage.py` runs `--check`) | yes (release preflight) |
| `build_introduced_snapshot.py` | yes | yes | yes |
| `build_club_snapshots.py` | yes | yes | yes |
| `gen_iso4217_snapshot.py` | yes | no (needs the network) | yes (`--check --at-tag`) |
| `revendor_iso4217.py` | no (it writes a vendoring) | no | no |

## Category B — Validators

Tools that verify data.

| Tool | CI | Gate |
|------|----|------|
| `validate.py` | yes | yes |
| `check_version_consistency.py` | yes | yes |
| `check_mojibake.py` | yes | yes |
| `check_snapshot_freshness.py` | yes | yes |
| `check_consumers_current.py` | no | no (advisory, network) |
| `check_list_one_upstream.py` | no | no (advisory, network) |
| `check_introduced.py` | via `validate.py` | yes |
| `check_introduced_meta.py` | yes | yes |
| `check_introduced_evidence.py` | yes | yes |
| `check_withdrawal_evidence.py` | yes | yes |
| `check_club_evidence.py` | yes | yes |
| `check_release_claims.py` | no | yes |
| `check_cross_language.sh` | yes | yes |
| `parse_source.py --verify` | yes | yes |

## Category C — Enrichment

Tools that modify the registry.

| Tool | --check | CI | Gate |
|------|---------|----|------|
| `enrich_field.py` | yes | yes | yes |
| `enrich_official_name.py` | yes | yes | yes |
| `enrich_withdrawn.py` | yes | yes | yes |
| `enrich_independent.py` | yes | yes | no |
| `build_withdrawal_dates.py` | no (`check_withdrawal_evidence.py` checks the result) | via the checker | via the checker |

## Category D — Release helpers

Tools that `scripts/release.sh` calls to build the release itself.

| Tool | --check | CI | Gate |
|------|---------|----|------|
| `release_paths.py` | no (prints a list) | via `tests/test_release_paths.py` | yes (step 3 stages its output; the gate's pytest runs its test) |

## Notes

Rows with a `no` are the gaps. As of v1.14.4 five rows remain:
`check_consumers_current.py` and, since v1.14.4,
`check_list_one_upstream.py` (advisory, network, deliberately outside
both); `gen_iso4217_snapshot.py` (gate only; it fetches its source);
`enrich_independent.py` (CI only); `check_release_claims.py` (gate
only).

- **`gen_iso4217_snapshot.py`.** Its `--check` compares the snapshot
  with a registry file from `slimissa/iso4217`. Since v1.14.3 the gate
  runs `--check --at-tag`, which shallow-clones the tag
  `v<source_version>` named by `tools/iso4217_snapshot.meta.json`,
  refuses a tag that no longer peels to `source_commit` and a file whose
  sha256 is not `source_sha256`, then compares; an unreachable upstream
  exits 2. `CURRENCY_SOURCE` is retired: step 0 refuses it. `--source
  PATH` remains for a manual, offline check. CI does not fetch, so CI
  runs `check_iso4217_snapshot.py` (well-formedness, and the format of
  the three pins) instead.
  `--check --at-latest` (v1.14.4) compares the content of the highest
  stable tag upstream with the committed snapshot, version keys aside;
  it is advisory and runs only in the scheduled workflow (Rule 35).
- **`revendor_iso4217.py`.** Not a check: it writes a new vendoring
  (snapshot and meta file) from a tag and stages nothing. Its offline
  tests use a local bare upstream.

- **`parse_source.py`.** The gate and CI run `--verify` against
  `iso3166.json` (it checks the registry's code sets against the frozen
  sets exactly). CI also runs `--audit`; `--audit` is not in the gate.
- **`enrich_field.py`.** CI (`check-fields`) and the gate run `--check`
  for all seven of its fields: `borders`, `calling_codes`,
  `currency_codes`, `intermediate_region`, `languages`, `subregion`,
  `tlds`.
- **`check_cross_language.sh`.** CI passes six codes (`US GB JP TW XK
  UK`); the gate passes three (`US GB JP`).
- **`validate.py`.** CI adds `--verbose`; the gate does not.

Tools that are not in any category above:

- `check_iso4217_snapshot.py` runs in CI and, from v1.12.3, in the gate
  (after `check_registry_freshness.py`). It checks that
  `iso4217_snapshot.json` is well-formed.
- `iso3166_cli.py` is the command-line interface. CI exercises it in
  the CLI-contract step; it is not a gate step.
- `tests/test_release_force.sh` is a shell test, not a tool. It runs
  `release.sh --force` in a throwaway repository, in CI (`check-force-test`)
  and in the gate.
- `audit_languages.py` is advisory, writes nothing, and runs in
  neither CI nor the gate.
- `build_initial_data.py` and `migrate_notes_to_per_field.py` are
  one-shot tools (the first-cut import and the v1.7.2 citation
  migration). They run in neither. `build_initial_data.py` and its
  input `initial_exceptions.json` live in `tools/archive/` since v1.12.9;
  `parse_source.py --audit` reads the exceptions file from there.
