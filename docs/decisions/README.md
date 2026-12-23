# Decision index

One row per file in this directory: 11 decisions, 3 records and 1 draft.
A **decision** chooses something and binds later work. A **record** writes
down what was found or where the tree has moved, and decides nothing new. A
**draft** is text prepared for somewhere else and not yet used.

The files' own headers are not uniform (some have no `Status:` line, some no
date), and they are not edited here. **Status** is copied from the file's
header, or "none stated". **Date** is the first full date in the file's
header (its title or its `Status:`, `Date:` or `Accepted` line), marked
*stated*; a file whose header states none gets the date of the commit that
added it, marked *first commit*. `tests/test_decision_index.py` checks the
list, the titles, the kinds and the dates.

| File | Title | Kind | Status | Date | Date from | What it decides |
|------|-------|------|--------|------|-----------|-----------------|
| [`club-memberships.md`](./club-memberships.md) | ADR: Club memberships (EU, EEA, eurozone, customs union) | decision | accepted and implemented | 2026-10-30 | first commit | The four club arrays (`eu_membership`, `eea_membership`, `eurozone_membership`, `customs_union`) are dated ranges from Wikipedia snapshots, an explicit exception to the first-party rule |
| [`cross-registry-edges.md`](./cross-registry-edges.md) | ADR: Cross-registry edges, state on 2026-11-04 | record | accepted | 2026-11-04 | stated | What each sibling registry vendors and joins as found on 2026-11-04, and the open request on the currency of `GS` |
| [`gs-issue-draft.md`](./gs-issue-draft.md) | Draft: the currency of `GS` (FKP or GBP) | draft | not filed | 2026-11-22 | first commit | Nothing: the text of an issue not yet filed; the decision record is `cross-registry-edges.md` |
| [`input-contract.md`](./input-contract.md) | Input contract | decision | accepted | 2026-10-21 | stated | One behaviour in all four wrappers for empty strings, the numeric sentinel `"000"` and withdrawn entries |
| [`introduced-evidence.md`](./introduced-evidence.md) | Introduced evidence: which documents may date a code | decision | accepted | 2026-11-25 | stated | Only an ISO document (`iso_primary`, `adopted`) may set `introduced`; the four evidence classes and the per-code ledger |
| [`introduced-field.md`](./introduced-field.md) | Introduced field | decision | accepted | 2026-10-28 | stated | The `introduced` field: the date ISO 3166-1 added the code, its sources and the quarantine that refuses an indefensible date |
| [`languages-audit-2026-09.md`](./languages-audit-2026-09.md) | Languages audit — 2026-09 | record | none stated | 2026-09-23 | first commit | Classifies every entry's `languages` list, names UIS as the second source and records the four corrections (`CY`, `IE`, `MT`, `PR`) |
| [`languages-borders-sources.md`](./languages-borders-sources.md) | Languages and borders: source selection | decision | accepted | 2026-09-23 | stated | `languages` and `borders` come from the CIA World Factbook; first-party means a standards body or a government statistical service |
| [`v1.0.0-decisions.md`](./v1.0.0-decisions.md) | v1.0.0 — Locked Decisions | decision | locked | 2026-09-22 | stated | The eight founding decisions D1–D8: repository, coverage, data model, array split, snapshots, tooling, versioning, scope |
| [`v1.5.0-scope.md`](./v1.5.0-scope.md) | v1.5.0 scope | decision | locked | 2026-09-23 | stated | What v1.5.0 does and defers after a reconnaissance of the remaining fields |
| [`v1.9.2-amendments.md`](./v1.9.2-amendments.md) | v1.9.2 — Amendments to the v1.0.0 decisions | record | none stated | 2026-10-25 | first commit | Where the tree no longer matches D2, D3, D5 and D7 of v1.0.0; no decision changes |
| [`v1.9.3-version-policy.md`](./v1.9.3-version-policy.md) | v1.9.3 — Version strings in PROVENANCE.md and CONTRIBUTING.md | decision | accepted | 2026-10-26 | first commit | The version strings in `docs/PROVENANCE.md` and `CONTRIBUTING.md` change per minor release |
| [`withdrawal-date.md`](./withdrawal-date.md) | Withdrawal date: the printed date of the ISO document that deletes the code | decision | accepted | 2026-12-14 | stated | `withdrawal_date` is the printed issue date of the ISO document that deletes the code; decision and event dates are recorded, never adopted; supersedes the v1.0.0 line, complements Decision 3 of `withdrawn-alpha4.md` |
| [`withdrawn-alpha4.md`](./withdrawn-alpha4.md) | Withdrawn entries: ISO 3166-3 alpha-4 and ISO's reservation of the alpha-2 | decision | accepted | 2026-11-26 | stated | Withdrawn entries carry their ISO 3166-3 alpha-4 and whether ISO still reserves the alpha-2; `CSHH` is deferred to the next major version |
| [`withdrawn-codes.md`](./withdrawn-codes.md) | Withdrawn codes and successors | decision | accepted | 2026-09-22 | stated | Withdrawn codes live in their own array, and `replaced_by` may point to any code, active or withdrawn |
