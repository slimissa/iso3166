# Withdrawal date: the printed date of the ISO document that deletes the code

Status: **accepted**
Date: 2026-12-14
Supersedes: the `withdrawal_date` line of [`v1.0.0-decisions.md`](./v1.0.0-decisions.md) ("ISO 3166-3 date")
Complements: Decision 3 of [`withdrawn-alpha4.md`](./withdrawn-alpha4.md) (a withdrawn entry may have a null date)
Superseded by: none

## Context

`introduced` has a rule since v1.14.2
([`introduced-evidence.md`](./introduced-evidence.md)): it is the printed
issue date of the ISO document that adds the code, and a decision date is
kept as `decided` and never adopted. `withdrawal_date` has no such rule. The
v1.0.0 decision calls it the "ISO 3166-3 date", but ISO 3166-3 prints a
validity period by year, not a date, so most values came from UN M49, which
dates the event (an independence, a merger), and a few from ISO's Online
Browsing Platform. Five are null (Decision 3 of `withdrawn-alpha4.md`).

The two fields describe one moment, the day a code stops and its successor
starts, from two different kinds of source. Where a newsletter changes a
code, it deletes the old alpha-2 and adds the new one on the same sheet, but
the registry dated the deletion by the event and the addition by the sheet.
`is_active_on` then reports a gap, or an overlap, that no ISO document
shows:

| Withdrawn → successor | `withdrawal_date` (before) | Successor `introduced` | Result |
|-----------------------|----------------------------|------------------------|--------|
| `HV` → `BF` | 1984-08-04 (M49) | 1984-11-30 (Newsletter No. 26) | 118 days with neither active |
| `ZR` → `CD` | 1997-05-17 (M49) | 1997-07-14 (Newsletter IV-2) | 58 days with neither active |
| `BU` → `MM` | 1989-12-05 (M49) | 1989-12-15 (Newsletter III-1) | 10 days with neither active |
| `PC` → `FM`, `MH`, `MP`, `PW` | 1986-11-03 (M49) | 1986-07-14 (Newsletters No. 32 to 35) | 112 days with both active |

The same sheet dates both ends of `HV`, `ZR` and `BU`.

## Decision

1. **`withdrawal_date` is the printed issue date of the ISO document that
   deletes the code**: an ISO 3166 newsletter, an ISO 3166-1 newsletter, an
   ISO 3166-3 Info-Service, or an OBP change-history entry "Delete entry"
   (or one that says the same). A document that changes the alpha-2 deletes
   the old code.
2. **A decision date is recorded, never adopted.** When a sheet prints a
   "Date" line and a distinct "issued" or "published" line (the 1986 sheets:
   "Date 1986-05-05", "issued 1986-07-14"), the issue date is the value and
   the "Date" is recorded as `decided`. A sheet with one date is dated by it,
   as for `introduced`.
3. **An event date is recorded, never adopted.** The date of an
   independence, a merger or a renaming (the M49 values) is recorded as
   `event` in the ledger.
4. **A date that is not a full date sets nothing.** A month only (the ISO
   Bulletin of April 1980 for `GE` and `PZ`), a year only (ISO 3166/MA 201
   for `CT` and `NQ`; ISO 3166-3 Info-Service I-2's "1993/1997" for `FX`), or
   a digit that cannot be read on the page (`SU`, `YD`) changes no value.
5. **A row with no adoptable ISO date keeps its value or stays null.** The
   kept value is labelled by class in the ledger (`inference` for a date
   from M49 or another second-hand source, `lead_only` for a null), as the
   1974 list values are kept under `inference` for `introduced`.

## Ledger and check

[`tools/withdrawal_evidence.json`](../../tools/withdrawal_evidence.json) has
one row per withdrawn entry, keyed by `alpha_4`: the value (`current`), the
date the document gives (`candidate`), the `class` (`iso_primary`,
`inference`, `lead_only`), the `document` (number, printed date, title, file
name, sha256, locator), `decided`, `event`, the `verdict` (`adopted`,
`unconfirmed`, `conflict`) and a one-line `reading` of what the page shows.
ISO documents are not committed; they are cited by number, printed date,
file name and sha256, as in [`docs/withdrawn-completeness.md`](../withdrawn-completeness.md).

`tools/check_withdrawal_evidence.py` checks it in CI and in the release
gate: one row per withdrawn entry; `adopted` only with `iso_primary` and a
document hash; every value equal to `iso3166.json`; and the succession
invariant: when a withdrawn row and a `replaced_by` successor are dated by
the same ISO document, `withdrawal_date` equals the successor's
`introduced`.

## How a value changes

Only through `tools/build_withdrawal_dates.py --apply`, and only for an
`iso_primary` row with verdict `adopted`. The builder writes the document's
date into `iso3166.json` and adds a line "withdrawal_date before v1.15.0:
<old value>" to the entry's `note`, the convention v1.14.0 used for the
values it corrected; the old value is also the row's `event`.

## Consequences

- A newsletter that both deletes a code and adds its successor gives
  `is_active_on` one boundary: the old code is active through the date and
  the successor from it.
- Gaps and overlaps remain where the two ends rest on different documents
  or one end has no ISO date. `docs/withdrawn-completeness.md` lists them,
  generated from the tree.
- `withdrawal_date` is a publication date, as `introduced` is. A consumer
  that needs the event date reads the ledger's `event`.

## Amendment (2026-12-22): the OBP change history corroborates, it never dates

The ISO 3166 Maintenance Agency Secretariat wrote on 2026-12-15 that the
Online Browsing Platform is the authoritative source for the maintained code
data, but does not necessarily give the original newsletter number and issue
date of a historical assignment or deletion: a code's change or validity date
there should not automatically be treated as the publication date of the
newsletter that recorded it. It also asked that the original newsletter or
edition remain the primary citation, and that no unverified newsletter number
or date be presented as confirmed by ISO.

From this date:

- **An OBP change-history entry never adopts a date.** It is kept as a
  corroborating document (`more_docs`) of a row whose `doc` is the newsletter
  or edition. Point 1 above no longer admits an OBP "Delete entry" as the deleting document. No adopted `withdrawal_date` rests on one: the 14 adopted rows of `tools/withdrawal_evidence.json` all cite a newsletter (checked 2026-12-22).
- **Correspondence with ISO never adopts a date** (an e-mail of the
  Maintenance Agency, Customer Care or an ISO member body). The registry cites
  such a reply only for what it explains about procedure, by its date and the
  sender's role, never as a confirmation of a number or a date.
