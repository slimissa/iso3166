# Changelog

All notable changes to the ISO 3166 registry are documented in this
file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.15.12] — 2026-12-28

`currency_at` no longer answers EUR before a euro-area member joined. It returned an entry's current currency for any date inside the entry's lifetime, so `currency_at("DE", "1990-01-01")` answered `["EUR"]` nine years before the euro existed. The tree knows when each euro-area member joined (the first `from` of its `eurozone_membership`, each an `adopted` record in `tools/club_evidence.json`), and all four wrappers and the repository CLI now use it, for EUR only. The README also drops the byte sizes no check verified.

Consumer impact: behaviour change. `currency_at` returns `None` (not `["EUR"]`) for a euro-area member before its adoption date: JavaScript `null`, Go `nil, false`, Rust `None`, CLI exit 4. For example `DE` before 1999-01-01 and `HR` before 2023-01-01. Unchanged: dates on or after adoption, entries that use EUR without being euro-area members (`ME`, `AD`, `MC`, `SM`, `VA`, territories), every other currency (still the current one, not historical) and withdrawn codes (`DD` on 1990-01-01 is still `["EUR"]`). No data value changes.

### Changed

- `currency_at` / `currencyAt` / `CurrencyAt` / `currency_at` (Python, JavaScript, Go, Rust) and `iso3166 currency-at`: an active entry whose `currency_codes` contain `EUR` and that has a `eurozone_membership` range answers "cannot answer" before the earliest range's `from`. That `from` counts from euro adoption as currency (currency of account), not from euro cash: 1999-01-01 for the founding eleven, while notes and coins came on 2002-01-01, so `DE` on 2000-06-01 is `["EUR"]`.
- Docstrings, both CLIs' `currency-at` help, README (Known traps, the `currency_at` section, Known limitations, FAQ), `docs/QUERIES.md` Query 7 and its worked-examples index (`E88` now `null`; `E89` to `E96` new; later rows renumbered), and a dated amendment in `docs/QUERIES-DECISIONS.md` state the rule: EUR only.
- `tests/cross_language_consistency.json` gains the new cases (DE, HR, BG either side of adoption; ME and AD unchanged), run by all four wrappers.
- `tools/check_docs_match_tree.py` check (s) evaluates every `currency_at` example in Known traps with the EUR rule; a test holds its evaluation equal to the Python wrapper's.
- `docs/JOINS.md` boundary citations follow the lines they cite.

### Removed

- README: the on-disk and in-memory byte sizes of `iso3166.parquet` (44,233 and 388,327, measured at v1.14.0, no longer true) and the byte size of `countries_by_region.parquet` (now a pointer to `datapackage.json`, which `gen_datapackage.py --check` verifies).

### Added

- `tests/test_currency_at_euro.py`: the case table on the Python wrapper and the repository CLI, every member on the day before and on its adoption day, non-members unchanged, every `from` the rule reads backed by an adopted ledger record.
- `tests/test_readme_no_byte_sizes.py`: README may not state a size in bytes, KB or MB that no check verifies.

## [1.15.11] — 2026-12-28

README truth pass. The README said 25 withdrawn entries where `iso3166.json` holds 30 (25 withdrawn-only codes plus the 5 dual-status codes `AI`, `BQ`, `BY`, `GE`, `SK`), and 11 version sites where `tools/version_axes.json` lists 12. Both are corrected, and `tools/check_docs_match_tree.py` now computes those numbers from the tree, so they cannot drift again. A new "Known traps" table names the mistakes the data invites, and `docs/JOINS.md` states the boundary convention (#104).

Consumer impact: none. No data value or API behaviour changes; documentation corrections and new checks.

### Fixed

- README: withdrawn entries are 30, not 25, in the at-a-glance row, the structure sentence, the JSON example (`count_withdrawn`), the export rows sentence (252 + 30) and the null-`introduced` sentence (29 of the 30 are null; `CS` has one).
- README: withdrawn entries carry 22 fields (the summary said 21, the at-a-glance row twenty, the field reference twenty-one), and the SQL `countries` table has 25 columns, not 24.
- README: the at-a-glance version-site row says 12 sites, 7 bumped by `scripts/release.sh`, 3 regenerated. `docs/RELEASE_PATTERN.md` gave ISO 3166 eight sites in one place and eleven in another; both say twelve.
- `docs/QUERIES.md` "Known Nulls": 29 of the 30 withdrawn entries have a null `introduced`, not 24.
- `docs/ENRICHMENT.md` `tlds`: one value for 244 of the 249 entries that carry the list, not 248; `BL`, `BQ`, `EH`, `MF` and `UM` have an empty list.
- The `currency_at` docstrings of the four wrappers say what "24 of 25" counts: 24 of the 25 withdrawn-only codes (a dual-status code answers from its active entry).

### Added

- README "Known traps", after the at-a-glance table: `currency_at` is not historical (`DE` on 1990-01-01 returns `EUR`); `CS` is Serbia and Montenegro, not Czechoslovakia; dual-status codes need `(alpha_2, status)`; a null `region` needs `IS NOT DISTINCT FROM`; club and `introduced` values are only as good as their ledger verdicts.
- `docs/JOINS.md` "Boundary convention: end dates are inclusive": a club `to` and a `withdrawal_date` are the last day in force; the lines that implement it; how to join with ISO 10383's exclusive `expiration_date`.
- `tools/check_docs_match_tree.py` checks (p) README entry counts, (q) withdrawn-only counts in README, `QUERIES.md`, `PROVENANCE.md` and the four wrapper docstrings, (r) version-site counts from `tools/version_axes.json`, (s) every fact of the Known traps table. All compute from the tree.
- Tests: `test_docs_entry_counts.py`, `test_docs_version_site_counts.py`, `test_known_traps.py` (one wrong number or contradicted fact per site, and a data change under the unchanged docs), `test_joins_boundary.py` (each cited file:line holds its comparison).

### Changed

- The `currency_at` docstring and the `currency-at` help of both CLIs open with "Not historical:". Behaviour is unchanged.

## [1.15.10] — 2026-12-27

ISO 4217 snapshot re-vendored from v2.0.0. `tools/iso4217_snapshot.json` follows slimissa/iso4217 v2.0.0 (tag `v2.0.0`, commit `3b2135bc51ba6516013f408a0a02bf4746c48430`, `iso4217.json` sha256 `434303a6…b977c`), a breaking release of the source: 178 active codes (was 164) and 129 withdrawn (was 138). No `iso3166.json` value changes: no `currency_codes` value uses an added or a removed code.

Consumer impact: none to `iso3166.json` or its exports. The vendored snapshot and its meta change; `registry_release.json`'s `vendors` entry and `docs/STATE.md` follow.

The pin moves; the guarantees do not. Since v2.0.0 iso4217's `active` list is all of List One, funds and X-codes included, so `currency_codes` would have accepted XAU, XTS or XXX. The snapshot now keeps each active code's classification, and `tools/validate.py` accepts only `circulating` codes.

### Added

- `classification` in `tools/iso4217_snapshot.json`: every active code mapped to the `classification` of its iso4217 entry (the nine values of iso4217's schema 2.0.0; 154 of the 178 are `circulating`). `tools/gen_iso4217_snapshot.py` writes it and refuses (exit 2) a source active entry without one or with an unknown value; `tools/check_iso4217_snapshot.py` checks that it names exactly the active codes with known values; `--check --at-latest` names a changed classification.
- `tools/validate.py` layer 4: a `currency_codes` value whose classification is not `circulating` is an error naming the code and its class, and a snapshot without the map is an error. All 153 codes `iso3166.json` uses are `circulating`: no data change.
- `tests/test_currency_circulating.py`: one mutation per non-circulating class present in iso4217 v2.0.0 (BOV `fund`, XAU `precious_metal`, XTS `testing`, XXX `no_currency`, XBA `bond_market_unit`, XDR `supranational_unit`, VED `indexation`) is rejected, naming the code and its class, by the layer and by the CLI. It fails closed: a missing map, a code in use missing from the map, or a value outside the enum (`foo`) is an error in `validate.py` and in the checker, never a pass; the generator refuses a source without classification.

### Changed

- `tools/iso4217_snapshot.json` and `tools/iso4217_snapshot.meta.json`, written by `tools/revendor_iso4217.py --tag v2.0.0`: `source_version` 2.0.0, `source_commit`, `source_sha256`, `snapshot_sha256`, `vendored_from`, `vendored_at` (the commit's date) and `review_by` (`vendored_at` + 3 months, `tools/cadence.py`); `refresh_cadence` stays `quarterly`. The three code groups, each with the reason iso4217's CHANGELOG 2.0.0 section gives at the tag:
  - **active + XAD, XAG, XAU, XBA, XBB, XBC, XBD, XDR, XPD, XPT, XSU, XTS, XUA, XXX** (14). iso4217: "The 14 X-codes of List One are active ISO codes"; `currencies.active` is "exactly List One". Its classification values for them come from "ADR 0003 Amendment 1, Accepted 2026-12-25".
  - **withdrawn + AYM** (1). iso4217: "**AYM is added** to `currencies.withdrawn`", "from List Three".
  - **withdrawn − ADF, ARL, ARM, MCF, MKN, SML, VAL, YUG, YUO, YUR** (10). iso4217: "Six codes that ISO never listed leave `currencies.withdrawn` for the new top-level `historical_non_iso` list" (ARL, ARM, MCF, MKN, YUR, and the synthetic MXN_OLD, which this snapshot never kept), and "**Five codes are removed**: ADF, SML, VAL, YUG, YUO", for "no source for its existence".
- The tests that pinned v1.9.7 move to the new pin. The fake upstreams of `tests/test_gen_iso4217_at_tag.py`, `tests/test_gen_iso4217_at_latest.py` and `tests/test_revendor_iso4217.py` now read the vendored tag, its date and the next and older releases from `tools/iso4217_snapshot.meta.json` (`tests/_iso4217_upstream.py`), so the next re-vendor does not break them. The literal pins move (`tests/test_snapshot_meta.py`, `tests/test_gen_registry_release.py`, `tests/test_currency_codes_in_list_one.py`, the anchor of the XCG mutant in `tests/test_xcg_mutants.py`, `tests/test_gen_iso4217_at_tag.py`'s committed pins); the facts they guard do not.
- README: the snapshot's counts, the re-vendor command, the tree comments and the reverse-edge row name v2.0.0.
- `tests/test_no_unshipped_versions_in_docs.py` reads `v<source_version>` of the vendored ISO 4217 snapshot, on a line that names ISO 4217, as slimissa/iso4217's release and not this registry's version (the README now names `v2.0.0` of iso4217 on three such lines); a new test shows that the same tag on another line, and any other number on that line, is still refused.
- `tools/consumers.json` and `docs/JOINS.md`: the registries that vendor `iso3166.json` re-read from their code at `main` on 2026-12-26 (ISO 4217 `36d0588`, ISO 10383 `d3e39f9`, Exchange Calendar `02e6120`): every entry's `fields_read` is unchanged, so only the read date moves. No new vendor: QLF Sentinel (`2e7e547`) observes this registry's releases and keeps no copy; Corporate Actions (`97c29ee`) references none; Asset Identifiers (`0a9e5b1`, unchanged) still hard-codes its own list.
- Test counts: root suite 848 -> 863, README total 1184 -> 1199.

## [1.15.9] — 2026-12-26

Per-source licensing and attribution, a keepalive for the scheduled workflows, and the club memberships as a long-format file. `ATTRIBUTION.md` gives each source the registry draws on, the columns and files it feeds, its terms page and what that page says, and the attribution it asks for; `datapackage.json` lists the same sources. `scheduled-keepalive.yml` enables every scheduled workflow each month, because GitHub disables the schedules of a public repository after 60 days without activity. `club_memberships.csv` gives one row per club membership range with the evidence ledger's verdict on each boundary.

Consumer impact: none to existing values. New files: ATTRIBUTION.md, club_memberships.csv; datapackage.json gains sources and one resource.

### Added

- `ATTRIBUTION.md`: one section per source: this repository, ISO 3166-1 (Maintenance Agency, Online Browsing Platform), ISO 4217 via slimissa/iso4217, ITU-T E.164, IANA, the CIA World Factbook, UNESCO UIS, UN M49, ISO 639-3 (SIL International), Wikipedia, EUR-Lex and the Publications Office, EFTA. Each states what the source feeds, its terms page (read on 2026-12-25) and what it says about reuse and attribution, quoted briefly. Where a page states no terms or could not be read (the CIA World Factbook, discontinued; the United Nations Terms of Use; the Wikimedia Terms of Use), it says so and infers no licence. It opens with the scope of the Apache License 2.0: the repository's code, documentation, tests and its own compilation work (selection, arrangement, evidence ledgers); values taken from the sources remain subject to their terms; ISO's statements on the use of ISO 3166 codes are quoted in ISO's words. `tests/test_attribution.py` checks that every source in `docs/ENRICHMENT.md`, every snapshot meta and every `datapackage.json` source has a section.
- `meta.terms_url` and `meta.terms_note` in every `tools/*.meta.json`: metadata only, no snapshot value changes. `tools/build_club_snapshots.py` writes them for the four club metas; `tools/revendor_iso4217.py` keeps them (it carries the meta object over).
- `.github/workflows/scheduled-keepalive.yml`: monthly and on manual dispatch, one job with `actions: write` only; it enables every workflow file with a `schedule:` trigger, itself included, through `PUT /repos/{owner}/{repo}/actions/workflows/{workflow_id}/enable`, the list derived from the files, and prints each result. No commit, no push. `tests/test_keepalive_workflow.py`.
- `tools/gen_club_memberships.py` writes `club_memberships.csv`: `alpha_2, club, from, to, from_verdict, to_verdict`, one row per range of the four club snapshots (112 rows), the verdicts from `tools/club_evidence.json`, sorted by club, `alpha_2`, `from`; `--check` exits 0, 1 or 2. Release step 2 runs it after `gen_state_doc.py` and before `gen_datapackage.py`; its `--check` joins the artifact freshness checks. It is attested (19 subjects) and listed in `registry_release.json` (19 artifacts). `tests/test_club_memberships.py`.
- `datapackage.json`: the resource `club-memberships-csv`, with an inline Table Schema (enums for `club` and the verdicts, `required` where never empty, `primaryKey` `alpha_2`, `club`, `from`).

### Changed

- `datapackage.json`: the Apache-2.0 `licenses` entry's `title` states its scope; `sources` has one entry per `ATTRIBUTION.md` section, the repository first; every resource's `description` points to `ATTRIBUTION.md`. Only Data Package 2.0 properties.
- README (section 23, the licence's scope and `ATTRIBUTION.md`; section 7, a `club_memberships.csv` subsection; section 8, the Data Package paragraph; section 14, five workflows; section 15, step 2; the layer table, `make package`, the contributing steps, the documentation index, the trees), `docs/AUDIT.md`, `docs/LAYERS.md` and the Makefile follow.
- Test counts: root suite 820 -> 848, README total 1156 -> 1184.

## [1.15.8] — 2026-12-25

A first-party evidence ledger for the club membership dates: `tools/club_evidence.json` holds one record per range boundary of the four club snapshots, with the document that states each date when one has been read, and `tools/check_club_evidence.py` checks it in CI and in the release gate. 77 of the 115 boundaries are adopted on first-party text, none is in conflict, 38 are unconfirmed; the snapshots and their values are unchanged.

Consumer impact: none. No data value changes; a new evidence ledger and its check.

### Added

- `tools/club_evidence.json`: one record per range boundary (every `from`, every non-null `to`) of `tools/{eu_membership,eea_membership,eurozone_membership,customs_union}_snapshot.json`: 29, 32, 21 and 33. Each record has `club`, `alpha_2`, `boundary`, `value` (the snapshot's date), `event`, `class` (`first_party` or `lead`), `verdict` (`adopted`, `conflict`, `unconfirmed`), `documents` (title, issuing body, identifier, URL, the passage, the date it states, the date read) and `note`.
- The evidence read: 14 EEA boundaries adopted. The 2004 enlargement (10 states, entry into force 2005-12-06), the 2007 enlargement (Bulgaria and Romania, 2011-11-09) and the 2014 enlargement (Croatia, 2025-02-19) from the footnotes of the EEA Agreement's consolidated text published by EFTA, which give each enlargement agreement's Official Journal reference, provisional application and entry into force (each snapshot date is the entry into force); Liechtenstein (1995-05-01) from EEA Council Decision No 1/95, Articles 6 and 7(1), with the EFTA Annual Report 1995. Then 21 more from the Official Journal of the EU: the 17 EEA boundaries of 1994-01-01 from the notice "Information concerning the date of entry into force of the Agreement on the European Economic Area and of the Protocol adjusting the Agreement on the European Economic Area" (OJ L 1, 3.1.1994, p. 606); the euro adoptions of Croatia (Council Decision (EU) 2022/1211, Article 1: 2023-01-01) and Bulgaria (Council Decision (EU) 2025/1407, Article 1: 2026-01-01); Latvia (Council Decision 2013/387/EU: 2014-01-01) and Lithuania (Council Decision 2014/509/EU: 2015-01-01) on their decisions' titles, the copy read lacking Article 1. Then 21 more from Official Journal PDFs downloaded from EUR-Lex by the maintainer (each cited with its sha256): the eleven founding euro states from Council Decision 98/317/EC, Article 1 (1999-01-01); Greece (2000/427/EC, 2001), Slovenia (2006/495/EC, 2007), Cyprus and Malta (2007/503/EC and 2007/504/EC, 2008), Slovakia (2008/608/EC, 2009) and Estonia (2010/416/EU, 2011) from Article 1 of each decision; Latvia and Lithuania now also on Article 1; Denmark, Ireland and the United Kingdom from Article 2 of the 1972 Treaty of Accession (1973-01-01) and Greece from Article 2 of the 1979 Treaty of Accession (1981-01-01). The euro area is fully backed (21 of 21). Then the United Kingdom's three `to` boundaries: the EU's 2020-01-31 from European Council Decision (EU) 2019/1810, Article 1(1) (the Article 50(3) TEU period extended "until 31 January 2020", the last day of membership), with the OJ notice of the Withdrawal Agreement's entry into force on 1 February 2020 as a second document; the customs union's and the EEA's 2020-12-31 from the Withdrawal Agreement, Article 126 (the transition period ends on 31 December 2020), with Article 127(1) (Union law applies to and in the United Kingdom during it) and Article 129(1) (the United Kingdom stays bound by the Union's international agreements). The EEA record's event is the end of the EEA Agreement's application, not of Contracting Party status, which ended on 31 January 2020; its note says it becomes a conflict if the snapshot means the latter. The EEA is fully backed (32 of 32). Then 18 EU accessions from the entry-into-force article of each treaty of accession, read on its EUR-Lex page (cited with the saved page's sha256): Spain and Portugal (1985 Treaty, Article 2(2), OJ L 302, 15.11.1985: 1986-01-01), Austria, Finland and Sweden (1994 Treaty, Article 2(2), OJ C 241, 29.8.1994: 1995-01-01), the ten states of the 2003 Treaty (Article 2(2), OJ L 236, 23.9.2003: 2004-05-01), Bulgaria and Romania (2005 Treaty, Article 4(2), OJ L 157, 21.6.2005: 2007-01-01) and Croatia (2012 Treaty, Article 3(3), OJ L 112, 24.4.2012: 2013-07-01). The other 38 boundaries are unconfirmed: the six founding states' EU entry (1958-01-01; the Treaty of Rome is not on EUR-Lex under its CELEX number) and 32 customs-union boundaries, whose dates for acceding states raise a question of meaning (duties were abolished in stages after accession) for the maintainer to settle before any evidence is read.
- `tools/check_club_evidence.py`: exit 0 when every boundary has exactly one record, every value equals the snapshot, every `adopted` or `conflict` record is first-party with a passage and an identifier and (for `adopted`) a document stating its date, a `lead` record is `unconfirmed`, and no first-party record cites Wikipedia; exit 1 on a violation; exit 2 when a file is missing or malformed. It prints counts per club and verdict. In the release gate (37 checks) and in CI (`check-snapshots`). `tests/test_check_club_evidence.py` (24 tests: the invariants and a mutation per rule).

### Changed

- `docs/decisions/club-memberships.md`: a dated amendment (2026-12-24): the first-party ledger is the evidence for the club dates; Wikipedia remains the lead that located them; values change only through adopted first-party evidence in a later data release.
- README (club provenance paragraph, the gate table and counts, the auxiliary checks, the CI table, the trees; section 24 item 1, whose evidence part has shipped), `docs/PROVENANCE.md`, `docs/AUDIT.md` and `docs/STATE.md` follow. The snapshots, their `.meta.json` files and `tools/build_club_snapshots.py` are unchanged.
- Test counts: root suite 796 -> 820, README total 1132 -> 1156.

## [1.15.7] — 2026-12-24

A Frictionless Data Package descriptor: `datapackage.json` describes the four CSV/TSV exports, `iso3166.json` and the two Parquet files, each with its size and SHA-256, and the delimited exports share one Table Schema, `tableschema.json`. Both are generated, checked byte for byte, listed in the release manifest and attested with each release. Integrity and hardening is complete and leaves the roadmap.

Consumer impact: none to existing files. A new file, datapackage.json, describes the exports; no data value changes.

### Added

- `tools/gen_datapackage.py` writes `datapackage.json` (Data Package 2.0: `$schema` `https://datapackage.org/profiles/2.0/datapackage.json`, `name` `iso3166`, title, description, `version` = VERSION, `homepage`, `licenses` Apache-2.0 with `LICENSE`, `sources`) and `tableschema.json`. Resources: `iso3166-csv`, `iso3166-european-csv`, `iso3166-excel-csv`, `iso3166-tsv` (`type` `table`, the shared schema by path, each with its own dialect; the excel file's BOM is named in its description, the specification having no dialect property for it), `iso3166-json` (its JSON Schema, `schema.json`, named in the description, a resource's `schema` being a Table Schema), `iso3166-parquet` and `countries-by-region-parquet` (format `parquet`, no hand-written schema); every resource with `bytes` and `hash` (`sha256:<hex>`). No SQL resources. `--check` exits 0 when both files match, 1 when either is stale, 2 when a described file or VERSION is missing. Deterministic: sorted keys, two-space indent, trailing newline, no timestamp.
- `tableschema.json`: 26 fields in CSV order; `string`, `boolean` (`independent`) and `date` (`last_verified`, `withdrawal_date`, `introduced`); `numeric` a string with the pattern `^[0-9]{3}$`; `constraints.enum` on `status`; `required` on the seven columns with no empty cell; `missingValues` `[""]`; no `primaryKey`; `uniqueKeys` `[["alpha_2", "alpha_4"]]` (null values are excluded from a unique-key check, and the data satisfies it either way). The ten list and club columns are `string`, the `|` separator named in their descriptions: the specification's `list` type is not accepted by its own 2.0 Table Schema profile.
- Release integration: `scripts/release.sh` step 2 runs the generator after `gen_state_doc.py` and before `gen_registry_release.py`, and its `--check` joins the preflight's artifact-freshness checks (stage 1 only: the descriptor carries the sha256 of `countries_by_region.parquet`, whose bytes vary with the pandas version recorded in its footer); `datapackage.json`'s `version` is the site `datapackage-version` in `tools/version_axes.json` (`generated_by` the generator); `release_paths.py` derives both files, `registry_release.json` lists them (18 artifacts), and `ATTESTED_PRODUCERS` gains the generator (18 attested subjects).
- `tools/schemas/`: the Data Package 2.0 package and Table Schema profiles (JSON Schema draft-07), vendored byte for byte from the specification's repository at its 2.0 tag (Unlicense), each with a `.meta.json` (source URL, commit, retrieval date, sha256, licence).
- Tests: `tests/test_datapackage.py` (22: the check, the resources, every `bytes` and `hash`, the shared schema against the header of all four files and every cell of `iso3166.csv`, the unique key, a one-byte mutation that makes `--check` exit 1, a missing file that makes it exit 2), `tests/test_datapackage_profile.py` (7: both files against the vendored profiles, each profile against its meta).

### Changed

- README: a "Data Package" subsection in section 8, the trees, the version-site table (twelve sites), the manifest count (18); section 24 loses its first item, integrity and hardening, and the other five keep their order. `docs/LAYERS.md` and `docs/AUDIT.md` list the generator. `tests/test_release_force.sh` scenario 10 counts the freshness checks from `release.sh` instead of a fixed 8.
- `constraints.txt` pins `pandas==3.0.6`, the version recorded in the footer of the committed `countries_by_region.parquet`: pandas writes its version into the file, so another pandas regenerated the aggregate with different bytes (pyarrow was already pinned). `tests/test_pip_pins.py` checks that the pin matches the footer. The `release.sh` comments that blamed the pyarrow version now name pandas.
- README "Data Package": validation is shown resource by resource (the four delimited exports and `iso3166.json`, each VALID); whole-package validation exits 1 with frictionless 5.21 because of two defects in its Parquet support (list-column detection on `iso3166.parquet`, no byte count for Parquet), stated there.
- Column counts: README section 8 and `tools/export_csv.py` now say 26 columns (they said 25 and 24); the docstring no longer calls the club arrays the last four columns.
- Test counts: root suite 766 -> 796, README total 1102 -> 1132.

## [1.15.6] — 2026-12-23

Integrity and hardening, second part: each release's data files are attested in CI with GitHub artifact attestations (Sigstore), and `release.sh` verifies two of them before writing the release's report; OpenSSF Scorecard runs weekly with results in code scanning; Dependabot opens grouped weekly version updates for five ecosystems.

Consumer impact: none. No data value changes; two new workflows, `.github/dependabot.yml`, a new `release.sh` step after the GitHub release, one tool option, documentation and tests. A consumer can now check a downloaded file with `gh attestation verify <file> --repo slimissa/iso3166 --signer-workflow slimissa/iso3166/.github/workflows/attest-release.yml` (GitHub CLI 2.49 or later).

### Added

- `.github/workflows/attest-release.yml`: on `release: published`, and on manual dispatch with a `tag` input to attest an existing tag again, attests the tag's data files with `actions/attest-build-provenance@v4` (`subject-checksums`, each subject named by its path): `iso3166.json`, the ten exports, the four wrapper copies and `registry_release.json`. The subjects are `tools/release_paths.py --attest-subjects`, run from the workflow's commit against the tag's tree; a missing subject fails the run. Workflow permissions are empty; the job has `contents: read`, `id-token: write`, `attestations: write`.
- `tools/release_paths.py --attest-subjects [--root DIR]`: the attested subset of the release paths (the registry and the outputs of the export generators, `sync_wrappers.py` and `gen_registry_release.py`); exits 1 when a subject is missing or `iso3166.json` or `registry_release.json` is not derived.
- `scripts/release.sh`, block `attest-verify` after step 6: waits for the `attest-release` run on the tag (event `release`, the workflow's name and the tag's commit; every 15s, at most 10 minutes, at most 180s to start), then runs `gh attestation verify --signer-workflow slimissa/iso3166/.github/workflows/attest-release.yml` on `iso3166.json` and `registry_release.json` from the tag (`--repo` alone would accept any workflow of the repository). Success prints one line; a failure stops the release before its report with the run URL and `gh workflow run attest-release.yml -f tag=vX.Y.Z`. The tag is never moved. `--dry-run` prints what it would wait for and verify. `attest-release.yml` is in `POLLED_WORKFLOWS`. The verification report records the result (`Attestation:`; `tools/write_verification_report.py --attestation`).
- `scripts/release.sh`, preflight block `gh-attestation`: the GitHub CLI must offer `gh attestation verify --signer-workflow` (2.49 or later; Ubuntu 24.04 ships 2.45), checked before anything is tagged; a real run stops naming the installed version, a `--dry-run` warns.
- `.github/workflows/scheduled-scorecard.yml`: OpenSSF Scorecard (`ossf/scorecard-action@v2.6.0`) weekly and on manual dispatch; SARIF uploaded to code scanning with `github/codeql-action/upload-sarif@v4`; results not published, so the job holds `security-events: write` alone. The `schedule` prefix keeps it out of `POLLED_WORKFLOWS`.
- `.github/dependabot.yml`: `cargo` (`/wrappers/rust`), `gomod` (`/wrappers/go`), `npm` (`/wrappers/javascript`), `pip` (`/`), `github-actions` (`/`); weekly; minor and patch updates grouped per ecosystem; at most 5 open pull requests per ecosystem. `CONTRIBUTING.md` says how a Dependabot pull request is handled.
- Tests: `tests/test_attest_release.py` (25 tests; the workflow, the subjects, the `release.sh` block against a fake `gh`, the report line, the install step, the `gh-attestation` preflight block), `tests/test_scorecard_workflow.py` (5), `tests/test_dependabot.py` (4); `tests/test_release_ci_poll.py` pins the attestation poll's filter; `tests/test_release_force.sh` scenario 3 checks the report's attestation line.

### Changed

- Rule 32 in `docs/RELEASE_PATTERN.md` gains a dated amendment (2026-12-23): the attestation poll keeps only release runs of `attest-release` on the tag's commit; receipt in `docs/README-AUDIT-NOTES.md`, pinned by `tests/test_release_pattern.py`.
- README (section 14, four workflows; section 15, step 6 and a new "Verify a release" subsection with the `gh attestation verify` commands; the trees; section 24 item 1, which keeps `datapackage.json`), `SECURITY.md` (data integrity, mechanism 5: what an attestation proves and does not), `CONTRIBUTING.md` and `docs/AUDIT.md` follow.
- Test counts: root suite 731 → 766, README total 1067 → 1102.

### Fixed

- `attest-release.yml` installs `requirements-dev.txt` with `constraints.txt` before deriving the subjects. The derivation imports the tag's generators, and `tools/export_aggregated.py` exits 2 on import without pandas; the first manual run, on v1.15.5, failed there before any release depended on it.

## [1.15.5] — 2026-12-23

Integrity and hardening, first part: the vendored ISO 4217 snapshot's own bytes are pinned by `snapshot_sha256`, `tools/gen_registry_release.py --check` validates the manifest against `registry_release.schema.json` before anything else, and a failing scheduled run now opens or updates one issue, which the next green run closes.

Consumer impact: none. No data value changes; one new top-level key in `tools/iso4217_snapshot.meta.json` (Sentinel CC-2 reads only its `meta` object), tools, one workflow job, documentation and tests. No snapshot, export or query result changes.

### Added

- `tools/iso4217_snapshot.meta.json`: top-level `snapshot_sha256`, the sha256 of `tools/iso4217_snapshot.json`'s bytes (`55a2d49f…d000fa5`), next to `source_sha256`, which pins the upstream file; the `$comment` says so. `tools/revendor_iso4217.py` writes it (re-vendoring v1.9.7 still leaves the snapshot byte-identical and adds only this key to a meta without it). `tools/gen_registry_release.py`, in write mode and with `--check`, fails as DRIFT when a vendoring meta's `snapshot_sha256` is missing or differs from the file, naming both hashes, and writes nothing; `tools/check_iso4217_snapshot.py` checks the key's format. `tests/test_snapshot_sha256.py` (9 tests).
- `tools/scheduled_escalate.py`: decides what a scheduled-checks run does to the one issue "Scheduled checks failing" (`upsert`, `close` or `none`) and writes its text, from each job's result, the run URL, the event and whether an issue is open. A failing or cancelled job other than `consumers-current` upserts; every non-advisory job green with an issue open closes it, naming the run; `consumers-current` is listed as advisory and never opens or keeps the issue; a manual run decides `none`. `tests/test_scheduled_escalate.py` (25 tests) covers the decision table and runs the workflow step against a fake `gh`.
- `.github/workflows/scheduled-checks.yml`: a final job `escalate`, `needs:` every other job, `if: always()`, with `permissions: contents: read, issues: write` on that job only (the workflow default stays `contents: read`); it runs the tool, then `gh issue create`, `comment` or `close`. `consumers-current` exports its check's exit code as the output `rc`, because `continue-on-error` reports its result as success. `tests/test_scheduled_workflow.py` pins the job, its `needs` and permissions, and that no other job gains a write permission.
- `tests/test_registry_release_schema_check.py` (16 tests): the committed manifest validates; a missing key, an extra key, a wrong type and a bad date each fail as SCHEMA.

### Changed

- `tools/gen_registry_release.py --check` validates the committed `registry_release.json` against `registry_release.schema.json` (draft 2020-12, with format checking) before its other checks; an invalid file prints one `SCHEMA:` line per error and exits 1. In the schema `tag` is now nullable, like `commit` and `tag_object`. `tools/release_paths.py` lists the schema as the manifest's contract.
- Rule 35 in `docs/RELEASE_PATTERN.md` gains a dated amendment (2026-12-23): a failing scheduled run opens or updates one issue and the next green run closes it; receipt in `docs/README-AUDIT-NOTES.md`, pinned by `tests/test_release_pattern.py`.
- README (section 9 meta sibling and hashes, section 14, gate row 36, the trees, section 24 item 1, which keeps release signing and `datapackage.json`), `SECURITY.md` (the ISO 4217 pins) and `docs/AUDIT.md` follow.
- Test counts: root suite 676 → 731, README total 1012 → 1067.

## [1.15.4] — 2026-12-23

Stale statements corrected. The packaged CLI's docstring now lists the twenty-six subcommands both CLIs register. No document gives unshipped work a version number any more: v1.15.0 shipped on 2026-12-14 as the `withdrawal_date` release, and the roadmap in README section 24 is an ordered list of planned work, each item described by its content and source. A test guards each.

Consumer impact: none. No data value changes; one module docstring of the Python wrapper, one generator string (`docs/WITHDRAWN.md`), documentation and two test files. No snapshot, export or query result changes.

### Changed

- README section 24 is an ordered list without version numbers: integrity and hardening (`snapshot_sha256`, a `registry_release.json` schema, an issue on a failing scheduled run, release signing, `datapackage.json`); club memberships from first-party sources (EUR-Lex, ECB, EFTA); geography, `timezones[]` from IANA tzdb; historical currencies (Unicode CLDR `currencyData`, reconciled with ISO 4217); ecosystem documentation; CSHH and the `(alpha_2, alpha_4)` withdrawn key (the next major version). Not scheduled, in no order: sanctions (waits on a maintainer decision), subdivisions (whether in this repository or a separate registry is undecided), `is_landlocked` (no source chosen), `source_hash` and any other breaking schema change. It replaces the table that numbered sanctions v1.15.0, geography v1.16.0, ecosystem documentation v1.17.0, subdivisions v1.18.0 and the withdrawn key v2.0.0, and the opening paragraph that still said "v1.14.0 is prepared, not released".
- The same plan, without numbers, in `README.md` (sections 6, 14, 20 and the tree), `docs/SCOPE.md` (status line, now as of v1.15.3; table; sanctions, geography and subdivisions sections; "Recorded elsewhere"), `docs/QUERIES-DECISIONS.md` (deferred table: historical currencies, `is_sanctioned_at`, `timezone_of`, `subdivisions_of`, `is_landlocked`), `docs/sanctions-reconnaissance.md` (status line, now as of v1.15.3, and the quoted README line; its findings are unchanged), `docs/withdrawn-completeness.md`, `docs/decisions/README.md` (index row of `withdrawn-alpha4.md`), `docs/WITHDRAWN.md` (through `tools/gen_withdrawn_doc.py`) and `docs/RELEASE_PATTERN.md` (an example tag). "Nothing is scheduled" is gone from SCOPE and section 24. The bodies of the decision records keep their numbers.
- `tests/test_no_unshipped_versions_in_docs.py` (32 tests) fails if a tracked `.md` names a registry version above VERSION, calls a shipped version unshipped, or calls sanctions v1.15.0. `CHANGELOG.md`, `docs/v*-verification.md`, `tools/archive/`, the dated record `docs/SPEC-v*.md` and the decision-record bodies are not read. On the v1.15.3 tree it reports 38 problems on 34 lines in 9 files.

### Fixed

- `wrappers/python/iso3166/cli.py`: the module docstring said twenty-three subcommands and listed twenty-three; both CLIs register twenty-six. It now lists all twenty-six in the repo CLI's order, with the repo CLI's one-line descriptions (`lookup` keeps its note on `--active-only`, which only the packaged CLI has). The README limitation that recorded the stale docstring is removed. `tests/test_cli_docstring_counts.py` (6 tests) counts the subcommands argparse registers in each CLI and checks each docstring's number word and list against them.
- Test counts: root suite 638 → 676, README total 974 → 1012.

## [1.15.3] — 2026-12-22

The ISO 3166 Maintenance Agency Secretariat's answer of 2026-12-15 applied: the six `introduced` dates the registry took from the Online Browsing Platform's change history now cite the ISO 3166-1 newsletters that assign the codes (VI-1, VI-8, VI-10), every date unchanged, and neither an OBP date nor correspondence with ISO can adopt a date any more.

Consumer impact: none. No data value, generated output or wrapper changes; `tools/introduced_evidence.json` (six rows' documents), two ADR amendments and documentation.

### Changed

- `tools/introduced_evidence.json`: `BL` and `MF` cite ISO 3166-1 Newsletter VI-1 (2007-09-21), `BQ`, `CW` and `SX` Newsletter VI-8 (2010-12-15), `SS` Newsletter VI-10 (2011-08-09), each read on the page image with its sha256; the OBP change-history entry of the same date moves to `more_docs` as corroboration. VI-1's pages 7 and 9 keep a draft running header ("Draft ISO 3166-1 Newsletter V-1 (2007-08-24)"): recorded, never adopted.
- `docs/decisions/introduced-evidence.md` and `docs/decisions/withdrawal-date.md`, amendments of 2026-12-22: an OBP change-history entry never adopts a date (it corroborates), and correspondence with ISO never adopts a date (it is cited for procedure only, by date and role). No adopted `withdrawal_date` rested on the OBP.
- `README.md` (sections 2, 7, 19 and 20), `docs/PROVENANCE.md` and `docs/introduced-reconnaissance.md`: the six dates are credited to the series VI newsletters; the Maintenance Agency's answer of 2026-12-15 is recorded (it cannot confirm the 20 codes and Newsletter III-39 asked about without its original records; the original newsletter or edition stays the primary citation). `tests/test_readme_introduced_counts.py` counts series V and series VI separately.
- Succession invariant: with `BQ`, `CW` and `SX` dated by VI-8, the newsletter that deletes `AN`, three more boundaries are proven by one document (`AN` → `BQ`, `CW`, `SX`, 2010-12-15 on both ends); the generated section of `docs/withdrawn-completeness.md` goes from 7 to 10 such boundaries.

## [1.15.2] — 2026-12-15

The Maintenance Agency's answer and the INNORPI request recorded where the registry says what is still awaited, and the release preflight checks the release claims before it touches the tree.

Consumer impact: none. No data, generated output or wrapper changes; documentation, `scripts/release.sh` preflight and one test file.

### Changed

- `README.md` §7 and `docs/introduced-reconnaissance.md`: Newsletters No. 1 to 24 are no longer "awaited". The ISO 3166 Maintenance Agency answered on 2026-12-01 that its historical newsletters are not available for consultation or distribution, and offered to give, per code, the newsletter number and date where it can verify them; a narrowed request (20 codes and Newsletter III-39) was sent on 2026-12-15. INNORPI was asked on 2026-11-30 for the 1974, 1981 and 1988 editions and the conditions to cite them; no answer as of 2026-12-15. Whether an emailed answer can adopt a date is left open for the evidence ADR.
- `scripts/release.sh` preflight runs `tools/check_release_claims.py` for the version being released, before step 1. On 2026-12-14 v1.15.1 had no claims: step 2 stopped on it after step 1 had bumped seven version sites, leaving a dirty tree. `tests/test_release_claims_preflight.py` (3 tests) runs the marked block on its own and pins that it comes before the bump; root suite 635 → 638, total 971 → 974.

## [1.15.1] — 2026-12-15

### Fixed

- Three statements the v1.15.0 tree still made from before v1.14.2 or v1.15.0, found by the v1.15.0 session and left out of its scope:
  - `docs/PROVENANCE.md`, the `introduced` rows of the Sources and Current sources tables: they said 14 active codes and `CS` came from ISO documents and 1 code from Wikipedia. Since v1.14.2 ISO documents date 44 active codes and `CS` (30 newsletters of 1984 to 1997, 8 and `CS` of series V, 6 from the Online Browsing Platform), and Wikipedia dates none. The ISO/TC 46 documents page joins the source column.
  - `tools/build_introduced_snapshot.py`: the `MM` quarantine reason quoted BU's withdrawal date as 1989-12-05; since v1.15.0 it is 1989-12-15 (Newsletter III-1). Text only: the reason is not written to any output, and `--check` reproduces the snapshot unchanged.
  - `docs/AUDIT.md`, Category B: no row for `check_introduced_evidence.py`, which runs in CI and in the gate.

### Changed

- Rust wrapper: `serde`, `serde_core` and `serde_derive` 1.0.229 → 1.0.230 in `wrappers/rust/Cargo.lock`. 1.0.229 is yanked (reported by the Exchange Calendar builder, 2026-12-14; `cargo audit` lists a yanked crate as a warning, so neither CI nor the scheduled audit failed). Lock-only, 6 lines; `Cargo.toml` unchanged; the Rust tests pass.

## [1.15.0] — 2026-12-14

`withdrawal_date` follows the rule `introduced` follows: the printed date of the ISO document that deletes the code, read on the page image, with decision and event dates recorded beside it and never adopted. Ten withdrawn entries change; a ledger, a checker, a builder and a succession invariant come with them. `released_at` is now null in every tagged tree.

Consumer impact: data change for withdrawn entries only. Ten `withdrawal_date` values change (one was null), so `is_active_on`, `active_on` and `currency_at` answer differently for those codes around the old and new dates (for example `DD` on 1990-10-15 is now active; `PU` in 1990 is now `false`, not unknown). No consumer reads `withdrawal_date`, measured at each consumer's `origin/main` (Rule 30): ISO 4217 at `f125a81` reads only the withdrawn rows' `alpha_2`, ISO 10383 at `db454bc` and Exchange Calendar at `dafefdf` do not read the withdrawn list.

### Changed

- **`withdrawal_date` is the printed issue date of the ISO document that deletes the code** ([`docs/decisions/withdrawal-date.md`](docs/decisions/withdrawal-date.md), superseding the v1.0.0 "ISO 3166-3 date" line and complementing Decision 3 of `withdrawn-alpha4.md`). A "Date" printed beside an "issued" or "published" line is recorded as `decided`; an event date (UN M49) as `event`; a month, a year or an unreadable digit sets nothing. Ten values change, through `tools/build_withdrawal_dates.py --apply`, the old value kept in the entry's `note` ("withdrawal_date before v1.15.0: …") and in the ledger:
  - `BU` 1989-12-05 → 1989-12-15 (Newsletter III-1)
  - `DD` 1990-10-03 → 1990-10-30 (Newsletter III-13)
  - `HV` 1984-08-04 → 1984-11-30 (Newsletter No. 26)
  - `JT` 1986-01-01 → 1986-07-14 (Newsletter No. 38, issued; Date 1986-05-05 is `decided`)
  - `MI` 1986-01-01 → 1986-07-14 (Newsletter No. 39, published; Date 1986-05-05 is `decided`)
  - `NT` 1993-07-01 → 1993-07-12 (Newsletter III-46)
  - `PC` 1986-11-03 → 1986-07-14 (Newsletter No. 36, issued; Date 1986-05-05 is `decided`)
  - `PU` null → 1986-05-05 (Newsletter No. 41, which prints one date and no issued line on either side; a sheet with one date is dated by it)
  - `WK` 1986-01-01 → 1986-07-14 (Newsletter No. 40, issued; Date 1986-05-05 is `decided`)
  - `ZR` 1997-05-17 → 1997-07-14 (Newsletter IV-2)
- Unchanged and why: `AN`, `CS`, `TP`, `YU` already equal their newsletter (VI-8, V-12, V-5, V-8); `YD` (III-7 c prints 1990-03-14 on its English side and 1990-08-14 on its French side) and `SU` (III-37's month digit is written over, 03 or 08) are not adopted; `CT`, `NQ` (a year in ISO 3166/MA 201), `GE`, `PZ` (a month in the ISO Bulletin of April 1980) and `FX` (a validity period of years in ISO 3166-3 Info-Service I-2) give no full date; `BY` was renamed, not deleted (III-19); `AI`, `BQ`, `DY`, `FQ`, `NH`, `RH`, `SK` and `VD` have no deleting document in the archive.
- The consistency fixture, `docs/QUERIES.md` (E72, E95, E96, E114 and the prose), the wrapper tests and the historical-entity-resolution example follow the new dates: `active_on("1990-01-01")` is 177 true, 52 false, 48 null (was 51 and 49; `PU` is now `false`), and the `DD` examples move to 1990-10-30 (inclusive) and 1990-10-31.
- `.gitattributes`: a TSV row whose last field is empty ends in a tab, which is data; `git diff --check` no longer flags it.
- README (the `DD` sample, the field reference, coverage, Section 7 and its known gaps), `docs/PROVENANCE.md` (`withdrawal_date` source line), `docs/WITHDRAWN.md` (regenerated), `docs/AUDIT.md`, the decision index (11 decisions, 3 records, 1 draft) and the test counts (root 635, total 971) follow; `registry_release.json` is regenerated.

### Added

- `tools/withdrawal_evidence.json`: one row per withdrawn entry, keyed by `alpha_4`, with the value, the candidate, the `class` (`iso_primary` 14, `inference` 12, `lead_only` 4), the `document` (number, printed date, title, file name, sha256, locator), `decided`, `event`, the `verdict` (adopted 14, unconfirmed 15, conflict 1) and a one-line `reading` of the page. The documents are cited by their file in the maintainer's archive of 2026-11-30 and its sha256; none is committed.
- `tools/check_withdrawal_evidence.py` in CI (`check-snapshots`) and in the release gate (36 checks): one row per withdrawn entry, `adopted` only with `iso_primary` and a document hash, the adopted date equal to the printed date and to `iso3166.json`, a decision date never adopted, and the succession invariant: when one ISO document dates a withdrawn entry and its successor, `withdrawal_date` equals the successor's `introduced` (7 such boundaries: `BU`/`MM`, `CS`/`RS`, `CS`/`ME`, `HV`/`BF`, `TP`/`TL`, `YU`/`CS`, `ZR`/`CD`).
- `tools/build_withdrawal_dates.py`: the one way a `withdrawal_date` changes (`--apply`); it reproduces the committed registry byte for byte.
- A generated section "Succession boundaries" in `docs/withdrawn-completeness.md` (written by `tools/gen_withdrawn_doc.py`, checked by its `--check`): every boundary not dated by one document. One gap remains between two ISO-dated ends: `PU` 1986-05-05 (No. 41) → `UM` 1986-07-14 (No. 37), 70 days.
- Tests (root suite 635, was 593): `tests/test_registry_release_tagged_null.py`, `tests/test_check_withdrawal_evidence.py`, `tests/test_build_withdrawal_dates.py`, `tests/test_succession_invariant.py`, `tests/test_readme_withdrawal_counts.py`, and the pin of the Rule 26 amendment.

### Fixed

- `released_at` is null in every tagged tree. `tools/gen_registry_release.py`'s write mode kept any stamped value, so each release's step 2 carried the previous release's tag date into the tree it tagged. It now keeps a stamp only for the version it was made for, and the step-2 gate runs `--check --release`, which requires null. `docs/RELEASE_PATTERN.md` amends Rule 26 ("A stamp belongs to the release it was made for"), with its receipt in `docs/README-AUDIT-NOTES.md`. The tags are not moved; each tagged tree below holds the wrong date in `released_at` (it should be null), and the right date, the tag's own, is the one the verification-report commit after it stamps:

  | Tag | Tagged tree | `released_at` there (wrong) | Tag date (right) |
  |-----|-------------|-----------------------------|------------------|
  | v1.12.8 | `71488a4` | 2026-11-16 | 2026-11-20 |
  | v1.12.9 | `ec1cf17` | 2026-11-20 | 2026-11-21 |
  | v1.12.10 | `01bea0d` | 2026-11-21 | 2026-11-22 |
  | v1.12.11 | `8217fb1` | 2026-11-22 | 2026-11-22 |
  | v1.12.12 | `907ab4d` | 2026-11-22 | 2026-11-23 |
  | v1.12.13 | `1c171de` | 2026-11-23 | 2026-11-23 |
  | v1.12.14 | `15c55d0` | 2026-11-23 | 2026-11-24 |
  | v1.13.0 | `19e0fb2` | 2026-11-24 | 2026-11-26 |
  | v1.14.0 | `6292b58` | 2026-11-26 | 2026-11-27 |
  | v1.14.1 | `8b031ff` | 2026-11-27 | 2026-11-29 |
  | v1.14.2 | `49be06a` | 2026-11-29 | 2026-12-06 |
  | v1.14.3 | `63da2ed` | 2026-12-06 | 2026-12-07 |
  | v1.14.4 | `9f37401` | 2026-12-07 | 2026-12-08 |
  | v1.14.5 | `95b020a` | 2026-12-08 | 2026-12-08 |

## [1.14.5] — 2026-12-08

Security policy, decision index, documentation of the vendored ISO 4217 snapshot, the `introduced` counts brought to the tree, and a release that checks its interpreter and never reports a check that could not run as a stale artifact.

Consumer impact: none. No data, generated output or wrapper changes.

### Added

- `SECURITY.md`: report through GitHub's private vulnerability reporting (`https://github.com/slimissa/iso3166/security/advisories/new`); acknowledgement within 72 hours, a fix or a remediation plan within 30 days, fixes in the next tag, tags never moved. In scope: the CLI (`--registry`, `ISO3166_REGISTRY`), the four wrappers, the tools that read the network (`gen_iso4217_snapshot.py --at-tag`/`--at-latest`, `revendor_iso4217.py`, `check_list_one_upstream.py`, `check_consumers_current.py`) and the release and scheduled machinery. The List One parser is protected by ElementTree's refusal of external entities and by expat's entity-amplification limit (expat 2.4.0 and later); neither is checked by the tool, and the new test checks both against the Python that runs it. Out of scope: data content, package registries, third-party dependencies (audited on push and daily, Rule 35). Four data-integrity mechanisms with their limits: `registry_release.json`, `docs/PROVENANCE.md`, the ISO 4217 pins, the evidence ledger's document hashes. Linked from README sections 18 and 19 and from `CONTRIBUTING.md`.
- `docs/decisions/README.md`: an index of the 14 files in `docs/decisions/`, one row each, with title, kind (10 decisions, 3 records, 1 draft), status as the file states it, date (stated in the header, or the first commit's date where it states none) and what it decides. The files themselves are not edited. README section 18 now says "13 decision records (10 decisions, 3 records) and one unfiled issue draft" (it said twelve) and links the index.
- README section 9, "The vendored ISO 4217 snapshot": what the snapshot holds and who reads it, the meta sibling (the CC-2 `meta` object and the top-level pins), the gate's `--at-tag` fetch and what fails it, `revendor_iso4217.py`, the two hashes, `--at-latest` against `--check-upstream`, the List One fixture and `check_list_one_upstream.py`, and where each check runs (CI, gate, scheduled).
- Tests (root suite 593, was 540): `tests/test_security_policy.py`, `tests/test_decision_index.py`, `tests/test_readme_vendored_iso4217.py`, `tests/test_readme_introduced_counts.py`, `tests/test_release_python_environment.py`, `tests/test_tool_error_not_stale.py`, and the pin of the reachability amendment. `tests/test_release_force.sh` gains scenario 13 (the interpreter check, its override and a missing module); every throwaway repository there has a `.venv` linked to one shared virtualenv.

### Changed

- README: the `introduced` counts in sections 2, 7 (the five-snapshots table and the Wikipedia exception), 19, 20 and the FAQ follow the tree: 205 of 252 active entries dated, 44 by ISO documents (30 newsletters of 1984 to 1997, 8 of series V, 6 Online Browsing Platform entries) plus withdrawn `CS`, 161 by the 1974 list, none by Wikipedia; 10 quarantined and 34 source-silent nulls. They said 176 dated, 14 by ISO and that ISO "has been asked" for the older newsletters; ISO answered on 2026-11-30, and Newsletters No. 1 to 24, III-39 and the 1974 text are still awaited. `tests/test_readme_introduced_counts.py` computes every number from `iso3166.json` and the evidence ledger and pins each sentence that states one.
- `release.sh` preflight checks the interpreter before anything runs Python: `python3` on `PATH` must be the repository's `.venv/bin/python3` (directory and `sys.prefix`, symlinks resolved) and `pyarrow`, `pandas`, `jsonschema` and `yaml` must import; otherwise it stops, naming the interpreter or the module. `ISO3166_ALLOW_SYSTEM_PYTHON=1` accepts another interpreter with a `WARN:`; the imports are checked either way.
- A check that could not run is not a finding. `export_parquet.py --check` without `pyarrow` exits 2 (it exited 0, a pass that compared nothing; the write mode's skip is unchanged); `export_aggregated.py` exits 2 without `pandas` or a Parquet engine; `gen_consistency_fixture.py` and `gen_withdrawn_doc.py` exit 2 when the registry cannot be read, and the fixture generator when it cannot build. `release.sh`'s artifact freshness block reads exit 1 as a stale artifact and any other non-zero exit as `TOOL ERROR: <cmd> (exit N): could not run; nothing was compared`, and stops with that line. Reference: the 2026-12-08 run of `release.sh 1.14.4` without the virtualenv, which reported a missing `pyarrow` as "committed artifact is stale". `docs/RELEASE_PATTERN.md` amends "Every tool proves its own reachability" (no new rule number), with its receipt in `docs/README-AUDIT-NOTES.md` and a pin in `tests/test_release_pattern.py`.
- README test counts (root 593, total 929) and `registry_release.json` follow; `tools/release_claims.json` gains the 1.14.5 claims.

## [1.14.4] — 2026-12-08

Scheduled checks: the network checks that can turn red without a commit (upstream drift, advisories, review dates ahead) run daily in a new advisory workflow, never on push and never as a release blocker (Rule 35). Two drift checks are new: ISO 4217 content at the latest upstream tag, and SIX's List One against the fixture.

Consumer impact: none. No data, generated output or wrapper changes.

### Added

- `tools/gen_iso4217_snapshot.py --check --at-latest`: lists the stable `vX.Y.Z` tags of `slimissa/iso4217` (the `--check-upstream` listing of `check_snapshot_freshness.py`, imported), fetches `iso4217.json` at the highest one (the `--at-tag` code path; `ISO4217_UPSTREAM` applies), and compares the snapshot built from it with the committed one, ignoring the meta keys that only name the release (`VERSION_BOUND_META`: `iso4217_version`, `iso4217_updated`, `source_version`). Exit 0 with `vendored is the latest` or `no content change`; exit 1 with the codes added and removed per list and the count change; exit 2 when upstream is unreachable, has no stable tag, or its latest tag is older than the vendored one. It verifies no pin and never writes; `--at-latest` without `--check` exits 2. Run against github.com on 2026-12-07: `latest v1.9.7 (vendored v1.9.7): vendored is the latest`.
- `tools/check_list_one_upstream.py`: one request to SIX's List One XML (`LIST_ONE_URL` overrides; User-Agent names the repository), parsed with `gen_iso4217_list_one.py`'s `facts_from_xml` in a temporary directory, compared with `tests/iso4217_list_one.json`. Exit 0 when the publication date and the codes match, 1 with the new date and the codes added and removed, 2 when SIX cannot be reached or the file is not List One. Writes nothing.
- `.github/workflows/scheduled-checks.yml`: daily at 05:41 UTC and on manual dispatch, `contents: read`, no secrets, no issues, no writes. Nine jobs, one per check, each writing one line to the run summary: `check_snapshot_freshness.py --today` 30 days ahead, `gen_iso4217_snapshot.py --check --at-tag` and `--check --at-latest`, `check_list_one_upstream.py`, `check_consumers_current.py`, `cargo audit`, `pip-audit -r requirements-dev.txt --strict`, `govulncheck` and `npm audit --omit=dev` (the JavaScript wrapper has no lockfile, so the job resolves one in the runner first). `consumers-current` alone runs with `continue-on-error`: a consumer's lag is fixed in the consumer's repository, so it is reported in the summary without failing the run (the first manual run, 2026-12-07, failed only on it: Exchange Calendar vendors 1.5.2). The `schedule` file-name prefix exempts it from `POLLED_WORKFLOWS`; `release.sh`'s exemption list is unchanged.
- `docs/RELEASE_PATTERN.md` Rule 35, with its receipt in `docs/README-AUDIT-NOTES.md` and pins in `tests/test_release_pattern.py`. Reference: v1.14.3, where the `serde_json` advisories of 2026-12-06 failed `cargo audit` on a push that changed no Rust file (`73b623c..3e8dd67`), fixed by `2705d3f`. Rule 25 is unchanged; the push-time audits in `validate.yml` stay.
- Tests (root suite 540, was 490): `tests/test_gen_iso4217_at_latest.py`, `tests/test_check_list_one_upstream.py`, `tests/test_scheduled_workflow.py`, `tests/test_release_scheduled_line.py`, and the Rule 35 pin. No test touches the network: local bare repositories, `file://` URLs and a server on 127.0.0.1; the List One XML is synthetic.

### Changed

- `release.sh` preflight prints one line after the CI-on-HEAD check: `  scheduled checks: <conclusion> (<YYYY-MM-DD>, run <id>)` for the latest `scheduled-checks.yml` run on `main`, `WARN: ` before a failure, `  scheduled checks: unavailable` without a run or when `gh` cannot answer. It never stops, in a dry run or a real one. `tests/test_release_ci_poll.py` counts it apart from the two CI polls.
- README (CI section, preflight, the tools, tests and workflow trees, the auxiliary-check table, test counts) and `docs/AUDIT.md` follow; `registry_release.json` is regenerated for the new test counts (root 540, total 876).

## [1.14.3] — 2026-12-07

Vendoring integrity: the release gate fetches the ISO 4217 source at its tag instead of reading a hand-fed file, and the vendored release is pinned by commit and by file hash. A revendor tool, a review date for the List One fixture, and two release-script fixes: the released heading must carry the release date (Rule 34), and a dry run says it released nothing. Tooling, tests and docs only.

Consumer impact: none. No data file and no generated output changes; `tools/iso4217_snapshot.json` is byte-identical, and `tools/iso4217_snapshot.meta.json` gains two top-level keys that no consumer reads (qlf-sentinel CC-2 reads the `meta` object, which is unchanged).

### Changed

- The release gate's line 7 is `gen_iso4217_snapshot.py --check --at-tag`: it shallow-clones `slimissa/iso4217` at `v<source_version>` (from `tools/iso4217_snapshot.meta.json`) into a temporary directory and runs the same comparison. `$ISO4217_UPSTREAM` replaces the URL (a path or URL; the tests use a local bare repository). An unreachable upstream, a missing tag (or a branch of that name), or a tag without `iso4217.json` exits 2, naming the URL and the tag: never a pass, never a warning. `--source PATH` still works for a manual, offline check; `--at-tag` is a `--check` mode only.
- `CURRENCY_SOURCE` is retired from `scripts/release.sh`: no default, no preflight file check, and preflight dies when it is set (`CURRENCY_SOURCE is retired; the gate fetches slimissa/iso4217 at the vendored tag`). The Makefile's `CURRENCY_SOURCE` stays for `make package` (manual path); only its comment changes. `tests/test_release_force.sh` unsets it instead of exporting a stub file.
- `release.sh --dry-run` ends with `=== dry run complete — nothing released (v<VERSION>) ===`; a real run keeps `=== done — vX.Y.Z released ===` (v1.14.2's dry run printed the real-run line).
- `release.sh` preflight checks that the released heading's date is today (Rule 34): a real run and a `--force` resume stop, a `--dry-run` prints a `WARN:` line and continues.

### Added

- `tools/iso4217_snapshot.meta.json`: `source_commit` `4a13606ec055a88a48a11acf39628bb3794017dd` and `source_sha256` `3834be76a94c361cdee22eaf20283ea47deefa8440dfa96c5642475e9ce27a69`, the commit `slimissa/iso4217` tag `v1.9.7` peels to and the sha256 of its `iso4217.json`, at the top level beside `vendored_from` (not in `meta`, Sentinel CC-2's object). `--check --at-tag` verifies both before comparing the content: a moved tag (`tag vX moved: expected <c>, got <c'>`) or a different file hash exits 1, so a hand-edited source with the same codes fails. `tools/check_iso4217_snapshot.py` (offline, in CI and the gate) and `tests/test_snapshot_meta.py` (rule g) check that both are present and are 40 and 64 lowercase hex.
- `tools/revendor_iso4217.py --tag vX.Y.Z [--today YYYY-MM-DD]`: fetches at the tag (the `--at-tag` code path), regenerates `tools/iso4217_snapshot.json` and rewrites the meta file's `source_version`, `vendored_at`, `vendored_from`, `source_commit`, `source_sha256` and `review_by` (sibling and embedded, `tools/cadence.py`). It prints what changed and what to review, and never stages or commits. Run against github.com, `--tag v1.9.7 --today 2026-11-29` leaves the snapshot byte-identical (sha256 `55a2d49f…`) and adds only the two pins to the v1.14.2 meta file. The refresh procedure in `gen_iso4217_snapshot.py` points at it.
- `tests/iso4217_list_one.meta.json`: the List One fixture's review date (`source_published` 2026-09-17, `vendored_at` 2026-11-29, quarterly, `review_by` 2027-02-28 = `vendored_at` + 1 period). `tools/check_snapshot_freshness.py` reads it through an explicit extra-files list, with the same three states (date, `closed`, unset), outside the `tools/*_snapshot.json` glob qlf-sentinel reads. The fixture itself is unchanged; `tools/gen_iso4217_list_one.py`'s refresh procedure updates the meta file too.
- `tools/check_version_consistency.py --released-heading X.Y.Z --release-date YYYY-MM-DD` fails when the heading's date is not the release date. `docs/RELEASE_PATTERN.md` Rule 34, with its receipt in `docs/README-AUDIT-NOTES.md` and pins in `tests/test_release_pattern.py`. Reference: v1.14.2, headed 2026-12-03 (`a441a21`), tagged 2026-12-06; its heading is not edited. Rule 33 is unchanged.
- Tests (root suite 490, was 424): `tests/test_gen_iso4217_at_tag.py`, `tests/test_revendor_iso4217.py`, `tests/test_list_one_meta.py`, `tests/test_release_date_rule.py`, `tests/test_release_dry_run_banner.py`, the helper `tests/_iso4217_upstream.py`, and scenario 12 of `tests/test_release_force.sh` (a whole `--dry-run` ends with the dry-run banner and tags nothing). No test touches the network.
- README (gate line 7, preflight, the tools and tests trees, test counts) and `docs/AUDIT.md` follow; `registry_release.json` is regenerated for the new test counts (root 490, total 826).

### Security

- Rust wrapper: `serde_json` 1.0.151 → 1.0.157 in `wrappers/rust/Cargo.lock` (RUSTSEC-2026-0649, RUSTSEC-2026-0650, published 2026-12-06; `cargo audit` failed CI). `Cargo.toml` already allows it (`serde_json = "1"`).

## [1.14.2] — 2026-12-03

`introduced` from ISO's own pre-1997 documents: 30 codes that were null are now dated by the ISO 3166 newsletter that adds them (1984 to 1997), each read on the page image of a scan from the ISO/TC 46 documents page. No dated value changes. Release safety: four hazards in `scripts/release.sh` and the CHANGELOG checks, three of them from the ISO 10383 planner's gap report and one from the v1.14.1 release.

Consumer impact: none. The only data field that changes is `introduced`, on 30 active records (null to a date), with the generated outputs that carry it. No consumer reads `introduced`, measured at each consumer's `origin/main` on 2026-11-30 (Rule 30): ISO 4217 `cee010b` vendors the whole record but reads `alpha_2`, `region`, `subregion` and `currency_codes`; ISO 10383 `db454bc` vendors only the alpha-2 set; Exchange Calendar `2e0e289` reads `alpha_2` and `name`; Asset Identifiers `0a9e5b1` keeps its own alpha-2 list and Corporate Actions `e66509b` reads no ISO 3166 data. `is_active_on` and `active_on` answers move for the 30 codes: on 1990-01-01, `active_on` is 177 true, 51 false, 49 null (was 169, 29, 79).

### Added

- `docs/decisions/introduced-evidence.md`: `introduced` is the publication date. An earlier decision or release date an ISO document states (the 1993-03-19 User Memo's Maintenance Agency meeting of 1992-03-24 for ten post-Soviet codes; the 1986 sheets' "Date 1986-05-05" beside "issued 1986-07-14") is kept as `decided` on that document and never adopted; `is_active_on` answers `false` between the two dates. `tools/check_introduced_evidence.py` accepts the optional `decided` key (YYYY-MM-DD, not after the document's date); `tests/test_check_introduced_evidence.py` pins the rule, the 30 adoptions, KG and three negative cases (root suite 424 tests, was 419).
- The ledger cites the April 1980 ISO Bulletin on the `KI` row (GE becomes KI, approved in November 1979) and the 1993 User Memo on `BY` and `UA` ("already in ISO 3166-1988"). The Bulletin does not reproduce the 1974 list or state its date, so the 161 dates of the 1974 list keep `inference`.
- `docs/withdrawn-completeness.md` compares every withdrawn row's `withdrawal_date` with the newsletter that deleted it: 4 agree, 10 differ (BU, DD, HV, JT, MI, NT, PC, WK, YD, ZR), 9 have no deleting document in the archive. No withdrawn value changes.

### Fixed

- The release commit no longer stages the whole tree. Step 3 ran `git add -A`, so anything in the work tree went into the release commit. It now stages exactly the output of the new `tools/release_paths.py`, prints `git diff --cached --stat`, and stops if a tracked file is still modified or an untracked file is not ignored. The "nothing staged" and paths-ignore guards stay; `--force` is unchanged (`docs/RELEASE_PATTERN.md`, Rule 31).
- The release gate probed `US GB JP` while CI probed `US GB JP TW XK UK`, so the gate never checked TW and XK, the two codes with a null region. Both, and `make test`, now run `tools/check_cross_language.sh --probe-list`, which reads `tools/cross_language_codes.txt`.
- Both CI polls of `release.sh` selected runs by `headSha` alone, so a run of any trigger or workflow on the same commit counted. Preflight and step 4 now keep only `event == "push"` runs of the `validate` workflow (Rule 32).
- A placeholder date in a released CHANGELOG heading passed every check: v1.14.1 was committed as `## [1.14.1] — YYYY-MM-DD`. `tools/check_version_consistency.py` now fails on any released heading that is not `## [X.Y.Z] — YYYY-MM-DD` with a real date (placeholder, "TBD", missing, impossible), and `release.sh` preflight checks the target version's heading with its new `--released-heading` mode. `## [Unreleased]` is exempt; `## [1.12.5]`, released undated, is exempt by name and not edited (Rule 33).

### Changed

- `introduced` set for 30 active codes from the ISO 3166 newsletter that adds them, by its printed issue date (`tools/build_introduced_snapshot.py --apply`; each is an `iso_primary` / `adopted` ledger row naming the file, its sha256, the page and what it shows, "verified on the page image"): `BF` 1984-11-30 (No. 26, HV -> BF); `AW`, `MP`, `FM`, `MH`, `PW`, `UM` 1986-07-14 (Nos. 28, 32 to 35, 37, "issued 1986-07-14"); `MM` 1989-12-15 (III-1); `EE`, `LV`, `LT`, `HR`, `AM`, `RU`, `TM`, `KZ`, `TJ`, `UZ`, `AZ`, `MD` 1992-06-15 (III-16 to III-36); `GE` 1992-08-28 (III-28); `BA` 1992-09-30 (III-38 or III-39); `SI`, `SK`, `CZ` 1993-06-15 (III-38, III-49, III-50); `YT` 1993-07-12 (III-48); `ER`, `MK` 1993-07-16 (III-56, III-57); `GS` 1993-07-23 (III-54); `CD` 1997-07-14 (IV-2, ZR -> CD). 18 of them were quarantined and 12 source-silent; all were null.
- `KG` stays null: Newsletter III-32 adds it, but III-32 Rev. (1993-07-25) cancels and replaces it. Its ledger row is `iso_primary` / `unconfirmed` and cites both.
- Active `introduced` nulls: 47 (was 77): 10 quarantined, 34 source-silent, 3 not officially assigned. 205 active codes are dated.

- `tools/release_paths.py` (new) derives the release commit's files from the tree: the `bumped: true` sites of `tools/version_axes.json`, the `Cargo.lock` that `cargo build` rewrites, and every output of the generators `release.sh` step 2 runs (26 files today). `tests/test_release_paths.py` runs the bump, the README rewrite and every step-2 generator in a copy of the tree and requires the changed files to equal that list; it also forbids `git add -A`, `git add .`, `git add --all` and `git add -u` in `release.sh`.
- `tools/check_cross_language.sh` gains `--probe-list`. `tests/test_cross_language_codes.py` fails if CI, the gate and `make test` ever probe different codes, or drop TW or XK.
- `tests/test_release_ci_poll.py` pins the push/validate filter in both polls; `tests/test_changelog_dates.py` pins the dated-heading rule and its preflight call.
- `docs/RELEASE_PATTERN.md` gains Rules 31 to 33, each pinned in `tests/test_release_pattern.py`, with receipts in `docs/README-AUDIT-NOTES.md`. `docs/AUDIT.md` lists `release_paths.py`.
- The `active_on` 1990-01-01 pins move in all four wrappers, their doc comments, both CLIs' help, `tools/gen_consistency_fixture.py` (CZ, RU, SK and GE are `false`, no longer unknown; E62 `is_active_on("GE", "1977-01-01")` is `false`) and `docs/QUERIES.md`. The historical-entity-resolution example's expected output is regenerated (its unknown trades fall from 1,677 to 688) and it now shows `UA`, still null, as its unknown example instead of `RU`.
- README, `docs/QUERIES.md`, `docs/QUERIES-DECISIONS.md`, `docs/PROVENANCE.md` and `docs/introduced-reconnaissance.md` follow: the counts, the quarantine tables, the pre-1997 newsletters, ISO's two replies of 2026-11-30 and what still waits (III-39, Newsletters No. 1 to 24, the 1974 edition text through INNORPI).

## [1.14.1] — 2026-11-29

Two registries, one answer: Curaçao and Sint Maarten use the Caribbean guilder. `CW` and `SX` list `XCG`, as ISO 4217 List One (SIX, published 2026-09-17) does; v1.14.0 still listed `ANG`, which List Three (published 2026-01-01) withdraws for both (WthdrwlDt 2025-03). A new test pins every `currency_codes` entry to List One.

Consumer impact: one value in each of two records, read by one consumer. ISO 4217 compares its currencies with `currency_codes` (`tools/check_country_codes.py --membership`, at `2223dea`). Run against this release's `iso3166.json`, that check reports no unlisted disagreement and four stale allow-list entries, `CW` and `SX` for `ANG` and for `XCG`, which ISO 4217 removes when it re-vendors (its ADR 0018). Its vendored copy (v1.8.0) keeps working until then. ISO 10383, Exchange Calendar, Asset Identifiers and Corporate Actions read no `currency_codes` (`db454bc`, `ebf6070`, `0a9e5b1`, `e66509b`).

### Changed

- `CW` and `SX`: `currency_codes` `["ANG"]` → `["XCG"]`. Each record's `currency_codes source:` line cites ISO 4217 List One and its publication date, 2026-09-17, instead of the ISO 3166 OBP page. Nothing else in the two records changes.
- `tools/iso4217_snapshot.json` is re-vendored from ISO 4217 v1.9.7 (was v1.9.5) with `tools/gen_iso4217_snapshot.py`: `XCG` is active; `ANG`, `CUC` and `USS` are withdrawn (164 active, 138 withdrawn). Its `.meta.json`: `source_version` 1.9.7, `vendored_at` 2026-11-29, `review_by` 2027-02-28, quarterly.
- `currency_at("AN", "2010-11-30")` and `("AN", "2010-12-01")` return `["USD", "XCG"]` (was `["ANG", "USD"]`). The tree stores no currency history, so `currency_at` answers with the successors' current currencies, as it answers `EUR` for `DE` in 1990; `docs/QUERIES.md` (E100, E101) says so.

### Added

- `tests/iso4217_list_one.json`: ISO 4217 List One's publication date and its 178 alpha codes, written by `tools/gen_iso4217_list_one.py --source PATH` (`--check` compares; List Three is refused). The XML is not committed.
- `tests/test_currency_codes_in_list_one.py`: every `currency_codes` entry is in List One, or in `EXCEPTIONS` with a reason and an expiry date; an expired, unreasoned or unused exception fails. There are no exceptions. On the v1.14.0 data the test reports `CW` and `SX` with `ANG`.
- `tests/test_xcg_mutants.py`: 17 mutants of the data and of the guard, each run in a copy of the files the guard reads; all are killed.

### Notes

- The root suite holds 378 tests (was 349).
- No `currency_codes` entry of any other record is outside List One. ISO 4217 v1.9.7 also withdraws `CUC` and `USS`; no record uses them.

## [1.14.0] — 2026-11-27

The withdrawn list now follows ISO 3166-3 page by page. Every withdrawn entry carries its ISO 3166-3 four-letter code, `alpha_4`, and `reservation`, whether ISO still reserves its alpha-2 (exceptionally: FX, SU; transitionally: seven codes), while `status` stays `withdrawn`; five ISO 3166-3 entries the registry lacked join it, so it holds every one of the 31 but Czechoslovakia, which needs the v2.0.0 key; and the numerics, names and the date ISO's pages state exactly replace the registry's. The schema is 1.1.0.

Consumer impact: one, and not in a field any consumer reads. `meta.schema_version` is 1.1.0, and ISO 4217's `tools/vendor_iso3166.py` (line 115 at `028863f`) accepts only "1.0.0": its vendored copy keeps working, and re-vendoring this release there needs a 1.1.0 detector first. Measured at each consumer's `origin/main` on 2026-11-27 (Rule 30): ISO 4217 `028863f`, ISO 10383 `db454bc`, Exchange Calendar `dd67744`; Asset Identifiers `0a9e5b1` and Corporate Actions `e66509b` read no ISO 3166 data. ISO 10383 and Exchange Calendar read `countries.active` only (`alpha_2`; `alpha_2` and `name`), which this release does not change. ISO 4217 reads `alpha_2`, `region`, `subregion` and `currency_codes` of `countries.active`, and indexes `countries.withdrawn` by `alpha_2` in `tools/export_aggregated.py`, only to add "found only as a withdrawn ISO 3166 entry" to an error and to stop on a duplicate alpha-2 within the list: the withdrawn alpha-2 set gains GE, BQ, BY, PU and FX, each once (CSHH, a second `CS`, is deferred for that reason), so no check of theirs fails. No consumer reads `status`, `alpha_4`, `reservation`, `numeric`, `withdrawal_date` or `replaced_by`.

### Added

- `alpha_4` on every withdrawn entry: the ISO 3166-3 four-letter code (`AIDJ`, `CSXX`), or null where no ISO page shows it. Active entries do not carry it. `schema.json` (pattern `^[A-Z]{4}$`, required on withdrawn entries, refused on active ones) and `tools/validate.py` (it starts with the entry's alpha-2 and is unique in the withdrawn list) check it. The four wrappers expose it (`Country.alpha_4`, `Alpha4`); the flat exports gain it as their last column, so no column moves. `docs/decisions/withdrawn-alpha4.md` records the decisions.
- `reservation` on every withdrawn entry: the status ISO 3166-1 shows today for its alpha-2, `exceptionally-reserved` or `transitionally-reserved`, or null when ISO shows the entry as formerly used, with no current reservation of its alpha-2. Active entries do not carry it, and `status` gains no value: every withdrawn entry keeps `withdrawn`. A status value would have collided with the active `exceptionally-reserved` of EU and UK, which the flat exports, the SQL active filter and every wrapper's `is_active` read as active. `schema.json` and `tools/validate.py` check the vocabulary; `tools/parse_source.py` lists the codes for each value, and the ground-truth layer compares them with the data. The four wrappers expose it (`Country.reservation`, `Reservation`); the flat exports gain it after `alpha_4`.
- `tools/validate.py` checks that `meta.schema_version` equals the version in `schema.json`'s `$id`. `tests/test_validate_withdrawn_alpha4.py` has a negative case per new rule.

### Changed

- `schema.json` is version 1.1.0 (was 1.0.0), and `meta.schema_version` follows. The change is additive.
- A withdrawn entry may have a null `withdrawal_date` when it carries its ISO 3166-3 `alpha_4` (its ISO page exists and gives no date). `is_active_on` answers null (unknown) for such an entry, and false only before a known `introduced`, in all four wrappers.
- `alpha_4` is filled for all 25 withdrawn entries, each from its ISO Online Browsing Platform page (the maintainer's saves of 2026-11-25; sha256 in `docs/withdrawn-completeness.md`): `AIDJ` to `ZRCD`, with `CSXX` for Serbia and Montenegro. Each page's alpha-3 matches the row's. `tests/test_withdrawn_iso3166_3.py` pins the values.
- `reservation` is filled from each entry's ISO alpha-2 page: `exceptionally-reserved` for `SU` ("Exceptionally reserved", "reserved at the request of the Foundation for Internet Development (FID)"), `transitionally-reserved` for the seven codes ISO reserves transitionally (AN, BU, CS, NT, TP, YU, ZR), null for the other 17, which ISO shows as formerly used. `status` stays `withdrawn` on all 25. Each reserved row's `note` gains a line with ISO's status and its remark, which for the seven gives the reservation period (e.g. "Reserved from 2010-12 to 2060-12").
- Five ISO 3166-3 entries join the withdrawn list, each from its ISO page: `GE` Gilbert and Ellice Islands (GEHH, replaced by KI and TV), `BQ` British Antarctic Territory (BQAQ, by AQ), `BY` Byelorussian SSR (BYAA; renamed Belarus under the same alpha-2, so `replaced_by` is null and the note quotes ISO), `PU` United States Miscellaneous Pacific Islands (PUUM, by UM) and `FX` France, Metropolitan (FXFR, by FR; `reservation` `exceptionally-reserved`, "reserved at the request of France"). `status` is `withdrawn` on all five. Every field the page gives is filled; region, subregion and the enriched lists are null, numeric is `000` where the page has none (GE, BQ). No page gives a withdrawal date, so `withdrawal_date` is null on all five, and `introduced` is null (FX and PU have `lead_only` ledger rows; GE, BQ and BY take their active entry's key). `independent` is false for all five, added to the hand-kept table in `tools/enrich_independent.py`: the pages have no "Independent" value, the schema requires a boolean, and each row's `note` says "independent: not stated by ISO" with the basis (for BY, a guess). The withdrawn list has 30 entries: every ISO 3166-3 entry but CSHH (Czechoslovakia), which waits for v2.0.0. `meta.count_withdrawn` is 30; `tools/parse_source.py` lists the five.
- GE, BQ and BY now exist as an active and a withdrawn entry, as AI and SK do, and resolve the same way: every field lookup (`active`, `region_tree`, `is_active_on`, ...) uses the active entry, `with_alpha2` returns the active entry first. The fixture pins it for all four wrappers and the CLI (`alpha2_ambiguous`, and typed derived cases for each code).
- The succession queries treat a successor that has an active entry as the active entry and stop there. AN's `BQ` is Bonaire, Sint Eustatius and Saba, so `successors("AN")` stays BQ, CW, SX and `predecessors("AQ")` is BQ and NQ, not AN. A start code is expanded as before (`successors("AI")` is DJ, `successors("GE")` KI and TV). The four wrappers, both CLIs, `tools/gen_withdrawn_doc.py` and the fixture follow; before v1.14.0 no `replaced_by` named a code with two entries, so no earlier answer changes.
- `active_on` has 277 keys (252 active and 25 withdrawn-only codes): on 1990-01-01, 169 true, 29 false and 79 null, PU and FX being unknown. The fixture's typed expectations, the four wrappers' pins and doc comments, and the CLIs' help follow.
- Withdrawn values corrected where the entry's ISO page states them exactly (old value kept in the row's `note`): `YU` numeric 890 to 891 (the numeric ISO 3166-1 Newsletter V-8 also gives); numerics for seven entries that held `000`: CT 128, JT 396, MI 488, NQ 216, NT 536, PC 582, WK 872; ISO's short names for three entries that held informal ones: DD "German Democratic Republic" (was "East Germany"), VD "Viet-Nam, Democratic Republic of" ("North Vietnam"), YD "Yemen, Democratic" ("South Yemen"); `AN` `withdrawal_date` 2010-12-01 to 2010-12-15 ("Delete entry" in ISO's change history). `is_active_on("AN", d)` is now true up to 2010-12-15. `ZR` keeps 1997-05-17: ISO gives only "Reserved from 1997-07".

- Docs follow the data: README (counts, field reference, the dual-status section and FAQ, the export tables, the `active_on` sample re-run, the Parquet sizes re-measured), `docs/QUERIES.md` (Query 5's walk rule, Query 9 and 11, the worked-examples index with 20 new rows, E01 to E149), `docs/QUERIES-DECISIONS.md`, `docs/PROVENANCE.md`, `docs/ENRICHMENT.md`, `docs/decisions/withdrawn-codes.md` (a v1.14.0 update) and the `introduced` ADRs. `docs/withdrawn-completeness.md` is re-run: 30 of the 31 ISO 3166-3 entries are in the registry, CSHH is deferred, 7 withdrawal dates agree with ISO, 1 differs (ZR, a month only), and a table lists every value v1.14.0 changed with its page. `docs/WITHDRAWN.md` shows `alpha_4` and `reservation`.
- The roadmap moves one release: sanctions is v1.15.0, geography v1.16.0, ecosystem documentation v1.17.0, subdivisions v1.18.0 (README section 24, `docs/SCOPE.md`, `docs/QUERIES-DECISIONS.md`, `docs/sanctions-reconnaissance.md`). One item is added: v2.0.0 keys the withdrawn list by `(alpha_2, alpha_4)` and adds CSHH.
- `tools/release_claims.json` has 39 claims for 1.14.0, two of them the minor-version doc claims (`docs/PROVENANCE.md` "current as of v1.14", CONTRIBUTING "As of v1.14"), which hold once the CHANGELOG heading for 1.14.0 is written and the two lines move with it, as for v1.13.0.

### Fixed

- `tools/validate.py`'s "withdrawal_date is required" check never ran: it sat inside the Northern America block and tested a stale loop variable. It now runs on every withdrawn entry.

## [1.13.0] — 2026-11-25

`introduced` now carries its evidence code by code. A ledger records, for each of the 275 snapshot keys, what kind of source stands behind the value and which document, and only an ISO document can set a date. Six dates are now held on ISO's own Online Browsing Platform, and nine more on the ISO 3166-1 newsletters of series V, which also date the withdrawn `CS`. A local checkout now installs and tests like CI, every snapshot uses one cadence vocabulary, and three docs carry a recheck date that CI enforces.

Consumer impact: none. Two values in `iso3166.json` change: `introduced` of the withdrawn `CS` (Serbia and Montenegro), from null to 2003-07-23, and of `NU` (Niue), from 2002-05-20 to null (quarantined); with every export and wrapper copy regenerated; no other active entry's value changes, and the schema does not. For `is_active_on("CS", date)` it means `false` before 2003-07-23, where it was `true` from 1974. The data files that change are `tools/introduced_snapshot.json` (meta only: a new `active_from_iso_primary` count and `iso_primary_codes`), the new `tools/introduced_evidence.json`, and `closed_reason` in the two M49 snapshots. The consumers read `alpha_2`, `name`, `region`, `subregion` and `currency_codes` (`tools/consumers.json`); ISO 4217, ISO 10383 and Exchange Calendar were re-read at `028863f`, `db454bc` and `ab01489` on 2026-11-25, and none reads `introduced` or any file under `tools/`; ISO 4217 reads the withdrawn list for `alpha_2` only.

### Added

- `tools/introduced_evidence.json`, the evidence ledger for `introduced`: one row per key of `tools/introduced_snapshot.json`, with `class` (`iso_primary`, `ma_member`, `lead_only`, `inference`), the document (title, URLs, locator, sha256 of the bytes read; documents are not committed), the verdict and the reason. Today: 6 `iso_primary` adopted, 184 `inference`, 85 `lead_only`.
- `docs/decisions/introduced-evidence.md`: the four classes, and why only `iso_primary` can set a value. It amends `introduced-field.md`, whose claim that the OBP publishes no assignment dates holds only before 2007.
- `tools/check_introduced_evidence.py`, in CI (`check-snapshots`) and the release gate: one row per code, only `iso_primary` rows with a document hash adopted, adopted dates equal to `iso3166.json`. `tests/test_check_introduced_evidence.py` has a negative case per rule.
- `tools/check_doc_status.py`, in CI (`check-docs-match-tree`) and the release gate: a `Status as of vX.Y.Z` line needs `(recheck YYYY-MM-DD)` and fails the day after that date. Modelled on Exchange Calendar's `check_recheck_dates.py`.
- `docs/withdrawn-completeness.md`: the 25 withdrawn entries against ISO 3166-3 (from a lead, to confirm). Six entries are missing (BQAQ, BYAA, CSHH, FXFR, GEHH, PUUM); the page sets out what modelling them would need. No data change.
- `make dev-install`: the two installs CI makes, `requirements-dev.txt` with `constraints.txt` and the Python wrapper editable.
- `docs/RELEASE_PATTERN.md` Rule 30: a finding from another tool or repository is compared with `origin/main` first; a finding against a stale copy is re-checked, not applied. Pinned in `tests/test_release_pattern.py`, with a receipt and a CONTRIBUTING line.

- ISO 3166-1 newsletters as `iso_primary` documents (decision D2: an Internet Archive capture fetched with `id_` is the ISO document): V-2 dates PS (1999-10-01), V-5 TL (2002-05-20), V-8 CS (2003-07-23), V-9 AX (2004-02-13), V-11 GG, IM and JE (2006-03-29), V-12 ME and RS (2006-09-26); VI-10 is a second document for SS. Each row cites the iso.org URL, the `id_` capture URL and the sha256 of the bytes. The tree already dated every assigned code by its newsletter's issue date, and that convention is kept.
- Predecessor bounds in the ledger (`bound.not_before`, from an ISO 3166-3 page; inference only, never a date): not before 1992 for the 13 successors of the USSR (SUHH), 1989-12 for MM (BUMM), 1997-07 for CD (ZRCD).
- `tools/build_introduced_snapshot.py --apply` writes `introduced` into `iso3166.json` from the snapshot, for active entries and for withdrawn entries whose code is not also active. `tools/check_introduced.py` now checks those withdrawn entries too.
- `tools/check_introduced_evidence.py`: adopted rows for withdrawn codes; optional `more_docs` and `bound`; an archive URL must be an `id_` capture of an iso.org URL and come with that URL.
- `tools/enrich_independent.py --write` writes `refresh_cadence` `yearly` and its `review_by`.

### Changed

- `introduced` for BL, BQ, CW, MF, SS and SX is now taken from the assignment entry in the code's OBP change history ("Add new entry", "Assign code elements"), from the maintainer's harvest of 2026-10-20/21. The dates are the ones the tree already held. `tools/build_introduced_snapshot.py` reads adopted `iso_primary` ledger rows before the quarantine, the 1974 list and the Wikipedia table.
- The two M49 snapshots, `refresh_cadence` `closed`, now carry a `closed_reason`. `tests/test_snapshot_meta.py` checks every `tools/*_snapshot.json`: a cadence of `monthly`, `quarterly` or `yearly` with `review_by` one period after the vendored date, or `closed` with a reason.
- The four snapshots the note below leaves waiting now follow the cadence rule, the maintainer having accepted the proposed dates on the condition that git confirms each vendored date: `iana_tld`, `iso639_3` and `itu_calling_code` are `yearly` with `review_by` 2027-09-23 (last data commits 7c182a1, 81befc7 and 77b544a, all 2026-09-23), and `independent` is `yearly` with `review_by` 2027-10-21 (last data commit 261ba2e, 2026-10-21). `tools/enrich_independent.py --write` now writes both keys. `tests/test_snapshot_meta.py` no longer has a stopped list: every snapshot passes the rule.
- `tests/test_export_check_order.py` and `tests/test_examples.py` start Python with the interpreter running the tests; with no `python3` on `PATH`, all 420 root and wrapper tests pass.
- `docs/SCOPE.md`, `docs/sanctions-reconnaissance.md` and `docs/introduced-reconnaissance.md` were re-read against the tree and carry `Status as of v1.12.14 (recheck …)`. `introduced-reconnaissance.md` is rewritten around the ledger.
- README, `PROVENANCE.md`, CONTRIBUTING and `requirements-dev.txt`: the introduced exception narrows to the rows still `lead_only` or `inference` (170 of 176 dates); the dev setup is `make dev-install`. The release gate has 35 checks; the root suite has 296 tests.

- `introduced` of the withdrawn `CS` is 2003-07-23 (ISO 3166-1 Newsletter V-8, which replaced YU with CS), through the builder; it was null. Eight active codes keep their dates but now rest on the assigning newsletter, not on Wikipedia: AX, GG, IM, JE, ME, PS, RS, TL (and SS gains VI-10). The exception narrows to 162 of 176 active dates (161 from the 1974 list, 1 from Wikipedia).
- `introduced` of `NU` is null, quarantined [confirmed]: its value, 2002-05-20, came from the Wikipedia table, and ISO 3166-1 Newsletter V-4 of that date lists NIUE among name changes, so the code existed before it; the same finding quarantined SH. The refused candidate stays in the ledger row. `is_active_on("NU", d)` is now `null` (unknown) for any date, not `false` before 2002; on 1990-01-01 `active_on` is 169 true, 29 false and 77 null. Active entries: 175 dated, 77 null (28 quarantined: 7 confirmed, 21 likely). The fixture, the example's expected output and the four wrappers' pins follow.
- `docs/withdrawn-completeness.md` rests on ISO pages: all 31 ISO 3166-3 entries, from the OBP (22 formerly used, 9 reserved codes), and the ISO 3166-3 newsletters I-1 to I-5. Of the 25 registry rows, 6 agree with an ISO date, 2 differ (AN: ISO 2010-12-15, registry 2010-12-01; ZR: ISO 1997-07, registry 1997-05-17) and 17 have no date on their page; 6 ISO entries are not in the registry. It adds the numerics and names that differ (YU 891 against the registry's 890) and what "exceptionally reserved" (FX, SU) means for the model. No withdrawn row changes.
- `tests/cross_language_consistency.json` and `tools/gen_consistency_fixture.py`: on 1990-01-01, `active_on` is 169 true and 30 false (was 170 and 29), and `CS` is false, because the registry's `CS` starts in 2003. `examples/historical-entity-resolution` says the same.
- `docs/introduced-reconnaissance.md` and `docs/withdrawn-completeness.md` are rechecked 2027-02-25, three months after a request to ISO for the 1974–1996 newsletters.

### Fixed

- `tools/check_version_consistency.py` accepts a first CHANGELOG heading that is the next minor (x.(y+1).0) or major ((x+1).0.0) version, as its comment already said, not only the next patch; the v1.13.0 section commit failed CI on it. `tests/test_version_next_heading.py` pins the three accepted steps and rejects the others (root tests 308 to 318).

### Notes

- Not changed, by decision: `iana_tld`, `iso639_3` and `itu_calling_code` keep `rare`, and `independent` keeps `annual`. Their `review_by` breaks the rule (2027-09-27 against a vendored date of 2026-09-23; 2027-10-28 against 2026-10-21), so they wait for the maintainer to accept 2027-09-23 and 2027-10-21. `tests/test_snapshot_meta.py` pins them as stopped. Resolved later in this cycle: the maintainer accepted both dates once git confirmed each vendored date (see Changed), and the stopped list is gone.
- `requirements-dev.txt` does not list the wrapper: CI runs `pip-audit -r requirements-dev.txt --strict`, which fails on a local package not on PyPI.
- The ISO 3166 newsletters before VI-13, the editions of 1974 to 1997 and ISO 3166-3 were not reachable from the environment that did this work. Nothing was dated from them. Resolved in part later in this cycle: the maintainer captured series V, VI-2, VI-10, VI-11, VI-13 and the ISO 3166-3 pages (see Added and Changed); series I–IV and the editions are still not online.

- NU: see Changed; the maintainer quarantined it once Newsletter V-4 showed its date was a name change.
- ISO's SUHH page says BY and UA "were separately coded in ISO 3166 already before the USSR was split", against the reason they are quarantined. It gives no date, so both stay null.
- Five of the 22 ISO 3166-3 pages (BQAQ, BYAA, CSHH, GEHH, PUUM) were saved after the first `SHA256SUMS`; the maintainer regenerated the sums on 2026-11-25 and all 31 pages now match. The withdrawn report no longer flags them.

## [1.12.14] — 2026-11-24

The vendored ISO 4217 snapshot meets qlf-sentinel client contract CC-2: its vendoring metadata now sits in a sibling `.meta.json`, like every other snapshot in this repository, and one cadence vocabulary covers every `tools/*.meta.json`.

Consumer impact: none. No field in `iso3166.json` changes, and neither does the set of active codes. The only data changes are the vendored ISO 4217 snapshot's metadata (`review_by` in `tools/iso4217_snapshot.json`, and the new `tools/iso4217_snapshot.meta.json`) and the cadence word, `annual` to `yearly`, in the four club snapshots, their `.meta.json` files and `tools/introduced_snapshot.meta.json`. No consumer reads any of them: the fields in `tools/consumers.json` were re-read from each consumer's code on 2026-11-24.

### Added

- `tools/iso4217_snapshot.meta.json`: the snapshot's vendoring metadata (Sentinel CC-2): `source`, `source_version` 1.9.5, `vendored_at` 2026-11-21 (the author date of the last commit that changed the snapshot), `vendored_from` (the v1.9.5 tag URL), and a `meta` object with `review_by` 2027-02-21 and `refresh_cadence` `quarterly`. `tools/check_snapshot_freshness.py` now reads `review_by` from it (`meta_source` `sibling`). It also carries `source_repo`, so `--check-upstream` keeps working.
- `tools/cadence.py`: the review rule in one place. `refresh_cadence` is `monthly`, `quarterly` or `yearly`, and `review_by` is `vendored_at` plus 1, 3 or 12 calendar months, same day, clamped to the month's last day. Ported from ISO 10383 v1.1.9.
- `tests/test_snapshot_meta.py`: the five CC-2 keys and their types, the cadence word, the `review_by` rule, top-level and `meta` copies equal, the sibling and the snapshot's embedded `meta` equal on every shared key, and the sibling's `source_version` equal to the embedded `iso4217_version`; every `tools/*.meta.json` follows the cadence rule. Each rule has a negative test on a broken copy.
- `tools/release_claims.json`: claims for v1.12.14.

### Changed

- `tools/iso4217_snapshot.json`: `meta.review_by` 2027-10-25 to 2027-02-21, one quarter after `vendored_at`. The embedded `meta` stays, because `check_iso4217_snapshot.py`, `gen_iso4217_snapshot.py` and `gen_state_doc.py` read it. `registry_release.json`, `docs/STATE.md` and the pin in `tests/test_gen_registry_release.py` follow.
- `refresh_cadence` `annual` is now `yearly` in `tools/build_club_snapshots.py` (and the four club snapshots and meta files it writes) and in the hand-written `tools/introduced_snapshot.meta.json`. No `review_by` date changes.
- `tools/consumers.json` and `docs/JOINS.md`: consumer fields re-read from code on 2026-11-24; no `fields_read` changes. `JOINS.md` records that Asset Identifiers hard-codes 250 ISO 3166 codes in its `tools/validate.py`.
- README: ISO 4217 snapshot v1.9.5 with quarterly review (section 22), the new files in the section 17 tree, `yearly` for the club and `introduced` snapshots, and the root test count 201 to 230. `docs/PROVENANCE.md` and `docs/CROSS_REGISTRY_CONTRACT.md` describe the sibling file.

### Fixed
- `tests/test_export_check_order.py`, `tests/test_changelog_unreleased.py`: the repository copies now skip `.venv` and `venv`; a virtual environment inside the repository was copied six times per run and could fill the disk.

### Notes

- Cadence: ISO 4217 stays `quarterly`, the word its snapshot already carried; only the date was inconsistent with it (`review_by` 2027-10-25, eleven months after the last refresh). The source releases often: between the last two refreshes it moved from v1.8.0 to v1.9.5, eleven tags, and a quarterly date catches that drift without relying on the opt-in `--check-upstream`. The Wikipedia-sourced club and `introduced` snapshots stay on a 12-month review; only the word changes, from `annual` to `yearly`, so every `tools/*.meta.json` uses the vocabulary of ISO 10383 v1.1.9, which qlf-sentinel reads.
- Not done here: `tools/sentinel_gates.json` and `tools/sentinel_sources.json` (CC-3 and CC-4 formats are not final). The six snapshots without a sibling file keep their embedded `refresh_cadence` (`annual`, `rare`, `closed`), which the new test does not cover.

## [1.12.13] — 2026-11-23

### Changed
- Rewrote the README to the ISO 4217 / ISO 10383 operational standard.
- Corrected the §13 Tests table: root tests now 201, Rust tests now 41 (529 total).
- Corrected §1 and §12 to match the new test counts.
- Added missing files to §17 tree and corrected all doc counts to match the tree.
- Regenerated `registry_release.json` to record the corrected test counts.

## [1.12.12] — 2026-11-23

### Added
- `examples/historical-entity-resolution/`: A runnable 10,000-trade example demonstrating the cost of using naive lookups vs temporal integrity.
- `Makefile`: Added `make check` to run all examples.

### Fixed
- Infrastructure: Split `test_api_misuse.py`, added scenario 0 to force test, added snapshot timeout test, pinned release pattern body sentences, proved pyarrow independence, and fixed pytest skips.
- Documentation: Removed the stale "five of seven" note from `AUDIT.md`.

## [1.12.11] — 2026-11-22

### Added
- `docs/introduced-reconnaissance.md`: 21 documented gaps for the `[likely]` quarantined codes.
- `docs/sanctions-reconnaissance.md`: the source landscape and why v1.13.0 stopped.
- `docs/SCOPE.md`: the "What we did not build" page with reopening triggers.
- `Makefile`: `package`, `build-wheel`, `test`, and `registry-release` targets.

### Fixed
- README §10: storage paragraph quantifying the join-dimension argument.
- README §17: tree now lists all tracked files, including the new docs and Makefile.
- README §18: documentation index updated with the new reconnaissance docs and SCOPE.md.

## [1.12.10] — 2026-11-22

### Fixed
- Decision records: quantitative amendments (`v1.9.2-amendments.md` now states 11 version sites, 24 active fields, 20 withdrawn fields).
- Decision records: `Status: Accepted` added to `v1.9.3-version-policy.md`.
- Decision records: `languages-audit-2026-09.md` placeholder filled (MT, IE, CY, PR).
- Decision records: `v1.5.0-scope.md` deferral closed.
- Decision records: `PROVENANCE.md` corrected to reference the languages-borders-sources ADR status.
- Decision records: `gs-issue-draft.md` extracted from `cross-registry-edges.md`.
- Docs: `currency_at` malformed-date exception documented in `QUERIES.md`.
- README: §11 and §15 refinements (gate line 2, CI poll numbers, introduced null footnote, v1.15.0 scope, absent queries).
- README: "Ten decision documents" corrected to match the actual count.

## [1.12.9] — 2026-11-21

### Fixed
- Wiring: CI and the release gate now run all field enrichment checks, independent enrichment checks, and ISO 4217 snapshot checks.
- Wiring: `parse_source.py --verify` added to the release gate.
- Wiring: `build_initial_data.py` and `initial_exceptions.json` moved to `tools/archive/`.
- Docs: `iso3166_cli.py` docstring corrected to 26 subcommands.
- Docs: `club-memberships.md` explicitly notes the "no oldid" deviation.
- Docs: README §17 tree updated with the eight missing tracked files.

### Changed
- `independent_snapshot.json` now has a `review_by` date (2027-10-28).
- The release gate count increased from 31 to 33.

## [1.12.8] — 2026-11-20

### Fixed
- JavaScript: `KNOWN_EU_MEMBERS` is now a genuinely frozen Set (`frozenSet()` helper), not `Object.freeze(new Set())` which did not freeze internal slots.
- JavaScript: `checkArgs`, `assertDate`, `validDate` extracted to `contract.js` (shared by `clubs.js` and `derived.js`).
- Rust: `derived_queries` fixture test now runs the 129 derived cases.
- Rust: error-path tests for `load_from`, malformed JSON, and serde conversion.
- Go: `cmd/query` exits 2 on a malformed `max_hops`, not silently returning `[]`.
- Go: error messages in `load_from` are now pinned, not just "err != nil".
- Python: `test_cli.py` split into 5 files (core, derived, clubs, temporal, output) + `cli_support.py`.

### Changed
- JavaScript: 7 new pin tests for freeze, `activeOn`, `currencyAt`, `bordersTransitively`, `byNumeric`, constructor behavior, club member counts.
- Rust: `#[non_exhaustive]` on `Country`, `Meta`, `Summary`. **No external consumers exist at the time of this release; future field additions will be semver-compatible.** Documented as `### Changed` because the change is invisible to current users.
- Rust: `dq_valid_date` renamed to `is_valid_date` (re-exported). `Send + Sync` now tested.
- Go: `dqValidDate` renamed to `ValidDate`. `TestFixtureDerivedQueries` and `TestConcurrentReads` added. `TestLoadClubsParsesAllFour` added.
- Python: `--jsonl`, `--limit`, `_club_cells`, `by_numeric(20.0)`, `test_version_matches_meta` pinned.
- All four wrappers: "Derived queries (v1.10.0+)" section added to READMEs.
- `tools/cross_language_derived.py`: `active_on` output keys are now sorted-asserted.

## [1.12.7] — 2026-11-16

### Fixed
- Fix `test_docs_version_sites.py` so the post-release verification report commit does not fail CI.
- Fix `check_docs_match_tree.py`'s report count logic to accept the report for the current VERSION.

### Changed
- `check_registry_freshness.py` now runs in CI, not just the release gate (`docs/RELEASE_PATTERN.md` updated).
- `CONTRIBUTING.md` updated to say "seven-layer" instead of "six-layer".
- `PROVENANCE.md` updated to say freshness runs in "CI and the release gate".
- `registry_release.json` now includes `released_at` (the tag date), distinct from `released` (the data date).

## [1.12.6] — 2026-11-14

### Added

- `validate.py` has a seventh layer, `snapshot-value`: every value of the seven
  snapshot-backed fields (`currency_codes`, `calling_codes`, `tlds`, `languages`,
  `borders`, `subregion`, `intermediate_region`) is checked against its snapshot
  by `enrich_field._value_mismatches_for`. `--only` and `--skip` accept it.
  Before, `Summary: 6 OK` said nothing about five of those fields.
- `registry_release.json`, the release manifest: size and SHA-256 of 16
  artifacts, counts, and the vendored ISO 4217 snapshot, with
  `registry_release.schema.json` and `tools/gen_registry_release.py`
  (`--check --version X.Y.Z` compares byte for byte). Version site 11. Release
  gate line 31. `commit` and `tag_object` are null by design.
- `constraints.txt` (`pyarrow==26.0.0`) and `tests/test_pip_pins.py`, which
  fails when a workflow install line that mentions `pyarrow` lacks
  `-c constraints.txt`.
- `tools/check_cli_agreement.sh`, run by the `check-cli` job: the repo CLI and
  the packaged CLI print the same bytes for `--raw`.
- `check_version_consistency.py --bump` and `--expect`.

### Changed

- `tools/version_axes.json` is the one list of version sites. The checker, the
  bump step of `release.sh` and the README table follow it; each site has a
  name, `bumped`, and a `bumper` (or `generated_by`).
- `check_registry_freshness.py` runs in the `validate-json` CI job as well as in
  the release gate. CI goes red on 2027-09-23 unless the entries are re-attested.
- `requirements-dev.txt` gains `pyyaml>=6.0`.

### Fixed

- `write_verification_report.py` refuses a gate record shorter than
  `release.sh` (the v1.12.3 report recorded 11 of 38 commands).
- `tools/iso3166_cli.py --raw` prints one empty line for an empty list, like the
  packaged CLI: `list --region Oceania --raw tlds` is 29 lines from both.

## [1.12.5]

v1.12.5 closes the fifth audit, the first one run from a consumer's side: silent failures become errors, and the stale claims the audit found are now checked.

Consumer impact: none. No field in `iso3166.json` changes, and neither does the set of active codes. The library API changes (see **Breaking**), which no registry that vendors the JSON file uses.

### Breaking

- **The dated queries raise on a malformed date; they used to answer `false`.** `is_active_on` and the four club queries (`is_eu_member_at`, `is_eea_member_at`, `is_eurozone_member_at`, `is_in_customs_union_at`). A `datetime.date` or `pandas.Timestamp` was also silently `false`. Python raises `ValueError`, JavaScript throws `TypeError`, Go returns `(value, error)` with `*InvalidDateError`, Rust returns `Result<_, InvalidDate>`. The CLI already exited 2. Python alone converts a `datetime.date`, `datetime.datetime` or `pandas.Timestamp` with `.date()` (time of day and timezone are discarded). `currency_at` is unchanged and still returns `None`.
- **Go and Rust call sites must handle the new return type.** `reg.IsEUMemberAt(c, d)` is `(bool, error)`; `reg.is_eu_member_at(c, d)` is `Result<bool, InvalidDate>`. `IsActiveOn` and `is_active_on` follow.
- **JavaScript query methods reject an extra or missing argument** with `TypeError("expected N arguments, got M")`. `reg.isEuMemberAt("DE", "2010-01-01", "OFAC")` used to return `true`.

### Added

- `active_on(date)` (Query 11, the 17th public query): `is_active_on` for every code, as `{alpha_2: true | false | null}` over 275 keys (252 active entries and the 23 withdrawn codes that are not also active). On 1990-01-01 it is 170 true, 29 false, 76 null. `null` is not `false`. Python, JavaScript, Go, Rust, the repo CLI and the packaged CLI (`active-on DATE`, 26 subcommands). README section 10 shows the `null` trap.
- `derived_queries.error_cases` (8 malformed inputs for each of 5 queries) and `derived_queries.active_on` in the cross-language fixture, checked on all five surfaces by `tools/cross_language_derived.py`.
- README section 4b, the API contract: what every surface does with an unknown code, a lowercase or padded code, an alpha-3 code, a non-string, a bad date and an extra argument.
- Four checks in `tools/check_docs_match_tree.py` (13 to 17): the README `Version` row, the JSON sample, the Parquet example and the verification-report count must agree with `VERSION` and `docs/`. `release.sh` bumps those README sites with `VERSION`; the report count allows one report more than the README states only when that report is the one for `VERSION`.
- `tests/test_api_misuse.py`, `tests/test_docs_version_sites.py`, and per-wrapper tests for `active_on`, the unknown-code contract and JavaScript argument counts. Release claims for 1.12.5 in `tools/release_claims.json`.

### Changed

- Python: `active(840)` raises `TypeError` (it died with `AttributeError`); `with_alpha2` and `by_alpha3` likewise. `None` and `""` remain "not found".
- Python: `"2010-01-01\n"` is a malformed date (the pattern used `$`, which matches before a trailing newline).
- `tests/cross_language_consistency.json`: case E108 is a leap-day date (`2000-02-29`) instead of the malformed one, so the index stays at 129 cases.
- README section 20: the 1974 limitation is two bullets, one for `introduced` and `is_active_on`, one for the club queries (which answer from 1958).
- `docs/QUERIES.md`, `docs/QUERIES-DECISIONS.md`: malformed input raises; Query 11; counts 16 to 17 queries and 25 to 26 CLI subcommands.

### Fixed

- README said 1.12.2 in the `Version` row, the JSON sample and the Parquet example, and "42 verification reports" in three places; they are 1.12.4 and 44 (`release.sh` keeps them current from here).
- README section 10 said a 1990 table joined on `is_eu` mislabels 15 countries; it is 16, plus the UK.
- README's Go quick-start did not compile (`Active` returns a `Country`, not a pointer).
- `docs/QUERIES.md` said no test enforces index equals fixture; `tests/test_index_matches_fixture.py` does. `docs/JOINS.md` rule 5 omitted `TW` from the null-`subregion` list. Version pins in README, QUERIES and JOINS read v1.12.1 or v1.12.3.
- `docs/PROVENANCE.md`: "first-party only" is corrected; `languages` and `borders` come from the CIA World Factbook, a documented exception. The ADR `languages-borders-sources.md` is dated 2026-09-23 (the release that added it); its status is still `proposed`.

### Known gaps

- `currencies("XX")` and `currencies("AQ")` are both `[]`; they cannot be told apart (section 4b says how to).
- `currency_at` still returns `None` for a malformed date.
- The README JSON sample's `"updated"` date is not checked and drifts each release.
- `docs/v1.0.1-verification.md` still reads `Date: <today>`.

## [1.12.4] — 2026-11-05

v1.12.4 closes the fourth audit's findings: the version of this registry that its consumers vendor was invisible from here, the v1.12.3 verification report held 11 of about 38 gate commands, and README section 22 disagreed with the consumers' public repositories.

Consumer impact: none. No field in `iso3166.json` changes. The only data-file change is metadata of the vendored ISO 4217 snapshot (`tools/iso4217_snapshot.json`), which no consumer reads.

### Added

- `docs/JOINS.md`: the six fields consumers read, who reads each and by which comparison rule; join on the active list only (`SK`, `AI`), `ZZ` is a MIC value, names compare byte for byte; the `Consumer impact:` rule for every future release.
- `docs/CROSS_REGISTRY_CONTRACT.md`: nine rules for the six registries, marked **proposed**. The other registries have not adopted it. A table says where this registry stands on each rule.
- `tools/consumers.json`: the registries that vendor this one (ISO 4217, ISO 10383, Exchange Calendar), their vendored path and the fields they read.
- `tools/check_consumers_current.py` (advisory, network, not in the gate): how many minor versions behind each consumer is. Exit 1 at 5 or more, 2 when a comparison could not run. On 2026-11-04: ISO 4217 4 behind, ISO 10383 6, Exchange Calendar 7.
- `check_snapshot_freshness.py --check-upstream` (opt-in, network, warns only): compares `meta.source_version` with the source repository's stable tags and warns above 3. `tools/iso4217_snapshot.json` gains `source_repo` and `source_version`; `gen_iso4217_snapshot.py` emits them and regenerating from the v1.8.0 tag of ISO 4217 reproduces the file.
- `docs/decisions/cross-registry-edges.md`: the state of each edge on 2026-11-04, the three decisions, and the open `GS` currency request (FKP here, GBP in ISO 4217; `fix-in-3166` in its allow-list). The value is not changed.
- `docs/v1.12.3-verification-errata.md`: what the v1.12.3 report lists and lacks.
- `tests/test_release_force.sh` scenarios 10 (a `release.sh` run inside the gate leaves the outer record exact) and 11 (two runs, two record paths); `test_release_evidence_unique.py`, `test_check_snapshot_upstream.py`, `test_check_consumers_current.py`, `test_consumers_json.py`.
- Release claims for 1.12.4 in `tools/release_claims.json`.

### Changed

- `scripts/release.sh` makes a `mktemp` directory per run for the gate record, gate log, tag message, recorded tag and release notes. An inherited `GATE_REC` or `GATE_LOG` is ignored, so a nested run never shares a file with its parent. A dry run removes the directory; a real run keeps it, and the verification report prints the gate log's path.
- README section 22: ISO 4217 also reads `region`, `subregion` and `currency_codes`; Exchange Calendar also requires `country` to equal `name`; Corporate Actions has no country field in its public files (the edge is planned); Asset Identifiers already has `instruments[].country` in its schema; the Tempus link, which returned 404, is replaced by a note.

### Fixed

- **v1.12.3 verification report** (defect X1): the record was written to the fixed path `/tmp/release-gate.rec` and truncated by the `release.sh` runs inside `tests/test_release_force.sh`, which runs in the gate. The report lists 11 commands; about 38 ran. The gate's own verdict was not affected. The report and its `.sha256` are unchanged; the correction is the errata file.
- README: the tree said the `.sha256` files start at v1.12.2 (v1.12.3); section 13 said "23 for 1.12.2" for the release-claims row.

### Known limits

- The `GS` request is recorded but **not filed** as an issue, and the value is unchanged; both need the maintainer.
- Nothing runs `check_consumers_current.py` or `--check-upstream` on a schedule, and no single script reproduces the fourth audit's joins (contract rule 9).
- README still names 1.12.2 in the version row, the JSON sample and the Parquet example, and counts 42 verification reports; `release.sh` does not bump them and no check reads them.
- The consumers' facts were read from their public repositories on 2026-11-04. Row 6 (LAS_Shell) is unchanged: its README has no country field.

## [1.12.3] — 2026-11-04

v1.12.3 turns presence checks into value checks. The third closure audit found that a wrong but well-formed value in most fields passed the gate, that the export `--check` lines compared files with themselves, that the validator could skip its schema layer without failing, that `--force` could tag a commit that was not the release commit, and that the verification report held no gate evidence.

### Added

- `enrich_field.py --only-value`: every value of `currency_codes`, `calling_codes`, `tlds`, `languages`, `borders`, `subregion` and `intermediate_region` must be in the field's snapshot (`borders`: an active alpha-2 code). Without `--field` it checks all seven. A mismatch prints the code, the field, the tree value and the snapshot. It is gate line 21. `--check` now runs the same comparison after the presence check, and `--snapshot PATH` replaces a snapshot for the tests.
- `scripts/release.sh` artifact freshness block: `--check` on the committed exports first, regeneration second, `git diff --exit-code` against `HEAD` third. It runs before the version bump and, with `--force`, at the start of step 2.
- `tools/check_release_diff.py`: after the bump and regeneration, each generated artifact may differ from `HEAD` only in the version string and the `updated` date (Parquet: the table content must be equal). Gate line 23.
- `validate.py --require-schema`: exit 2 when `jsonschema` is missing or the schema layer is skipped. The gate and the `validate-json` CI step pass it.
- `tools/write_verification_report.py`, and gate recording in `release.sh`: every freshness check and gate command is recorded with its exit code. The verification report lists them under "Gate commands:" and "Exit codes:", with a Result line and the SHA-256 of the gate log. `docs/vX-verification.md.sha256` holds the report's own hash.
- `check_iso4217_snapshot.py` in the release gate.
- `check_introduced.py` rejects an `introduced` date later than today, in the entry or the snapshot. `--today` replaces the clock for the tests.
- Tests: `test_enrich_field_values.py`, `test_export_check_order.py`, `test_validate_require_schema.py`, `test_verification_report_evidence.py`, `test_check_introduced_future.py`, `test_club_ranges.py`, and `tests/test_release_force.sh` scenarios 8 and 9.
- Release claims for 1.12.3 in `tools/release_claims.json`.

### Changed

- `--force` resume mode refuses unless `HEAD` is the `chore: release vX.Y.Z` commit (a commit on top of it was tagged as the release), and refuses when regeneration leaves uncommitted files. `tests/test_release_force.sh` scenarios 6 and 7 amend the release commit instead of adding one.
- The release gate has 30 checks (was 34): the seven `--check` lines that ran after regeneration are gone, replaced by the freshness block and `check_release_diff.py`; `--only-value` and `check_iso4217_snapshot.py` are added.
- `tools/m49_subregion_snapshot.json` lists the 17 M49 subregions. It held seven intermediate-region names (Caribbean, Central America, South America, and four African regions) and lacked "Sub-Saharan Africa" and "Latin America and the Caribbean", which 105 entries use. The registry data is unchanged.
- `validate.py` names the two ranges when a club range overlaps another.

### Fixed

- README: the validator's cross-reference layer was documented as checking `tlds` and `calling_codes`; it checks `currency_codes` only. The row now says which command checks the other fields.
- README: five mentions of 1.12.1 where 1.12.2 is meant; 41 verification reports where 42 exist; a link to a `SPEC.md` that is not in the tree; the preflight no longer lists the `release_claims.json` entry, which only the gate checks.
- `release.sh`: the unused `check_manifest_has_version` function is gone.

### Known limits

- A wrong value that is itself valid (a calling code of another country, a language that is in ISO 639-3) still passes: the snapshots are lists of valid values, not per-country mappings. `region`, `alpha_3`, `numeric`, `name` and `independent` have no value check either.
- The gate log is not committed; the report holds only its SHA-256.
- The README version row is not bumped by `release.sh` and no check reads it.

## [1.12.2] — 2026-11-03

v1.12.2 closes the four enforcement gaps the v1.12.1 closure audit left open, adds a check for the introduced snapshot's meta file, and fixes the release gate, which did not stop at the first failing check.

### Added

- `tools/check_introduced.py`: every active entry's `introduced` must equal `tools/introduced_snapshot.json`; a null must be null on both sides and have a `meta.null_reasons` entry. The validator's integrity layer runs the same comparison, so a full run, `--strict-count` and `--only integrity` all enforce it.
- `tools/check_introduced_meta.py`: `tools/introduced_snapshot.meta.json` must carry `review_by`, `source` and `vendored_at` (valid dates, `review_by` not before `vendored_at`) and agree with the snapshot's own `meta` (`review_by`, `source`, `source_permalink`, and `vendored_at` against `source_accessed`). The generator never reads this hand-written file.
- `tests/test_index_matches_fixture.py`: the `docs/QUERIES.md` worked-examples index must equal `derived_queries.cases` in the cross-language fixture (length, order, query, arguments, expected value) and be numbered without gaps.
- Release gate: `build_introduced_snapshot.py --check`, `build_club_snapshots.py --check` and `tests/test_release_force.sh`.
- CI jobs `check-snapshots` (both generators and `check_introduced_meta.py`) and `check-force-test`.
- `tests/test_release_force.sh` scenarios 6 and 7: a check in the middle of the gate fails and the release must stop with no tag; the old gate form must let that failure through.
- `docs/RELEASE_PATTERN.md` Rule 29.
- Release claims for 1.12.2 in `tools/release_claims.json`.

### Fixed

- The release gate did not stop at the first failing check. It was `( set -e; ... ) > log || die`, and bash ignores `set -e` in a subshell whose status `||` tests, so only the last command, `cargo clippy`, could fail the gate. Every earlier check was advisory, although the README said the first failure stops the release. Checks that run only in the gate, such as `check_release_claims.py` and `check_registry_freshness.py`, were not enforced at all. `scripts/release.sh` now runs the gate as a plain statement and reads its status from `$?`. Every existing gate command passes under the new semantics.
- The throwaway repository in `tests/test_release_force.sh` carries a stub of the test itself; without it, scenarios 3 to 5 fail once the test is in the gate.

### Changed

- Release gate: 29 to 34 checks. CI: 21 to 23 jobs. Test count: 251 to 253 declarations. README, CONTRIBUTING, `docs/STATE.md` and `docs/AUDIT.md` are updated to match.
- `docs/RELEASE_PATTERN.md` no longer recommends `( set -e; ... ) || die`.

### Known limits

- `build_introduced_snapshot.py --check` still does not read `introduced_snapshot.meta.json`; `check_introduced_meta.py` covers it.
- `check_introduced.py` has no CI step of its own. CI enforces the same comparison through the validator's integrity layer.
- `docs/AUDIT.md` still describes the tree as of v1.8.0 outside the rows this release touched.

## [1.12.1] — 2026-10-31

v1.12.1 closes three gaps left by v1.12.0: the club membership arrays are now in the flat exports, `eea_membership` counts provisional application, and the README field table and count are accurate. No new queries, no new fields.

### Added

- Four trailing columns in the CSV, TSV, SQL and Parquet exports (nine files): `eu_membership`, `eea_membership`, `eurozone_membership`, `customs_union`. Each cell is one string: `1973-01-01:2020-01-31` is one range, ranges are joined with `|`, an empty end (`2004-05-01:`) means still a member. A country that was never a member, and every withdrawn entry, has an empty cell (CSV, TSV) or NULL (SQL, Parquet). The CSV and TSV now have 24 columns (were 20), the Parquet file 24, and the SQL `countries` table 23 (was 19).
- `tools/club_format.py`, the shared serializer (`format_ranges`, `parse_ranges`).

### Changed

- `eea_membership` counts provisional application. The EEA Enlargement Agreements applied before their formal entry into force: to the 2004 ten (CY, CZ, EE, HU, LV, LT, MT, PL, SK, SI) from 2004-05-01 (formal 2005-12-06), and to BG and RO from 2007-08-01 (formal 2011-11-09). `is_eea_member_at("BG", "2010-01-01")` is now `true` (was `false` in v1.12.0). The provisional ranges are in the EEA snapshot's `meta.provisional_application` and are unioned into the array by `tools/enrich_club_memberships.py`, so no wrapper or CLI query logic changed; the snapshot's `data` keeps the formal dates. The tool rejects a provisional range that leaves a gap or an overlap with the formal one.
- HR has formal dates only (2025-02-19): no source read for this release dates its provisional application.
- Fixture: `is_eea_member_at BG 2010-01-01` flips to `true`; six cases added (BG 2012, 2005, 2007-07-31, 2007-08-01; CY 2005, 2003). Index rows E124 to E129 in `docs/QUERIES.md`; E112 flips.

### Fixed

- The packaged CLI's `--csv` and `--tsv` output was not byte-identical to `iso3166.csv`: it had been missing the `introduced` column since v1.11.0. It now has all 24 columns and matches the root files byte for byte (the club cells are read from the registry).
- README: the field table lacked the four club-membership arrays, and the count sentence ("Eighteen ... plus two for withdrawn") no longer matched. It now says that active entries carry twenty-four fields and withdrawn entries twenty, and the table lists all twenty-four.

### Known limits

- A consumer who reads the flat `eea_membership` column gets the provisional start for the twelve states, not the formal entry-into-force date. The formal date is in the EEA snapshot.
- The `eea_membership` array in `iso3166.json` no longer equals the snapshot `data` for those twelve states; `enrich_club_memberships.py --check` compares against the union.

## [1.12.0] — 2026-10-30

v1.12.0 adds exact date-scoped club membership arrays. is_eu/is_eea/is_eurozone remain as current-status aliases.

### Added

- Four arrays on every active entry of `iso3166.json`: `eu_membership`,
  `eea_membership`, `eurozone_membership` and `customs_union`. Each is a list of
  inclusive `{from, to}` ranges (`to` is the last day of membership, `null`
  while the entry is a member); `[]` means never a member. Withdrawn entries do
  not carry them. Source: Wikipedia, as an explicit exception to the ISO-only
  rule; see `docs/decisions/club-memberships.md` for the source, the null
  policy, the annual refresh and the five date decisions a reader should know
  about (EEA ranges start at formal entry into force, so BG is not in the EEA in
  2010; the six founders start 1958-01-01; the UK's EEA and customs-union ranges
  end 2020-12-31; the customs union starts 1968-07-01; Monaco's day is a guess).
- `is_eu_member_at`, `is_eea_member_at`, `is_eurozone_member_at` and
  `is_in_customs_union_at` (Query 10) in the Python, JavaScript, Rust and Go
  wrappers (`isEuMemberAt` ... , `IsEUMemberAt` ...). They return a plain
  boolean, never null: a malformed date, an unknown code and a date outside
  every range are `false`, and both ends of a range are inclusive.
- CLI subcommands `is-eu-member-at`, `is-eea-member-at`,
  `is-eurozone-member-at` and `is-in-customs-union-at` in the packaged script
  and in `tools/iso3166_cli.py`: exit 0 true, 1 false, 2 on a malformed date.
  Exit 4 is reserved for the tri-state contract and is not reached.
- `tools/enrich_club_memberships.py` (`--check` / `--write`), wired into
  `release.sh` and CI; `membership` definition and the four properties in
  `schema.json`; range checks in `validate.py`.
- 23 fixture cases and index rows E101 to E123 in `docs/QUERIES.md`.

### Changed

- `is_eu`, `is_eea` and `is_eurozone` (and the `is-eu`, `is-eea`,
  `is-eurozone` subcommands) read the membership arrays instead of a hardcoded
  list. They answer exactly as in v1.11.1 for every code in the registry and
  mean "current member only". They are no longer approximate or deprecated.
- `KNOWN_EU_MEMBERS` and `EEA_NON_EU` are no longer consulted. They are still
  exported so existing imports keep working, and are a frozen v1.9.3 snapshot.
- `iso3166.json` grows by four arrays per active entry. The CSV, TSV, SQL and
  Parquet exports are unchanged: they do not carry the arrays.

### Known limits

- Membership is per ISO code. `GF`, `GP`, `MQ`, `RE`, `YT`, `AX` and `GL` are
  `[]`, so the queries return `false` for them (Greenland was in the Community
  from 1973 to 1985).
- Gibraltar's customs-union arrangement and Northern Ireland under the Windsor
  Framework are not modelled.
- The permalink in each snapshot's meta is the canonical page URL, not an
  `oldid`. Pin one at the first review (`review_by` 2027-10-29).

## [1.11.1] — 2026-10-29

The approximation retires. `currency_at` now uses `introduced` and
`withdrawal_date` to bound its answer to the entry's lifetime.

### Changed

- `currency_at` is now exact for active entries with `introduced` set: it
  returns `None` before `introduced` and the entry's current `currency_codes`
  from then on. For entries without `introduced` (source silent), it returns
  `None`.
- For withdrawn entries, `currency_at` returns the successor's current currency
  (documented as an approximation; the withdrawn entry's historical currency is
  not in the tree) up to and including `withdrawal_date`, and `None` after it.
  v1.11.0 returned `None` before `withdrawal_date` and the successor's currency
  from then on, so `currency_at("DD", "1991-01-01")` and
  `currency_at("YU", "2004-01-01")` are now `None`.
- The 76 active entries with a null `introduced` (27 quarantined, 46 source
  silent, 3 not officially assigned) now return `None`; `AQ` was `[]` and `BJ`
  was `["XOF"]`. The returned currency is still the current one: the tree has
  no currency history, so `currency_at("DE", "1990-01-01")` is `["EUR"]`.
- The `currency-at` CLI subcommand exits 0 for a list, 4 for unknown (`None`),
  1 for a code that is in neither array, and 2 for a malformed date. It
  previously exited 1 for every `None`.
- `currency_at` is no longer deprecated.

## [1.11.0] — 2026-10-29

Time becomes a fact, not an approximation. The first data-enrichment release:
a new `introduced` field and the first exact temporal query.

### Added

- The `introduced` field on every active and withdrawn entry in
  `iso3166.json`, `schema.json` and the four wrapper data copies. It is the
  date the ISO 3166-1 standard added the code, or `null`. 176 of 252 active
  entries have a date; 76 active entries and all 25 withdrawn entries are
  null. The source is Wikipedia's ISO 3166-1 "Changes" table, an explicit
  source-policy exception (docs/decisions/introduced-field.md).
- `is_active_on(code, date)` in Python, JavaScript (`isActiveOn`), Rust and Go
  (`IsActiveOn`), and the `is-active-on` and `introduced` CLI subcommands in
  `tools/iso3166_cli.py` and the packaged `iso3166` script. The query is
  tri-state: true, false, or unknown (`None` / `null` / `nil`).
  See docs/QUERIES.md, Query 9.
- Exit code 4 ("unknown") for the two tri-state CLI subcommands.
- Eight `is_active_on` cases in `tests/cross_language_consistency.json`.

### Deprecated

- `currency_at`'s approximation is deprecated. v1.11.1 replaces it with an
  exact implementation built on `introduced`; v1.11.0 does not change the
  query.

### Known Nulls

- 76 active entries (27 quarantined, 46 source silent, 3 not officially
  assigned) and 25 withdrawn entries have a null `introduced`. Reasons are in
  `tools/introduced_snapshot.json` (`meta.null_reasons`) and
  docs/decisions/introduced-field.md.

## [1.10.2] — 2026-10-28

Clear the deck. A polish release: no registry data, no new queries, no new
fields. Three gaps that v1.10.1 left open.

### Changed

- `--raw` takes an optional FIELD in `wrappers/python/iso3166/cli.py` and
  `tools/iso3166_cli.py` (`nargs="?"`). Bare `--raw` means `alpha_2`
  (`code` for `validate`); `info --raw` without a field is a usage error
  (exit 2). `iso3166 successors YU --raw` now prints `CS`, `ME`, `RS`, the
  same as `--raw alpha_2`. `--raw code` is still rejected outside `validate`,
  because `code` is not a registry field. Both CLIs had the same
  required-argument behavior; they stay identical.

### Documentation

- `CONTRIBUTING.md` — new "Release prerequisites" section: `gh`
  (authenticated), python3, cargo with `rustup component add clippy` (the
  gate has run `cargo clippy` since v1.10.1), node and go (the
  cross-language check), and `requirements-dev.txt`.
- `docs/RELEASE_PATTERN.md` Rule 28, `gh run list` can be empty right after a
  push (a manual `gh run watch` failed with `HTTP 404` in v1.10.0 and
  v1.10.1; `release.sh` polls through it), with its receipt in
  `docs/README-AUDIT-NOTES.md`.

## [1.10.1] — 2026-10-28

The release process tests itself. A tooling release: no registry data, no new
queries, no new fields. Each item answers a specific failure from v1.10.0,
which took six `release.sh` attempts.

### Added

- `tests/test_release_force.sh` — runs `scripts/release.sh --force` in a
  throwaway repository (stub `gh`, stub tools, a 6000-commit history). It
  checks that a plain re-run refuses, that `--force --dry-run` is rejected,
  that `--force` resumes from the post-commit state and tags, and that
  `--force` without a release commit fails cleanly. It also rewrites the
  resume check back to the `git log | grep` pipeline form and requires the
  long-history scenario to fail, so the test is known to catch the SIGPIPE
  bug fixed in v1.10.0 (`63e9d1c`).
- `docs/RELEASE_PATTERN.md` Rule 27, `set -euo pipefail` with
  `if ! cmd | grep` is broken, and its receipt in
  `docs/README-AUDIT-NOTES.md`.

### Changed

- `scripts/release.sh` gate runs `cargo clippy --all-targets -- -D warnings`
  in `wrappers/rust`, as CI already did. v1.10.0's CI failed on an unused
  import that `cargo test` does not report. The README gate list and count
  (28) and `docs/STATE.md` follow.
- **BREAKING for users of the installed `iso3166` script:** the packaged
  command line (`wrappers/python/iso3166/cli.py`) now has the nine derived
  subcommands (`is-eu`, `is-eea`, `is-eurozone`, `region-tree`,
  `borders-transitively`, `succession-path`, `calling-code-for`,
  `currency-at`, `region-countries`) and matches `tools/iso3166_cli.py`. Its
  `successors` and `predecessors` now return the full transitive closure
  (they returned terminal successors and ancestors only), and
  `successors --json` has a `successors` key in place of
  `terminal_successors`. `is-eu`, `is-eea` and `is-eurozone` print
  true/false to stdout and exit 0 whenever the code exists. The packaged
  script calls the `CountryRegistry` methods; it does not import `tools/`,
  which the pip package does not contain. This closes the divergence that
  v1.10.0 recorded under `[Unreleased]`.

### Already in place

- `check_docs_match_tree.py` was already in the `release.sh` gate (after
  `check_state_doc.py`) and in CI; nothing to add.

## [1.10.0] — 2026-10-27

The registry answers questions, not just carries fields. Eleven derived
queries are available in the Python, JavaScript, Rust and Go wrappers and in
`tools/iso3166_cli.py`, all answered from `iso3166.json` at v1.9.3. No new
fields, snapshots or ADRs. The contract is `docs/QUERIES.md`, written from
the tree; its worked examples are re-run against the tree by
`test-derived-queries.sh`.

### BREAKING

- **BREAKING:** the CLI's `successors` and `predecessors` subcommands
  (`tools/iso3166_cli.py`) now return the full transitive closure, matching
  the wrappers. Previously they returned terminal successors/ancestors only.
  This is a breaking change for CLI users; it aligns the CLI with the
  wrappers. `successors YU --raw` now prints `CS`, `ME`, `RS` (was `ME`,
  `RS`); `successors YU --json` has a `successors` key in place of
  `terminal_successors`; `predecessors CS` now prints `YU` (was nothing).
  The fixture's `successors` and `predecessors` sections changed with it
  (`terminal` is now `successors`).

### Changed

- The `is-eu`, `is-eea` and `is-eurozone` subcommands print true/false to
  stdout. Exit codes follow the CLI's standard contract (0 success, 1 not
  found, 2 usage error, 3 registry missing), consistent with every other
  subcommand. This matches the wrappers: the boolean is the answer, the exit
  code is the plumbing. With `--json` they print `{"code": "DE", "is_eu":
  true, "result": "true"}`.

### Added

- `docs/QUERIES.md` — the design contract: signatures in four languages and
  the CLI, semantics, edge cases with the tree's values, a "Worked examples
  index" of 87 reproducible examples, deprecation triggers.
  `docs/QUERIES-DECISIONS.md` — the rationale and the deferred-items table.
- `wrappers/python/iso3166/derived.py` — `DerivedQueries` mixin on
  `CountryRegistry`: `is_eu`, `is_eea`, `is_eurozone`, `region_tree`,
  `borders_transitively`, `succession_path`, `successors`, `predecessors`,
  `calling_code_for`, `currency_at`, `region_countries`.
- `wrappers/javascript/derived.js`, `wrappers/rust/src/lib.rs`,
  `wrappers/go/registry.go` — the same queries with idiomatic names. JS
  results are frozen arrays.
- `tools/iso3166_cli.py` — nine subcommands: `is-eu`, `is-eea`,
  `is-eurozone`, `region-tree`, `borders-transitively`, `succession-path`,
  `calling-code-for`, `currency-at`, `region-countries`.
- `tests/cross_language_consistency.json` — 87 `derived_queries` cases,
  generated by `tools/gen_consistency_fixture.py`.
  `tools/check_cross_language.sh` runs them through all four wrappers and the
  CLI via `tools/cross_language_derived.py`.
- `README.md` — "Derived queries" section.

### Approximate queries

- `is_eu`, `is_eea`, `is_eurozone` use a hardcoded list of the 27 EU members
  at v1.9.3. Deprecated by `is_eu_member_at` in v1.12.0.
- `currency_at` returns an active country's current currency for every date,
  and a withdrawn code's successors' current currency from its withdrawal
  date. It returns `None` where the tree has no currency (every withdrawn
  entry before withdrawal, for example `DD` in 1990). Deprecated by the
  `introduced` field in v1.11.0.

### Known limits

- `calling_code_for` is country level: the tree stores `1`, not area codes,
  and `44` is shared by GB, GG, IM and JE.
- `region_tree("TW")` and `region_countries("Antarctica")` are empty:
  `TW` and `AQ` have no region in the tree.

## [1.9.3] — 2026-10-26

Tool truth. The CI toolchain is pinned and current, the docs listed in the
v1.9.2 follow-ups are corrected, and `check_docs_match_tree.py` checks
three more of them. The version-string policy is recorded in
`docs/decisions/v1.9.3-version-policy.md`.

### Fixed

- `.github/workflows/validate.yml` — `govulncheck` is pinned to `v1.1.4`
  instead of `@latest`. `govulncheck` v1.2.0 and later require Go 1.25 or
  newer, while the Go wrapper job runs Go 1.23 and 1.24, so `@latest`
  made `go install` download a newer toolchain mid-job. v1.1.4 declares
  Go 1.22.0.
- `.github/workflows/validate.yml` — `actions/checkout` v4 -> v5,
  `actions/setup-python` v5 -> v6, `actions/setup-node` v4 -> v5 and
  `actions/setup-go` v5 -> v6, all of which run on Node 24 (the old
  majors run on Node 20).
- `README.md` — "four auxiliary checks" is now eight, and the table lists
  each check with where it runs (CI, release gate, or both).
- `docs/LAYERS.md` — the CURATED table gains the consistency fixture,
  `docs/WITHDRAWN.md` and `docs/STATE.md`, which `release.sh` step 2
  regenerates.
- `docs/ENRICHMENT.md` — the `subregion` section now lists all five
  active entries whose subregion is null (AQ, EU, TW, UK, XK) and drops
  the claim that each carries an explanatory note.

### Added

- `tools/check_docs_match_tree.py` — three more checks: the README's
  auxiliary-check count and table, `docs/LAYERS.md` naming every
  generator `release.sh` step 2 runs, and `docs/ENRICHMENT.md` naming
  every entry with a null `subregion`.
- `docs/decisions/v1.9.3-version-policy.md` — records how
  `PROVENANCE.md` and `CONTRIBUTING.md` carry a version string, and the
  alternative.

### Notes

- `dtolnay/rust-toolchain@stable` is unchanged: it is a rolling channel
  by design, not `@latest`. Newer majors of the four bumped actions
  (v7 at the time of writing) were not evaluated.

## [1.9.2] — 2026-10-25

Documentation truth. The docs now match the tree, and a new check keeps
them matching: `check_docs_match_tree.py` runs in CI and in the release
gate.

### Fixed

- `README.md` — the release gate section said "Fourteen checks" and
  listed eleven groups. It now says 27 checks (26 plus the new
  `check_docs_match_tree.py` below) and lists every gate step, including
  `check_registry_freshness.py`, `check_state_doc.py` and the aggregated
  Parquet check. The CI job count reads 21, including the new job below.
- `docs/ENRICHMENT.md` — said "four enriched fields" and listed four
  fields in its tables; it documents eight. The field table, the CI gates
  list (now eight `check-fields` steps) and the refresh policy table
  cover all eight.
- `docs/PROVENANCE.md` — gains "current as of" and a per-field source and
  refresh table. The sources table no longer marks populated fields
  "(future)", lists the actual sources of `languages` (CIA World Factbook)
  and `borders`, and the quarterly audit threshold reads 365 days, the
  limit `check_registry_freshness.py` enforces (it said 18 months).
- `CONTRIBUTING.md` — said every push runs 14 jobs and listed 14. It now
  states 21 and lists them all.

### Added

- `tools/check_docs_match_tree.py` — checks the README gate and CI job
  counts, the ENRICHMENT.md field count, the PROVENANCE.md and
  CONTRIBUTING.md versions, that LAYERS.md names every root Parquet file,
  and that CONTRIBUTING.md names every CI job. New `check-docs-match-tree`
  CI job and a gate step in `scripts/release.sh`.
- `docs/decisions/v1.9.2-amendments.md` — records where the tree differs
  from decisions D2, D3, D5 and D7 of `v1.0.0-decisions.md`.
- `docs/README-AUDIT-NOTES.md` — receipts for the doc-truth fixes.

### Notes

- `PROVENANCE.md` and `CONTRIBUTING.md` carry a version string that the
  new check ties to `VERSION`: each release must update both, or the gate
  fails. That is the intended forcing function.
- `docs/LAYERS.md` already listed `countries_by_region.parquet` in its
  AGGREGATED section; no change was needed.

## [1.9.1] — 2026-10-25

Release gate hardening. The release pipeline now enforces three things
that existed but were not enforced: registry freshness, regeneration of
the aggregated Parquet, and regeneration of `docs/STATE.md`. The ISO 4217
snapshot's review date is extended.

### Fixed

- `scripts/release.sh` — `check_registry_freshness.py` is now in the
  release gate. A registry with any `last_verified` older than 365 days
  fails the release at step 2. CI is unchanged: freshness is a gate check,
  not a CI check (rule 25). The oldest `last_verified` today is
  2026-09-22, so the gate starts failing on 2027-09-23 unless entries are
  re-verified.
- `scripts/release.sh` — step 2 now regenerates
  `countries_by_region.parquet` (`export_aggregated.py`, after
  `export_parquet.py`). The gate already ran `export_aggregated.py
  --check`, so a forgotten regeneration failed the release late; now it
  does not happen (rule 26).
- `scripts/release.sh` — step 2 now regenerates `docs/STATE.md`
  (`gen_state_doc.py`). Before, its title version would have disagreed
  with VERSION after the bump and `check_state_doc.py` would have failed
  the gate on every release after v1.9.0.
- `tools/iso4217_snapshot.json` — `meta.review_by` extended from
  2026-12-26 to 2027-10-25. The snapshot content is unchanged: it already
  carries ISO 4217 v1.8.0 (`iso4217_updated` 2026-10-16), so this is a
  review-date extension, not a re-vendoring.

### Changed

- `tools/gen_state_doc.py` — known limitation 5 is computed from where
  `check_registry_freshness.py` runs (it now reads "the release gate only,
  not CI"). `docs/STATE.md` is regenerated: the gate has one more check and
  the ISO 4217 review-by date moved.

### Added

- `docs/RELEASE_PATTERN.md` — rules 25 (registry freshness is a gate
  check, not a CI check) and 26 (every derived artifact is regenerated by
  `release.sh` step 2). `docs/README-AUDIT-NOTES.md` gains receipts for
  both, and `tests/test_release_pattern.py` pins them.

### Notes

- The ISO 4217 snapshot's `refresh_cadence` is still `quarterly`, so a
  review date a year out is looser than the cadence. It is a stopgap until
  the snapshot is next refreshed from ISO 4217.

## [1.9.0] — 2026-10-25

State documentation. The registry is now externally auditable: a
single state document, machine-verified on every push.

### Added

- `docs/STATE.md` — current state as of v1.9.0: registry data counts,
  per-field populated counts, cross-registry snapshot versions,
  CI summary, and known limitations. Every number is computed.
- `tools/gen_state_doc.py` — generates `docs/STATE.md` from the tree;
  re-run it on each release.
- `tools/check_state_doc.py` — verifies every numeric claim in
  `docs/STATE.md` against the tree (registry counts, per-field counts
  and missing-lists, snapshot versions and review dates, CI job and
  gate counts, title version). Fails CI on drift. New `check-state-doc`
  CI job and a gate step in `scripts/release.sh`.
- `tools/check_registry_freshness.py` — enforces `last_verified`
  within 365 days across all entries. `--today` flag for testing,
  `--warn` mode for advisory use. Not wired into CI or the gate.
- `docs/RELEASE_PATTERN.md` — rule 24: state docs are generated and
  verified. `docs/README-AUDIT-NOTES.md` gains the receipt, and
  `tests/test_release_pattern.py` pins the rule.

### Changed

- `iso3166.json` — `AI` (Anguilla) `subregion` corrected from
  `"Caribbean"` to `"Latin America and the Caribbean"` (the M49
  subregion name; the other 27 Caribbean entries already used this
  form). `note` records the correction. The CSV, TSV, SQL, Parquet and
  wrapper copies, and `countries_by_region.parquet` (which had a
  separate `Caribbean` group of one), are regenerated from it.
- `.github/workflows/validate.yml` and `scripts/release.sh` — the
  `enrich_field.py --check` runs for `subregion` and
  `intermediate_region` are now in the `check-fields` job and the
  release gate. Previously they had working `--check` modes (v1.8.3)
  but were not wired into either.

### Notes

- This is the last release before the ecosystem release (v1.10.0).
  After v1.10.0, all four registries share one `RELEASE_PATTERN.md`
  ruleset with receipts and one `AUDIT.md` tool inventory.
- `check_registry_freshness.py` uses a 365-day threshold. ISO
  3166-1 amends every 1-3 years; a year of staleness is the
  threshold that forces annual re-attestation without being
  over-aggressive.
- The `ISO 4217` snapshot `review_by` is 2026-12-26;
  `check_snapshot_freshness.py` fails after that date unless the
  snapshot is refreshed.

## [1.8.3] — 2026-10-22

Release correctness. Three defects in `release.sh` and the enrichment
and export tools that made checks pass when they should have failed, or
fail on a correct tree. `iso3166.json`, the schema and the wrapper APIs
are unchanged.

### Fixed

- `scripts/release.sh` — the preflight now refuses unless every CI run
  on HEAD concluded `success`. It names `failure`, `cancelled`,
  `timed_out` and `startup_failure` in its message, and refuses any
  other conclusion too (`skipped`, `neutral`, `action_required`,
  `stale`, none). Before, it matched only `failure`: a `cancelled` run,
  which is what `cancel-in-progress` produces when a newer push
  supersedes it, passed with "CI on HEAD is green", and a `--dry-run`
  ran to the end. Step 4 already refused non-success conclusions, so no
  tag could be created on unverified code; the preflight now stops the
  release before it bumps and pushes the release commit. Found in
  v1.8.2 verification.
- `tools/enrich_field.py --check` — `subregion` accepts `AQ` and `TW` as
  legitimately null (UN M49 assigns them no subregion), and
  `intermediate_region` is required only where M49 defines one, under
  Sub-Saharan Africa and Latin America and the Caribbean. Before, both
  exited 1 on a correct tree (2 and 144 entries flagged). A missing value
  on any entry that does need one is still reported. `--list-missing`
  follows the same rule.
- `tools/export_aggregated.py` — added `--input` and `--output`, and its
  default paths now resolve against the repository root, so it works from
  any directory (v1.8.2 left this tool out because its tests depended on
  the current directory). The tests pass explicit paths into a temporary
  directory instead of changing directory, and check that the committed
  `countries_by_region.parquet` is not touched. Messages for the default
  paths are unchanged.

### Added

- `docs/RELEASE_PATTERN.md` — rule 23: the preflight refuses on any
  non-success CI conclusion.
- `docs/README-AUDIT-NOTES.md` — rule 23 receipt.

### Notes

- This is the last release in the v1.8.x "correctness" phase. v1.9.0
  begins the "state" phase with `docs/STATE.md` and `check_state_doc.py`.
- Hyphenated calling codes (`1-340`) are accepted by `tools/validate.py`
  and `tools/enrich_field.py` since v1.8.2, but `schema.json` still
  requires digits only, so the schema layer would reject one. Deferred
  to a v1.9.x schema ADR.

## [1.8.2] — 2026-10-22

Tool correctness. Small defect fixes across the toolkit found during
the v1.7.x-v1.8.x audit. `iso3166.json`, the schema and the wrapper APIs
are unchanged.

### Fixed

- `tools/check_mojibake.py` — corrected the duplicated and truncated
  range-signature docstring, and made it a raw string so the byte
  patterns it quotes print as written. Added the
  `\xc3\x82\xc2[\x80-\xbf]` pattern for `Â`+C2xx corruption. The
  accented-letter range missed the whole U+0080-U+00BF block (64 code
  points: currency symbols `¢ £ ¥`, `¿ ¼ ½ ¾`, the copyright and degree
  signs, guillemets).
- `tools/check_version_consistency.py` — corrected the docstring
  (Cargo.lock and the README badge are both checked; the prior text said
  they weren't). Relaxed the badge regex from `-orange` only to any
  colour name or hex value. Before, a badge in another colour was
  silently skipped, so a wrong README version passed.
- `tools/gen_iso4217_snapshot.py` — removed `"generated": date.today()`
  from the output. `--check` compares the whole file, so it failed the
  day after generation. `--check` is now deterministic. The `generated`
  key is also removed from `tools/iso4217_snapshot.json`, which must
  match the generator's output.
- `tools/validate.py`, `tools/enrich_field.py` — `CALLING_CODE_RE` now
  lives in `tools/patterns.py` and both tools use it. `validate.py`
  accepted only digits while `enrich_field.py` accepted `1-340`-style
  sub-prefixes. No data uses the hyphen form. `schema.json` still
  requires `^[0-9]+$`, so the schema layer would still reject a hyphen
  form; that is a schema change and is not made here.
- `tools/export_parquet.py` — module docstring corrected to match the
  implementation (byte comparison, with pyarrow pinned in
  `requirements-dev.txt`). It promised "logical content, not bytes"
  while `--check` used `read_bytes() ==`.
- `README.md` — the `docs/`, `tools/` and `tests/` trees were stale
  (listed `v1.6.7-verification.md`; omitted `input-contract.md`,
  `AUDIT.md`, `README-AUDIT-NOTES.md`, four tools and the test files).

### Changed

- **`PROJECT_ROOT` consistency.** 17 tools (`audit_languages.py`,
  `build_initial_data.py`, `check_iso4217_snapshot.py`,
  `check_version_consistency.py`, `enrich_field.py`,
  `enrich_independent.py`, `enrich_official_name.py`,
  `enrich_withdrawn.py`, `export_csv.py`, `export_sql.py`,
  `export_parquet.py`, `gen_consistency_fixture.py`,
  `gen_withdrawn_doc.py`, `gen_iso4217_snapshot.py`, `parse_source.py`,
  `sync_wrappers.py`, `validate.py`) now resolve repository files with
  `Path(__file__).resolve().parent.parent` instead of relative
  `Path("iso3166.json")`, so they work from any directory. They exit 2
  with a message if `iso3166.json` is not beside `tools/`. A path given
  on the command line still resolves against the current directory.
  Messages that name a file now print its absolute path.
  `export_aggregated.py` and `iso3166_cli.py` are deliberately left
  CWD-relative: the tests for the first run it in an isolated directory.

### Added

- `tools/patterns.py` — shared regex module. Currently exports
  `CALLING_CODE_RE`. Tools import it as `from patterns import ...`.
- `tools/check_release_claims.py` — supports `{file, absent}` claims
  (the docstring documented only `contains`). A claim may combine
  `contains` and `absent`. Unknown keys and empty or non-string needles
  now fail instead of degrading to an existence check, and a binary
  file fails cleanly instead of raising `UnicodeDecodeError`.
  Existence-only claims never read the file.
- `docs/RELEASE_PATTERN.md` — rules 20 (bundle layout guard), 21
  (deliver as `.tar.gz`), 22 (preflight "CI running" is normal, not
  stuck).

### Notes

- The `absent` claim type is self-tested by this release's manifest
  (3 claims use it).
- `tools/patterns.py` is the first shared module. It exists because
  `validate.py` and `enrich_field.py` had divergent patterns for
  calling codes; any future shared regex gets the same treatment.
- F31 (upstream-drift detection, from the ISO 4217 v1.9.x thread) is
  deferred to a future release. Not in scope here.

## [1.8.1] — 2026-10-22

Pattern documentation parity with ISO 4217 and ISO 10383. No code
or data changes.

### Changed

- `docs/RELEASE_PATTERN.md` adopts A10 (three-file split: rules,
  tool inventory, rewrite receipts) and A11 (CURATED compares bytes;
  AGGREGATED compares logical content, with `assert_frame_equal` as
  the reference implementation).

### Added

- `docs/AUDIT.md` — tool inventory: producers, validators, enrichers.
  Each row records whether the tool runs in CI and in the release gate;
  producers and enrichers also record whether a `--check` mode exists.
- `docs/README-AUDIT-NOTES.md` — receipts for rules 16-19 and A10-A12,
  plus F31 (upstream-drift detection, deferred to v1.9.1).

### Notes

- This release is documentation only. It does not change `iso3166.json`,
  the wrappers, the CLI, or the release script.
- The three-file split matches the shape adopted by ISO 4217 v1.8.4
  and ISO 10383 v1.0.4. Receipts and audit inventory are repo-specific.
- `docs/AUDIT.md` records four gaps and this release does not close
  them: `gen_iso4217_snapshot.py` and `enrich_independent.py` run in
  neither CI nor the release gate; `check_release_claims.py` runs in the
  gate only; `parse_source.py --verify` runs in CI only.
- `tools/export_parquet.py` compares bytes in `--check` but its docstring
  still says it compares logical content. The mismatch is recorded in
  `docs/README-AUDIT-NOTES.md` (A11) and not corrected here.
- F31 (upstream-drift detection): ISO 4217 held their snapshot at
  v1.6.9 through our v1.8.0 because their freshness check is
  calendar-based, not release-based. Deferred to v1.9.1 as their
  audit-closure follow-up.

## [1.8.0] — 2026-10-22

Input contract. The four language wrappers now agree on empty strings,
sentinel numeric codes, and withdrawn-entry behavior. Breaking changes
in all four wrappers; migration notes below and in
`docs/decisions/input-contract.md`.

### BREAKING

- **Python**: `Country.currency_codes`, `calling_codes`, `tlds`,
  `languages`, `borders`, `replaced_by` are now `tuple[str, ...]`
  instead of `list[str]`. Consumers that do `isinstance(x, list)`
  must switch to `isinstance(x, tuple)`. Indexing, iteration, and
  `in` are unchanged. Use `list(x)` where a mutable copy is needed.
- **JavaScript**: `Country` list fields are now deep-frozen. Consumers
  that did `us.currency_codes.push(...)` will throw. Use `.slice()`
  or spread `[...us.currency_codes]` to copy first.
- **Go**: `Active`, `ByAlpha2`, `ByAlpha3`, `ByNumeric` now return
  `Country` (value) instead of `*Country` (pointer). Consumers that
  compare with `== nil` must switch to `country.Alpha2 == ""` or
  check a new `Exists() bool` method. The returned value owns private
  copies of its slices and string pointers, so mutating it can no
  longer corrupt the registry.
- **Rust**: no signature changes; `by_numeric` and `with_numeric` now
  reject `""` and the sentinel `"000"` as documented in the ADR.
- **All wrappers**: `by_numeric("000")` and `by_numeric("0")` now
  return null/nil/None. They previously returned Kosovo (`XK`), whose
  numeric code is the placeholder `"000"`. `by_numeric("")` now
  returns null/nil/None in Python, JavaScript and Rust (it previously
  returned `XK`; Go already returned nil). `search("")` now returns an
  empty list in Python, JavaScript and Rust (it previously returned
  every entry). `region("")` and `subregion("")` now return an empty
  list in Python and JavaScript (they previously returned the entries
  that have no region or sub-region).

### Added

- **DEC-2 ADR** at `docs/decisions/input-contract.md`.
- `with_alpha3`, `with_numeric` (Python/Rust), `withAlpha3`,
  `withNumeric` (JavaScript), `WithAlpha3`, `WithNumeric` (Go) —
  symmetric to the existing `with_alpha2`. They return withdrawn
  entries as well as active ones.
- Go: `Country.Exists()`.
- Python wrapper CLI: `successors` and `predecessors` subcommands,
  a `--active-only` flag on `lookup`, and `--raw version|updated|
  source|schema_version` on `info`.
- Fixture cases: `empty_inputs`, `lookup_numeric_absent`,
  `lookup_alpha2_ambiguous`, `successors`, `predecessors`, each with
  its own `enforced` flag.

### Fixed

- Python wrapper CLI now uses `CountryRegistry` (previously
  reimplemented queries, causing `lookup` and `active()` to
  disagree on withdrawn codes). `lookup` still returns withdrawn
  entries by default; `--active-only` matches `active()`.
- Python wrapper CLI: `--raw` prints one empty line for a missing
  value and for an empty list (an empty list previously printed
  nothing). `search ""` now matches nothing instead of everything.
- `tools/check_cross_language.sh` treats a code that all four
  wrappers report as not found (for example a withdrawn code such as
  `AN`) as agreement instead of a failure.

### Notes

- This is the input contract release. Consumers can now rely on
  empty-string and sentinel-code behavior being identical across
  all four wrappers, enforced by the shared fixture.

## [1.7.4] — 2026-10-21

Release-pipeline robustness and citation completeness.

### Fixed

- `scripts/release.sh` — increased `CI_START_TIMEOUT` from 60s to 180s.
  GitHub Actions regularly takes 90-120s to register a workflow run;
  the 60s limit caused a false-positive partial-release state in v1.7.3.
- `iso3166.json` — added missing `official_name source:` citations for
  11 entries (BR, CN, DE, FR, GB, IN, JP, RU, TW, US, ZA) that had
  official names but no recorded source URL.

### Added

- `.gitignore` — ignores `pages/` so manual ISO OBP harvests are never
  accidentally committed to the repository.
- `docs/RELEASE_PATTERN.md` — rules 18 (CI queueing latency) and 19
  (split releases by decision dependency) codified from the v1.7.2 and
  v1.7.3 recoveries.

### Notes

- All 249 officially-assigned entries now carry an `official_name source:`
  line. `enrich_official_name.py --check` is fully green.
  
## [1.7.3] — 2026-10-20

`independent` corrected for the active set per ISO 3166-1's designation.

### Changed

- **Downstream coordination.** ISO 4217, ISO 10383, and Exchange
  Calendar hold snapshots of this registry. All three should
  re-vendor on this release. The `independent` field is corrected
  for 184 active entries (previously `false` for most sovereign
  states); the schema does not change, so re-vendoring is
  mechanical.
- `independent` re-derived from ISO 3166-1 OBP per-entry lookup
  (the schema's stated source), not CIA Factbook independence dates.
  Overrides: `XK` true, `TW` false, `EU` false. Withdrawn entries
  set per-code (11 true for sovereign states, 14 false for
  dependencies and territories).

### Added

- `tools/enrich_independent.py` — populate `independent` from OBP;
  `--check` compares `iso3166.json` against the companion snapshot
  (exit 0 with a warning while the snapshot is empty).
- `tools/independent_snapshot.json` — audit trail: `{value,
  source_url, extracted_at}` per alpha-2.
- `tests/cross_language_consistency.json` — `independent` case, 20
  entries plus count bounds; all four wrappers assert once the
  snapshot is populated (`enforced`), and skip until then.
- `tools/validate.py` — Northern America business-layer rule
  (warn-only until `--strict-independent` is enabled).

### Fixed

- `docs/RELEASE_PATTERN.md` — rules 16 (don't reset VERSION) and
  17 (don't Ctrl+C during CI wait) from v1.7.2 recovery; preflight
  CI gate documented.

### Notes

- `UK` is exceptionally reserved and has no OBP entry. It is not
  overridden; its `independent` value is left unchanged and the tool
  lists it as unresolved.
- 11 entries (BR, CN, DE, FR, GB, IN, JP, RU, TW, US, ZA) have
  `official_name` populated but no `official_name source:` line.
  Not invented. `TODO(v1.7.4)`.

## [1.7.2] — 2026-10-20

Source citation repair. `enrich_field.py` no longer overwrites prior
fields' source citations; 250 notes reconstructed to carry one
`<field> source:` line per populated field. No schema change; no
consumer-visible data change beyond the `note` field format.

### Fixed

- `tools/enrich_field.py` — `record_source` writes
  `<field> source: <url>` instead of bare `source: <url>`.
  Prior to this release, each enrichment run overwrote the
  previous field's citation. `enrich_withdrawn.py` and
  `enrich_official_name.py` unchanged: the former's `--source`
  covers the whole entry, the latter already uses
  `official_name source:`. 
- CI (`check CLI contract`) — the `--csv US row matches iso3166.csv`
  check compared `tail -1` of the CLI output against `grep '^US,'` of
  `iso3166.csv`. That works only when the `note` field is single-line;
  after this release's migration, US's note carries eight per-field
  citations across eight physical lines, and the check compared the
  first line against the last. Replaced with a Python check that
  parses both sides with `csv.reader` and asserts full-row equality.
- `scripts/release.sh` — preflight now refuses to run if CI on HEAD
  has not completed green. First instance: v1.7.2's initial release
  attempt, when the pre-release commit was still running CI; GitHub
  cancelled it when the release commit pushed, and the release
  inherited the failed check.
  
### Changed

- `iso3166.json` — 250 notes reconstructed. Prior to this release,
  238 entries carried two source lines for up to eight enriched
  fields. The migration reconstructs each field's URL from
  `enrich_field.py`'s `FIELDS[field].source_template.format(code=alpha_2)`
  (a pure function of field and alpha-2), not guessed. Entries
  whose surviving bare URL did not match a populated field's
  template are left untouched and flagged.

### Added

- `tools/migrate_notes_to_per_field.py` — one-shot, idempotent
  migration from the pre-v1.7.2 note format.
- `tests/test_enrich_field_citations.py` — 5 cases.

### Notes

- 11 entries have `official_name` populated but no
  `official_name source:` line: BR, CN, DE, FR, GB, IN, JP, RU,
  TW, US, ZA. The migration does not invent a citation.
  `TODO(v1.7.3)`: re-run `enrich_official_name.py` on these 11.
- The `independent` field correction is deferred to v1.7.3.
  Downstream registries (ISO 4217, ISO 10383, Exchange Calendar)
  continue to hold their snapshots; no re-vendor needed on v1.7.2.

## [1.7.1] — 2026-10-20

Trust the script. Release-pipeline safety fixes; no data or schema changes.

### Fixed

- `requirements-dev.txt` — repaired the corruption committed in
  `e5080fd` (`pyarrow==26.0.0pandas` plus duplicate `pandas` lines).
  CI has been failing on `pip install -r requirements-dev.txt` on
  every push since the corruption landed. Contributors following
  `CONTRIBUTING.md` were blocked.
- `scripts/release.sh` — verify tag message before push, delete local
  tag on any verification failure. Adopted from ISO 4217's A12.
- `scripts/release.sh` — refuse if the target tag already exists
  locally or on origin. Prevents "commit pushed, tag orphaned" after
  a manual recovery.
- `scripts/release.sh` — refuse a release whose staged changes touch
  only paths ignored by `validate.yml`, and exit early if CI does not
  start within 60 seconds.

### Added

- CI: `pip install --dry-run -r requirements-dev.txt` step in all four
  jobs that install dev requirements.
- CI: `pip-audit --strict`, `govulncheck`, and `cargo audit` in wrapper
  jobs, per `RELEASE_PATTERN.md` rule 9 (adopted from ISO 4217 during
  v1.8.4 coordination).

### Notes

- Platform requirement (`Linux-only, GNU tools`) documented in the
  `scripts/release.sh` header as of `6d4d60f`.
- Audit results: `pip-audit` clean; `govulncheck` clean; `cargo audit`
  clean at 12 crate dependencies.
- Downstream coordination: this release does not change the
  `iso3166.json` data or schema. ISO 4217, ISO 10383, and Exchange
  Calendar can re-vendor the same snapshot. The `independent` field
  correction ships in v1.7.2 and will require re-vendoring at that
  time.
  
## [1.7.0] — 2026-10-18

Add AGGREGATED layer and enforce Medallion Architecture.

### Added
- `tools/export_aggregated.py` — groups the CURATED Parquet layer by region and subregion, writing `countries_by_region.parquet`.
- `tests/test_architecture.py` — AST guardrail ensuring the AGGREGATED layer never imports `json` or reads `.json` files.
- `tests/test_export_aggregated.py` — full test suite for the new tool, isolated via `tmp_path`.
- `docs/LAYERS.md` updated to document the three-tier architecture.

### Changed
- `RELEASE_PATTERN.md` updated with the CURATED (byte) vs AGGREGATED (content) check distinction.

## [1.6.9] — 2026-10-16

Bulgaria adopts the euro; ISO 4217 snapshot refreshed.

### Fixed

- BG `currency_codes` updated from `["BGN"]` to `["EUR"]` via
  `enrich_field.py`. ISO 4217 amendment 180 withdrew BGN and
  placed Bulgaria under the euro.
- `tools/iso4217_snapshot.json` refreshed from ISO 4217 v1.8.0.
  BGN is no longer in the active set.

### Notes

- The BG change was present as a working-tree edit during
  v1.6.7 and reverted in v1.6.8 cleanup. It lands here as a
  proper enrichment-tool change with a source citation.

## [1.6.8] — 2026-10-16

Four findings from Exchange Calendar's v2.4.0 review.

### Fixed

- `tools/check_mojibake.py` gains cp1252 and U+FFFD signatures.
  The cp1252 em-dash prefix family — the lead bytes of an 
  em-dash reinterpreted through Windows-1252 — was not caught.
  Neither was the U+FFFD replacement character.
- The first signature's docstring described `e2 80 9a` as a
  corrupted em-dash; it is U+201A, a legitimate character. The
  docstring now names each signature accurately.
- `scripts/release.sh` `check_no_orphan_variables` — the comment
  filter `^\s*#` never matched because `grep -n` prefixed line
  numbers. A `$VAR` inside a comment fired the check.

### Added

- `docs/RELEASE_PATTERN.md` names the `[Unreleased]` convention.
  Presence, not position: both the CI check and `release.sh`
  locate the target heading anywhere in `CHANGELOG.md`.
- `tools/check_snapshot_freshness.py` docstring names the two
  mechanisms: the consumer's cross-reference check and
  `review_by`. Neither replaces the other.

### Changed

- `docs/RELEASE_PATTERN.md` reviewer block records Exchange
  Calendar v2.4.0 as of 2026-10-06.

## [1.6.7] — 2026-09-29

Gate fails fast on first failing check; v1.6.6 claims landed.

### Fixed

- `scripts/release.sh` gate block changed from a brace group to
  a subshell with `set -e`. A brace group on the left of `||`
  disables `set -e`, so every check inside was advisory. v1.6.6
  shipped with two failing claims because the gate reported
  "passed" regardless of the results. The subshell restores
  fail-fast: any failing check stops the release.
- `docs/RELEASE_PATTERN.md` gains operator-hygiene rule 6b: the
  commit message is a claim about the diff, verified by
  `git diff --cached --stat` before every commit. The v1.6.6
  commit claimed two doc additions; only the attribution
  section landed.

### Not in this release

- No changes to registry data, schema, or wrappers.

## [1.6.6] — 2026-09-29

Orphan check fails; manifest precondition; attribution convention.

### Fixed

- `scripts/release.sh` `check_no_orphan_variables` now dies on
  finding, not warns. The check name implies fail-on-finding;
  v1.6.3 shipped the warn shape.
- The orphan-check info line no longer fires unconditionally.

### Added

- `scripts/release.sh` preflight calls
  `check_manifest_has_version`, failing before any version-site
  mutation if `tools/release_claims.json` has no entry for the
  version being released.
- `RELEASE_PATTERN.md` operator-hygiene rule 6b: the commit
  message is a claim about the diff; verify with
  `git diff --cached --stat` before every commit.
- `RELEASE_PATTERN.md` attribution convention: review-history
  entries name the repo each addition came from.

## [1.6.5] — 2026-09-28

Release-claims gate; v1.6.4 doc corrections landed.

### Added

- `tools/check_release_claims.py` — verifies machine-checkable
  claims about a release against the repository state.
- `tools/release_claims.json` — per-version manifest of claims.
- `scripts/release.sh` gate runs the claims check before the
  artifact regeneration. A missing manifest entry or a failing
  claim stops the release.
- `CONTRIBUTING.md` documents the convention.

### Fixed

- The v1.6.4 reviewer block and orphan-preflight convention,
  claimed but not applied, are now in `docs/RELEASE_PATTERN.md`.

## [1.6.4] — 2026-09-28

ISO 10383 as third reviewer; orphan preflight named as convention.

### Added

- `RELEASE_PATTERN.md` review history records the ISO 10383
  exchange.

### Not landed

- The reviewer-block entry and the orphan-preflight convention
  were claimed but not applied in this release. Corrected in
  v1.6.5.

### Not in this release

- No code change. v1.6.4 is documentation only.

## [1.6.3] — 2026-09-28

Wrapper tests for absent optional fields; orphan-variable preflight.

### Added

- Four wrapper tests reading the `optional_absent` fixture vector:
  Python, Go, Rust, JavaScript. Each asserts that a null
  `official_name` returns null and an empty `borders` list
  returns an empty list.
- `tools/gen_consistency_fixture.py` generates the
  `optional_absent` vector from `iso3166.json`.
- `scripts/release.sh` preflight warns on orphan variables — a
  heredoc referencing a renamed variable only fails at expansion
  time. The v1.6.2 report failure was this class.
- `docs/RELEASE_PATTERN.md` names the post-tag partial-release
  state (v1.6.2 is the reference example).

### Not in this release

- Reviewer-block entry for ISO 10383. Deferred to v1.6.4.

## [1.6.2] — 2026-09-27

RELEASE_PATTERN.md reconciliation; fixture vector for absent
optional fields.

### Added

- `RELEASE_PATTERN.md` gains the tag-immutability exception for
  tags created on a red commit by a pipeline defect. Cites ISO
  10383's ADR 0005.
- `RELEASE_PATTERN.md` adopts three ISO 4217 v1.7.0 additions:
  the registry-vs-snapshot section, the pipeline-exit-code
  operator-hygiene rule, and the mojibake implementation note.
- `tests/cross_language_consistency.json` gains an
  `optional_absent` vector: `EU` with `official_name: null`,
  `AG` with `borders: []`. Tests that read the vector are
  deferred to v1.6.3.

### Changed

- `RELEASE_PATTERN.md` implementations list adds ISO 10383
  (eight version sites, one polled workflow).
- Header adopts ISO 4217's "Adopted — reviewed by" status form.
- `tools/check_snapshot_freshness.py` docstring names the `meta`
  block requirement and the registry-vs-snapshot split.

### Not in this release

- Wrapper tests that assert the `optional_absent` contract.
  Deferred to v1.6.3; one wrapper per commit, each verified.

### Fixed

- Nothing behavioural. v1.6.2 is documentation and fixture.

## [1.6.1] — 2026-09-27

Sibling metadata for freshness check; poll-every-workflow fix.

### Added

- `tools/check_snapshot_freshness.py` reads a sibling file
  (`tools/<stem>.meta.json`) before falling back to the snapshot's
  own `meta` block. This is the vendored-snapshot shape: the
  snapshot stays byte-for-byte, the cadence metadata lives
  alongside. Output marks sibling-sourced entries with
  `(sibling)`.
- `CONTRIBUTING.md` gains an "Inbound notifications" section
  naming what ISO 3166 expects to hear from ISO 4217 and
  Exchange Calendar. Previously only the outbound direction was
  documented.
- `RELEASE_PATTERN.md` invariant 6 names a reference
  implementation for the poll-every-workflow shape and for the
  workflow-coverage check.

### Fixed

- `scripts/release.sh` poll loop now enumerates every run for the
  pushed SHA and asserts each is `completed success`. The previous
  shape filtered to `validate.yml` and used `head -1`, silently
  missing any second per-push workflow. Latent on ISO 3166 (one
  workflow); the same bug was active on ISO 4217 through v1.6.1.
- `scripts/release.sh` gains `check_workflows_covered`, which
  fails at preflight if any non-schedule workflow in
  `.github/workflows/` isn't in the declared poll list.

### Changed

- The workflow list is a `POLLED_WORKFLOWS` array instead of a
  single `WORKFLOW` constant.

## [1.6.0] — 2026-09-27

Version axes contract; release pattern document.

### Added

- `tools/version_axes.json` — declarative contract describing which
  files carry the registry version, and how to extract it. Adopted
  from iso4217/axes.json. One axis, ten sites, seven extractors.
  Not yet read by `check_version_consistency.py`; the refactor
  waits for ISO 10383's version.
- `docs/RELEASE_PATTERN.md` — generalizes the three stable
  `release.sh` implementations (ISO 4217, ISO 3166, Exchange
  Calendar) into a single pattern document. Eight essential
  invariants, two shapes of step 4, wrapper-copy test question,
  tag immutability and partial-release recovery, operator hygiene,
  mojibake self-trigger rule, vendored-snapshot `review_by` shape,
  snapshot drift.

### Changed

- Nothing. v1.6.0 is additive.

## [1.5.4] — 2026-09-27

Snapshot freshness check; CI scans docs.

### Added

- `tools/check_snapshot_freshness.py`. Reads every
  `tools/*_snapshot.json` and verifies `meta.review_by` is not in
  the past. Three states: ISO date (fail if past), the literal
  string `"closed"` (never checked), and null (warn, don't fail).
- `check-snapshot-freshness` CI job.
- `meta.review_by` and `meta.refresh_cadence` fields on all six
  snapshot files. `iso4217_snapshot.json` carries a 90-day cadence;
  the language, calling-code, and TLD snapshots carry 365 days;
  the two M49 snapshots are marked `"closed"`.

### Changed

- `scripts/release.sh` gate runs the freshness check after the
  mojibake scan.
- `validate.yml` no longer filters `docs/**` and `**/*.md` from
  the push trigger. Docs-only commits now run CI. The mojibake and
  freshness checks are sub-second, and the docs are exactly where
  mojibake lives.

## [1.5.3] — 2026-09-26

Adopt the mojibake scanner from ISO 4217.

### Added

- `tools/check_mojibake.py`, forked from iso4217 v1.6.1. Detects
  UTF-8 text that has been round-tripped through Latin-1, which
  corrupts accented characters in country names. Covers the three
  literal signatures (em-dash, check mark, box-drawing) plus a
  range regex for every accented Latin-1 character.
- `check-mojibake` CI job. Sub-second, blocking.
- `CONTRIBUTING.md` rule: any doc that shows corruption by example
  will trigger the check that detects it. Describe in prose, or
  mark the file with the mojibake skip marker.

### Changed

- `scripts/release.sh` gate now runs the mojibake scan against the
  release's own CHANGELOG and docstrings before committing.

## [1.5.2] — 2026-09-23

Use `repr` for scalar field display in enrich_field.py.

### Fixed

- `tools/enrich_field.py` renders scalar field values with `repr`
  in `--dry-run` and batch mode output. A scalar now prints as
  `'South America'` and a one-element list as `['South America']`,
  making the two visually distinct. The written value was already
  correct; only the display changed.

## [1.5.1] — 2026-09-23

Enrichment tooling covers the M49 fields; the intermediate snapshot
is no longer a stub.

### Added

- `tools/enrich_field.py` supports `--field subregion` and
  `--field intermediate_region`. Both fields are populated in
  `iso3166.json` from the v1.0.0 UN M49 import but were not
  reachable through the enrichment tool until this release.

### Changed

- `tools/m49_intermediate_region_snapshot.json` populated with the
  seven UN M49 intermediate regions used by the registry:
  Caribbean, Central America, Eastern Africa, Middle Africa, South
  America, Southern Africa, Western Africa. Replaces the
  `<verify from UN source>` placeholder.

### Fixed

- `tools/enrich_field.py` treats `subregion` and
  `intermediate_region` as scalars. The prior version wrote lists
  where the schema requires strings, and printed scalar values
  character-by-character in `--list-all`.
- The `--dry-run` and batch summaries print the value that was
  actually written, not the input list. No-op updates no longer
  emit a spurious `(was: ...)` line.

### Not in this release

- Neither `subregion` nor `intermediate_region` is added to the
  `check-fields` CI gate. AQ, TW, and the three exceptionals have
  null `subregion` by design; 147 active entries have null
  `intermediate_region` by design.

## [1.5.0] — 2026-09-23


Fixture support and documentation for `intermediate_region`; version
bump.

### Added

- `tools/gen_consistency_fixture.py` emits `intermediate_region` in
  lookup cases. Wrapper suites assert agreement where the fixture
  exercises the field.
- `docs/ENRICHMENT.md` gains an `intermediate_region` section.
- `docs/decisions/v1.5.0-scope.md` records the reconnaissance result:
  `intermediate_region` was already fully populated from the v1.0.0
  UN M49 import.

### Changed

- Version bump to 1.5.0 across the eight version sites.

### Not in this release

- `tools/enrich_field.py` does not support `--field subregion` or
  `--field intermediate_region`. Both fields are populated from the
  initial M49 import and are not tool-managed. Tracked for a future
  release.
- `tools/m49_intermediate_region_snapshot.json` remains a stub.
  The field's data is validated by the schema pattern check, not by
  a snapshot cross-reference.

## [1.4.0] — 2026-09-23

Subregion on withdrawn entries; languages audit.

### Added

- `subregion` populated on 18 of the 25 withdrawn entries from the UN
  M49 classification. The remaining 7 spanned multiple subregions or
  were uninhabited; each carries a note explaining the null.
- `tools/m49_subregion_snapshot.json` — 22 UN M49 subregion names.
- `tools/audit_languages.py` — classifies each entry's languages list.
- `docs/decisions/languages-audit-2026-09.md` — audit of the
  `languages` field.

### Changed

- `tools/enrich_field.py` supports `subregion`. The field is a
  scalar; it is the first that applies to withdrawn entries.
  `find_active` now searches both arrays.
- `languages` corrected for `MT`, `IE`, `CY`, `PR` where the Factbook
  listed only the official language.
- `CONTRIBUTING.md` gains a patch-script rule and a tag-after-CI
  rule, both lessons from v1.3.0.

### Fixed

- The Rust test's `LookupField` struct declared `languages` and
  `borders` but never read them; clippy with `-D warnings` failed the
  v1.3.0 tag. Assertions added.

## [1.3.0] — 2026-09-23

Populate `languages` and `borders`; tighten the ITU snapshot.

### Added

- `languages` populated for all 249 officially-assigned entries.
  ISO 639-3 codes sourced from the CIA World Factbook.
- `borders` populated for all 249 officially-assigned entries.
  Sourced from the CIA World Factbook `Land boundaries` section.
- `tools/iso639_3_snapshot.json` — ISO 639-3 language codes.
- `docs/decisions/languages-borders-sources.md` — ADR expanding the
  first-party source rule to include government statistical
  services.

### Changed

- `tools/itu_calling_code_snapshot.json` reduced from 294 to 204
  codes. The extras were valid ITU assignments that do not map to
  an ISO 3166-1 entry.
- `tools/enrich_field.py` supports `languages` and `borders`.
- `tools/validate.py` business layer enforces border symmetry.
- The `check-fields` CI job now runs six blocking checks.

### Deferred

- `subregion` on withdrawn entries. Seven of the 25 withdrawn codes
  span multiple UN M49 subregions or are uninhabited; the field would
  carry `null` for those. Deferred to v1.4.0.

## [1.2.0] — 2026-09-23

Populate four data fields for every officially-assigned ISO 3166-1
entry.

### Added

- `official_name` populated for all 249 officially-assigned entries.
  Sourced per-entry from the ISO 3166-1 Online Browsing Platform.
- `currency_codes` populated for all 249 entries. Sourced from ISO
  3166-1 OBP country pages, cross-checked against ISO 4217.
- `calling_codes` populated for all 249 entries. Sourced from ITU-T
  E.164.
- `tlds` populated for all 249 entries. Sourced from the IANA ccTLD
  registry.
- `tools/enrich_field.py` — unified enrichment for the three list
  fields. `--field` selector; single-entry and TSV batch modes;
  `--check` gate.
- `tools/iana_tld_snapshot.json` — IANA ccTLDs.
- `tools/itu_calling_code_snapshot.json` — ITU-T E.164 codes.
- `docs/ENRICHMENT.md` — per-field source and edge-case reference.

### Changed

- `tools/validate.py` cross-reference layer now checks `tlds` against
  the IANA snapshot and `calling_codes` against the ITU snapshot.
- The `check-official-name` CI job becomes `check-fields`, running
  four blocking `--check` invocations.
- `tests/cross_language_consistency.json` now carries `lookup_fields`
  cases covering the new fields, including the `.uk` exception for GB
  and the dual-currency case for PA. All four wrapper test suites
  assert agreement.

### Fixed

- The `check-official-name` gate added in v1.0.1 is now enforced
  against complete data; the `continue-on-error: true` advisory is
  removed.

## [1.1.0] — 2026-09-23

Complete the ISO 3166-3 withdrawn set and add the tooling around it.

### Added

- `tools/enrich_withdrawn.py` — add or update withdrawn entries,
  parallel to `enrich_official_name.py`. Enforces status, date, and
  successor consistency; records the source URL in `note`.
- `iso3166 successors CODE` — follow `replaced_by` transitively to
  terminal successors.
- `iso3166 predecessors CODE` — the inverse query, computed from the
  data.
- `iso3166 list --withdrawn-since DATE --withdrawn-before DATE` —
  date filters over the withdrawn set.
- `docs/WITHDRAWN.md` — generated table of every withdrawn code and
  its successor chain.
- `tools/gen_withdrawn_doc.py` — generator with `--check`.

### Changed

- The `withdrawn` array is now complete: 25 entries, one for every
  code ISO 3166-3:2013 lists.
- `tests/cross_language_consistency.json` now carries withdrawn-lookup
  cases. All four wrapper test suites assert agreement on them.

### Fixed

- `tools/validate.py` now rejects a cyclical `replaced_by` graph and
  a `withdrawal_date` in the future.
- `iso3166 successors --raw` and `iso3166 predecessors --raw` accept
  the flag without a field name.

## [1.0.1] — 2026-09-22

Data completion and one behavioral change to the validator.

### Added

- `official_name` populated for all 249 officially-assigned ISO 3166-1
  entries. Sourced per-entry from the ISO 3166-1 Online Browsing
  Platform; each entry's `note` field records the source URL.
- `tools/enrich_official_name.py` — entry tool and completeness check.
  `--check` fails if any officially-assigned entry is missing an
  official name.

### Changed

- `tools/validate.py`: the ISO 4217 snapshot check in the
  cross-reference layer is now blocking. A missing
  `tools/iso4217_snapshot.json` produces a FAIL rather than a WARN.
  A new `--allow-missing-snapshot` flag restores the previous
  behavior for forks and downstream repositories. Recorded in
  decision D5.

### Fixed

- `wrappers/rust/Cargo.lock` records the crate at its actual version.

## [1.0.0] — 2026-09-22

Foundation. Registry data, schema, validator, exports, CLI, four
language wrappers, and CI.

### Added

- `iso3166.json` — 252 active entries (249 officially-assigned,
  1 user-assigned, 2 exceptionally-reserved) and 15 withdrawn entries
  from ISO 3166-3.
- `schema.json` — JSON Schema draft-07 contract.
- `VERSION`, `CHANGELOG.md`, `LICENSE`, `README.md`.
- `docs/PROVENANCE.md` — sources, refresh cadence, audit procedure,
  known gaps, discrepancy log.
- `docs/LAYERS.md` — RAW / CURATED / AGGREGATED model.
- `docs/decisions/v1.0.0-decisions.md` — D1–D8.
- `docs/decisions/withdrawn-codes.md` — ADR for ISO 3166-3 successors.
- `tools/build_initial_data.py` — one-shot importer (archival).
- `tools/initial_exceptions.json` — hand-maintained overrides.
- `tools/parse_source.py` — frozen ground-truth code sets, with
  `--audit`, `--verify`, and `--bootstrap` modes.
- `tools/validate.py` — six-layer validator.
- `tools/export_sql.py` — four SQL dialects.
- `tools/export_csv.py` — four delimited variants.
- `tools/export_parquet.py` — typed Parquet.
- `tools/sync_wrappers.py` — bundled JSON sync.
- `tools/gen_consistency_fixture.py` — cross-language fixture generator.
- `tools/check_version_consistency.py` — five-way version check.
- `tools/iso3166_cli.py` — CLI with eight subcommands, five output modes.
- `tools/check_cross_language.sh` — four-wrapper agreement check.
- `bin/iso3166` — shell wrapper.
- `tests/cross_language_consistency.json` — shared wrapper contract.
- `wrappers/python/` — Python wrapper + `iso3166` console script.
- `wrappers/javascript/` — JavaScript wrapper.
- `wrappers/go/` — Go wrapper.
- `wrappers/rust/` — Rust wrapper.
- Nine distribution artifacts at the repo root: four SQL files, four
  CSV/TSV files, one Parquet file.
- `.github/workflows/validate.yml` — 14 CI jobs.

### Notes

- The initial import was generated from the UN M49 overview export
  cross-checked against ISO 3166-1:2020. UN M49 omits `TW`; it is
  supplied via the exceptions file. Recorded in `docs/PROVENANCE.md`.
- `AI` and `SK` appear in both the active and withdrawn arrays because
  ISO reassigned them. Documented in
  `docs/decisions/withdrawn-codes.md` and in `parse_source.py`.

[Unreleased]: https://github.com/slimissa/iso3166/compare/v1.12.2...HEAD
[1.12.2]: https://github.com/slimissa/iso3166/releases/tag/v1.12.2
[1.12.1]: https://github.com/slimissa/iso3166/releases/tag/v1.12.1
[1.12.0]: https://github.com/slimissa/iso3166/releases/tag/v1.12.0
[1.11.1]: https://github.com/slimissa/iso3166/releases/tag/v1.11.1
[1.11.0]: https://github.com/slimissa/iso3166/releases/tag/v1.11.0
[1.10.2]: https://github.com/slimissa/iso3166/releases/tag/v1.10.2
[1.10.1]: https://github.com/slimissa/iso3166/releases/tag/v1.10.1
[1.10.0]: https://github.com/slimissa/iso3166/releases/tag/v1.10.0
[1.9.3]: https://github.com/slimissa/iso3166/releases/tag/v1.9.3
[1.9.2]: https://github.com/slimissa/iso3166/releases/tag/v1.9.2
[1.9.1]: https://github.com/slimissa/iso3166/releases/tag/v1.9.1
[1.9.0]: https://github.com/slimissa/iso3166/releases/tag/v1.9.0
[1.8.3]: https://github.com/slimissa/iso3166/releases/tag/v1.8.3
[1.8.2]: https://github.com/slimissa/iso3166/releases/tag/v1.8.2
[1.8.1]: https://github.com/slimissa/iso3166/releases/tag/v1.8.1
[1.8.0]: https://github.com/slimissa/iso3166/releases/tag/v1.8.0
[1.7.4]: https://github.com/slimissa/iso3166/releases/tag/v1.7.4
[1.7.3]: https://github.com/slimissa/iso3166/releases/tag/v1.7.3
[1.7.2]: https://github.com/slimissa/iso3166/releases/tag/v1.7.2
[1.7.1]: https://github.com/slimissa/iso3166/releases/tag/v1.7.1
[1.7.0]: https://github.com/slimissa/iso3166/releases/tag/v1.7.0
[1.6.9]: https://github.com/slimissa/iso3166/releases/tag/v1.6.9
[1.6.8]: https://github.com/slimissa/iso3166/releases/tag/v1.6.8
[1.6.7]: https://github.com/slimissa/iso3166/releases/tag/v1.6.7
[1.6.6]: https://github.com/slimissa/iso3166/releases/tag/v1.6.6
[1.6.5]: https://github.com/slimissa/iso3166/releases/tag/v1.6.5
[1.6.4]: https://github.com/slimissa/iso3166/releases/tag/v1.6.4
[1.6.3]: https://github.com/slimissa/iso3166/releases/tag/v1.6.3
[1.6.2]: https://github.com/slimissa/iso3166/releases/tag/v1.6.2
[1.6.1]: https://github.com/slimissa/iso3166/releases/tag/v1.6.1
[1.6.0]: https://github.com/slimissa/iso3166/releases/tag/v1.6.0
[1.5.4]: https://github.com/slimissa/iso3166/releases/tag/v1.5.4
[1.5.3]: https://github.com/slimissa/iso3166/releases/tag/v1.5.3
[1.5.2]: https://github.com/slimissa/iso3166/releases/tag/v1.5.2
[1.5.1]: https://github.com/slimissa/iso3166/releases/tag/v1.5.1
[1.5.0]: https://github.com/slimissa/iso3166/releases/tag/v1.5.0
[1.4.0]: https://github.com/slimissa/iso3166/releases/tag/v1.4.0
[1.3.0]: https://github.com/slimissa/iso3166/releases/tag/v1.3.0
[1.2.0]: https://github.com/slimissa/iso3166/releases/tag/v1.2.0
[1.1.0]: https://github.com/slimissa/iso3166/releases/tag/v1.1.0
[1.0.1]: https://github.com/slimissa/iso3166/releases/tag/v1.0.1
[1.0.0]: https://github.com/slimissa/iso3166/releases/tag/v1.0.0
