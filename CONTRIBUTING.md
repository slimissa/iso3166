# Contributing

Thanks for helping improve the ISO 3166 registry.

## Before you start

For anything more than a data correction, **open an issue first**. The
registry is small and deliberate; large PRs that arrive unannounced
are hard to review.

A security vulnerability is not reported in an issue: use GitHub's private
vulnerability reporting, as [`SECURITY.md`](./SECURITY.md) describes. A
wrong code, name or date is a data issue: open an ordinary issue, or follow
"Data corrections" below.

## Downstream notification

Exchange Calendar vendors a byte-for-byte snapshot of `iso3166.json`
and validates that every exchange's `country` field matches this
registry's `name` byte-for-byte. That means two classes of change
require coordinating with downstream consumers before releasing:

## Inbound notifications

The downstream rules above are what ISO 3166 owes its consumers.
This section is the mirror: what ISO 3166 expects to hear from
the registries it consumes.

### From ISO 4217

- Any change to a country code referenced by a currency's
  `countries[].code` field
- Any change to a currency's `classification` that affects a
  value in ISO 3166's `currency_codes[]`
- Any change to a numeric code that affects the numeric-to-alpha-2
  join

### From Exchange Calendar

- Any change to an exchange MIC that affects ISO 3166's future
  cross-registry work

### General rule

Name changes and status changes in an upstream registry get
coordinated, not shipped silently. The release notes are the
current notification channel. Neither repo has an automated
mechanism.

### Findings from tools and other repositories

Before acting on a finding from qlf-sentinel or a sibling registry,
`git fetch origin` and compare the SHA the finding names with
`origin/main`. A finding against a stale copy is re-checked, not
applied ([`docs/RELEASE_PATTERN.md`](./docs/RELEASE_PATTERN.md), Rule 30).

## No live corruption examples in docs

Any doc that shows a corruption class by example will trigger the
check that detects it. `tools/check_mojibake.py` scans every text
file, including its own docstring and the CHANGELOG.

Two escapes, both valid:

1. Describe the corruption in prose. "The circumflexed o becomes
   four bytes when a file is decoded as Latin-1 and re-encoded as
   UTF-8" rather than embedding the corrupted string.
2. Mark the file with `# mojibake-scan: skip` on the first line.
   Reserved for test fixtures that deliberately contain corruption.

This generalizes beyond mojibake: any pattern-based check will
find its own explanation. The rule is the same for both.

### Renaming a country

Changing any entry's `name` is a **breaking change** for byte-equal
consumers. Examples:

- `Turkey` → `Türkiye` (2022)
- `Czech Republic` → `Czechia` (2016)
- `Macedonia` → `North Macedonia` (2019)

These are never patch releases. They require:

1. An entry in `CHANGELOG.md` under a `### Breaking` heading
2. A minor or major version bump, not a patch
3. A note in the release's GitHub body naming the affected codes
4. A heads-up to downstream consumers

### Changing a code's status

Reassigning an alpha-2 (as happened with `AI` and `SK`) or withdrawing
a code that any downstream consumer references will break their CI.

Before releasing:

1. Note the code and its new status in the CHANGELOG
2. Include the succession chain (`replaced_by`) if applicable
3. If a downstream consumer's snapshot references the code, notify them

A downstream CI failure is the correct outcome — it forces a
conversation. But it should be anticipated, not discovered.

### Notification checklist

Before tagging a release:

- [ ] Does any entry's `name` differ from the previous release?
- [ ] Has any code changed status?
- [ ] Has any code been added to or removed from `countries.active`?

If any answer is "yes", the release notes must say so explicitly.

## Data corrections

1. Edit `iso3166.json`.
2. Run the validator and resolve any errors:

   ```bash
   python3 tools/validate.py iso3166.json --strict-count
   ```

3. Cite a first-party source in the commit message: ISO 3166 online
   browsing platform, the UN M49 overview export, IANA's ccTLD
   registry, or the ITU's E.164 list.
4. Submit a PR.

### What counts as a first-party source

- **ISO 3166-1** — `https://www.iso.org/iso-3166-country-codes.html`
  and `https://www.iso.org/obp/ui/#search/code/`
- **UN M49** — `https://unstats.un.org/unsd/methodology/m49/`
- **IANA ccTLDs** — `https://www.iana.org/domains/root/db`
- **ITU-T E.164** — `https://www.itu.int/`
- **ISO 3166-3** — the standard itself

Third-party aggregators (Wikipedia, countrycode.org, blog posts, CSVs
from unrelated projects) are **not acceptable** as the origin of a
field. If a value can't be traced to a first-party source, it stays
`null`. An empty field is honest; a wrong field is not.

## Adding a new code

When ISO assigns a new alpha-2 code:

1. Add the entry to the `active` array in `iso3166.json`.

2. Update `tools/parse_source.py`:

   ```bash
   python3 tools/parse_source.py --bootstrap iso3166.json > /tmp/fresh.txt
   ```

   Diff `/tmp/fresh.txt` against the frozen sets in `parse_source.py`
   and paste the updated sets in.

3. Regenerate every derived artifact:

   ```bash
   python3 tools/export_sql.py
   python3 tools/export_csv.py
   python3 tools/export_parquet.py
   python3 tools/sync_wrappers.py
   python3 tools/gen_consistency_fixture.py
   ```

4. Bump `VERSION` and `meta.version` (minor bump).

5. Add a `CHANGELOG.md` entry citing the ISO amendment.

6. Run the full check:

   ```bash
   python3 tools/check_version_consistency.py
   python3 tools/validate.py iso3166.json --strict-count
   bash tools/check_cross_language.sh US
   ```

## Removing or withdrawing a code

Do not simply delete an entry. ISO 3166 withdrawals move a code from
`active` to `withdrawn` with a `withdrawal_date` and, where applicable,
a `replaced_by` list. See
[`docs/decisions/withdrawn-codes.md`](./docs/decisions/withdrawn-codes.md).

## Wrapper contributions

Each wrapper has its own test suite and reads the shared fixture at
`tests/cross_language_consistency.json`. Adding a test case means
editing the fixture, not the wrapper's tests. See the fixture's
`_comment` field.

After changing any wrapper:

```bash
bash tools/check_cross_language.sh --probe-list   # the codes CI and the release gate probe
```

must exit 0.

## Tooling

```bash
python3 -m venv .venv
source .venv/bin/activate
make dev-install
```

`make dev-install` runs `pip install -r requirements-dev.txt -c constraints.txt`
and `pip install -e wrappers/python`, the two installs CI makes.
`requirements-dev.txt` lists `jsonschema` (for the validator) and
`pyarrow` (for the Parquet exporter). Neither is a runtime dependency
of the registry data. The wrapper is installed separately because CI
audits `requirements-dev.txt` with `pip-audit --strict`, which refuses a
local package; without it the wrapper tests fail.

## CI

As of v1.15, every push to `main` runs 23 jobs:

- `validate-json` — seven-layer validator + ground-truth verify, on a
  matrix of Ubuntu × Python versions.
- `check-version-consistency` — `VERSION` vs. `meta.version` vs.
  `CHANGELOG` vs. Parquet footer.
- `check-iso4217-snapshot` — the ISO 4217 snapshot parses, has no
  duplicates, and has consistent meta counts.
- `check-wrapper-sync` — bundled JSONs and the fixture are fresh.
- `check-sql-export`, `check-csv-export`, `check-parquet-export` —
  derived artifacts match a fresh generation.
- `check-cli` — exit codes 0/1/2/3; `--csv` byte-identical to
  `iso3166.csv`.
- `check-docs` — README counts match `iso3166.json`.
- `check-withdrawn` — the withdrawn set is complete.
- `check-withdrawn-doc` — `docs/WITHDRAWN.md` is current.
- `check-fields` — every enriched field is complete (eight `--check` runs).
- `check-state-doc` — `docs/STATE.md` matches the tree.
- `check-docs-match-tree` — README, ENRICHMENT, PROVENANCE, CONTRIBUTING and LAYERS match the tree.
- `check-mojibake` — no UTF-8/Latin-1 corruption in text files.
- `check-snapshot-freshness` — no vendored snapshot is past its `review_by`.
- `check-snapshots` — the introduced and club snapshots reproduce from
  their generators, and the introduced snapshot's sibling meta file is
  complete.
- `check-force-test` — `tests/test_release_force.sh`: `release.sh --force`
  resume mode, in a throwaway repository.
- `cross-language` — all four wrappers agree.
- `wrapper-python`, `wrapper-javascript`, `wrapper-go`, `wrapper-rust`
  — language-specific test suites.

A red job names the failing command and the exact assertion. Every
command the CI runs is also runnable locally.

## Dependabot pull requests

[`.github/dependabot.yml`](./.github/dependabot.yml) opens version
updates weekly for five ecosystems: `cargo` (`wrappers/rust`), `gomod`
(`wrappers/go`), `npm` (`wrappers/javascript`), `pip` (the root
`requirements-dev.txt`) and `github-actions`. Minor and patch updates
come as one grouped pull request per ecosystem; a major update comes on
its own; at most 5 are open per ecosystem.

- CI must be green before merging; a Dependabot pull request is merged
  like any other, never with a red or pending check.
- A change to a lock file or a tool-time pin alone (no data value, no
  public API) gets one CHANGELOG line under `## [Unreleased]` when it is
  merged: `### Security` when it fixes an advisory, as for `serde_json`
  1.0.151 → 1.0.157 in `wrappers/rust/Cargo.lock` in v1.14.3
  (RUSTSEC-2026-0649, RUSTSEC-2026-0650), and `### Changed` otherwise.
- `pyarrow` is pinned twice, in `requirements-dev.txt` and in
  `constraints.txt`, and the Parquet exports' bytes depend on it. A
  Dependabot bump touches only the first, so CI fails until both pins
  and the regenerated exports land in the same pull request.
- An action's major version (`github-actions`) changes its pin in every
  workflow that uses it; read the action's release notes for changed
  inputs or permissions before merging.

## Release prerequisites

To run `scripts/release.sh <version>` on a fresh machine, install:

- bash, git, `gh` (authenticated: `gh auth status`), python3
- `cargo`, and the clippy component: `rustup component add clippy`
  (the gate runs `cargo clippy --all-targets -- -D warnings`; needed since
  v1.10.1)
- node and go, which `tools/check_cross_language.sh` runs in the gate
- `make dev-install` inside the repository's virtualenv, `.venv` (see Tooling).
  Preflight checks it first: `python3` on `PATH` must be `.venv/bin/python3`
  and `pyarrow`, `pandas`, `jsonschema` and `yaml` must import, or the run
  stops. `ISO3166_ALLOW_SYSTEM_PYTHON=1` accepts another interpreter with a
  warning; the imports are checked either way.

CI installs all of these by default. A local release machine needs them added
once. `scripts/release.sh` does not need bash 4 features: it uses no
associative arrays or `mapfile`.

## Release claims

Every CHANGELOG version must have a matching entry in
`tools/release_claims.json`. Each entry lists machine-checkable
assertions about what shipped: a file exists, a file contains a
specific string, a section was added.

The release gate runs `tools/check_release_claims.py $VERSION` and
stops the release on any failing claim. A missing manifest entry
for the version being released is a hard error.

This exists because three consecutive releases shipped CHANGELOG
sections that overstated what shipped. The manifest is the
machine-readable version of the prose.

Write the manifest entry in the same commit as the CHANGELOG
section. If a claim is hard to express as "file contains X", the
claim is probably too vague — sharpen it.

## No tag before CI is green

A tag on a red commit is a lie in the history books. Before tagging
any release:

1. The full CI run for the exact commit being tagged must be green.
2. `python3 tools/check_version_consistency.py` must exit 0.
3. `python3 tools/validate.py iso3166.json --strict-count` must exit 0.
4. `bash tools/check_cross_language.sh US` must exit 0.

If any of those fails, fix it, push, wait for green, and only then tag.

## Commit messages

Format:

```text
<type>: <short summary>

<optional body>
```

Types: `feat`, `fix`, `docs`, `chore`, `refactor`, `test`.

Example:

```text
fix: rename numeric to numeric_code in SQL exports

numeric is a reserved word in several SQL dialects. The JSON field
keeps its name; the SQL column is renamed at export time.

Closes #42.
```

## License

By contributing, you agree that your contributions will be licensed
under the Apache 2.0 license that covers the repository.

## Patch scripts

Inline Python patch scripts are used to modify tools when a direct edit
would be error-prone. Two rules:

1. **Wrap the patch in `set -e`.** Without it, an anchor mismatch raises
   `SystemExit` but the surrounding shell continues to the next command.
   Several v1.3.0 fixes were silently skipped this way.
2. **Print the target before aborting.** A failed anchor should print
   the first 80 characters of the text it looked for, so the reviewer
   can see what's actually in the file.

Example:

    set -e
    python3 - <<'PYEOF'
    from pathlib import Path
    p = Path("tools/some_tool.py")
    src = p.read_text(encoding="utf-8")
    old = "..."
    if old not in src:
        print(f"target not found; first 80 chars: {old[:80]!r}")
        raise SystemExit(1)
    p.write_text(src.replace(old, "new", 1), encoding="utf-8")
    print("patched")
    PYEOF

If the patch script prints "target not found", stop and paste the
message back to the reviewer before running the next command.

## Tag only after CI completes

`gh run watch` returns when a run completes. A `gh run list` query
that shows `status: in_progress` is not a green light. Confirm:

    STATUS=$(gh run list --workflow=validate.yml --limit 1 \
        --json status,conclusion --jq '.[0] | "\(.status) \(.conclusion)"')
    [ "$STATUS" = "completed success" ] || echo "not ready: $STATUS"

Tag only when `STATUS` reads `completed success`.

