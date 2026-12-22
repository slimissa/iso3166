# Introduced evidence: which documents may date a code

Status: **accepted**
Date: 2026-11-25
Supersedes: none
Amends: [`introduced-field.md`](./introduced-field.md) (its "Source (the exception)" section)
Superseded by: none

## Context

`introduced` is the date ISO 3166-1 added a code. Until now every value came
from two inputs that are not ISO documents: a maintainer-supplied list of
1974 codes (`LIST_1974` in `tools/build_introduced_snapshot.py`) and the
Wikipedia "Changes" table (`tools/wikipedia_dates.json`). Neither cites the
page of an ISO document for the code it dates. The registry could not say,
per code, why a value is what it is.

[`introduced-field.md`](./introduced-field.md) also says that the ISO Online
Browsing Platform (OBP) "does not publish assignment dates on per-country
pages". That is true for codes assigned before the OBP kept a history, and
false for later ones: the OBP page of SS has a "Change history of country
code" table whose oldest entry is "2011-08-09 Assign code elements". The
maintainer's harvest of 249 OBP pages (2026-10-20/21) shows six such
assignment entries; the oldest entry on any page is 2007-09-21.

## Decision

A ledger, [`tools/introduced_evidence.json`](../../tools/introduced_evidence.json),
holds one row per key of `tools/introduced_snapshot.json` (active and
withdrawn, 277 rows since v1.14.0). Each row says what the registry holds (`current`),
what a source proposes (`candidate`), what kind of source it is (`class`),
which document and where in it (`doc`, `quote_ref`), the verdict, and the
reason. `tools/check_introduced_evidence.py` checks it, in CI and in the
release gate.

### The four classes

| Class | What it is | Can it set a value? |
|-------|-----------|---------------------|
| `iso_primary` | An ISO or ISO 3166/MA document: an ISO 3166 newsletter, an ISO 3166 edition or amendment, the ISO 3166-3 list, or an OBP code page with its change history. An Internet Archive capture of a file that iso.org itself hosted counts as that document, cited by both URLs. | Yes, and it is the only class that can |
| `ma_member` | A body that is a member of the ISO 3166/MA quoting ISO, for example UNECE Recommendation No. 3. | No, not alone. It can corroborate an `iso_primary` row |
| `lead_only` | A pointer to a document: Wikipedia, FreeBSD `share/misc/iso3166`, statoids, iso3166-updates, a library catalogue. A row with no candidate at all is also `lead_only`: no reading exists. | No. It says where to look |
| `inference` | A conclusion, not a reading: the 1974 list, "in no newsletter, so in the 1974 edition", or "a successor state cannot be a 1974 code". | No. It is recorded so nothing hides behind it |

### Why only `iso_primary` can set a value

`introduced` claims a fact about ISO 3166-1: the day ISO added the code.
Only ISO's own documents can witness that day. The others repeat ISO
(`ma_member`), retell it (`lead_only`) or reason about it (`inference`).
Each can be right, and each has been wrong in a way that cannot be seen
from the outside: the Wikipedia table mixes newsletters that added a code
with ones that changed it, and the 1974 list held codes that the tree
itself proves are later successors (BJ, DJ, KI, MM, VU, ZW). A rule that
lets a second-hand source set a date as long as nothing contradicts it
keeps such errors indefinitely. A rule that only the primary document sets a
date makes every value traceable to a page.

An `ma_member` document is closer to ISO than a lead, but it quotes an
edition, and its own date is not the assignment date. It can raise
confidence in an `iso_primary` row; it cannot stand in for one.

### Rules the check enforces

1. One row per snapshot key, sorted; fixed keys; closed vocabularies for
   `class` and `verdict`.
2. `current` equals the snapshot.
3. `adopted` only with `iso_primary`, and only with a `doc` that has a
   title, at least one URL, a locator (page, clause, entry) and the sha256
   of the bytes read. The documents themselves are not committed.
4. Every `adopted` candidate equals the entry's `introduced` in
   `iso3166.json`.
5. A `conflict` row has a candidate that differs from `current`.

### How a value changes

Only through `tools/build_introduced_snapshot.py`, and only for a row that
is `iso_primary` and `adopted`. Every other row keeps its value and states
its true provenance: the 1974 dates are `inference`, reason "maintainer
list; ISO 3166:1974 text not yet obtained".

A primary date that contradicts the current value is a `conflict` row. It is
adopted only if the document is unambiguous about that code. Two primary
documents that disagree are a `conflict` with both cited, and nothing is
adopted.

### Publication date, not decision date (2026-11-30)

`introduced` is the publication date: the issue date a newsletter prints, or
the date it labels "issued" when it prints two (the 1986 sheets carry "Date
1986-05-05" and "issued 1986-07-14"; a sheet with one date is dated by it).
When an ISO document gives an earlier decision or release date, the ledger
keeps it as `decided` on that document and never adopts it, and
`is_active_on` answers `false` between the two dates. The example is the 1992
group: the ISO 3166/MA User Memo of 1993-03-19 says the Maintenance Agency
"confirmed and released for public use" AM, AZ, GE, KG, KZ, MD, RU, TJ, TM and
UZ at its meeting of 1992-03-24, and the newsletters that add them are dated
1992-06-15 (GE 1992-08-28), so these codes are `introduced` on the newsletter
date and the memo's date is recorded beside it. The same holds for any other
memo or notice that gives a decision date: it is recorded, never adopted. A
corrected re-issue of a sheet (No. 33 Rev., No. 34 Rev. 2) is a
re-publication and dates nothing. Two documents that give different
publication dates for one code remain a `conflict`, as above.

### OBP change history

Only an entry that assigns the code dates it ("Assign code elements", "Add
new entry"). "Addition of code to align ISO 3166-1 and ISO 3166-2"
(2011-12-13) is housekeeping and never an assignment date. An entry whose
meaning is unclear is treated as not an assignment.

### No reconstruction by elimination

"The code is in no newsletter, so it was in the 1974 edition" is an
inference. The editions of 1981, 1988, 1993 and 1997 consolidated changes
too, so absence from the newsletters does not place a code in 1974. Such a
conclusion is recorded as `inference` and never adopted.

## Consequences

- The Wikipedia exception in [`PROVENANCE.md`](../PROVENANCE.md) narrows to
  the rows still `lead_only` or `inference`, with counts.
- A value that has only a lead or an inference behind it stays, and says so.
  The registry does not null 161 dates because their source is weak; it
  labels them.
- The 1974–2009 evidence must come from ISO 3166 newsletters and editions.
  The OBP change history starts in 2007.

## Alternatives considered

- Null every value without an `iso_primary` row: rejected for now. It would
  turn every labelled value without a primary row into an unknown and change
  `is_active_on` answers, with no new evidence behind the change.
- Accept `ma_member` alone: rejected. A quoting body's date is not the
  assignment date.
- Commit the ISO documents: rejected. They are ISO's copyrighted documents,
  and a sha256 with the URLs makes the reading checkable without a copy.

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
  or edition. The six rows adopted from it until now (`BL`, `MF`, `BQ`, `CW`, `SX`, `SS`) now cite ISO 3166-1 Newsletters VI-1 (2007-09-21), VI-8 (2010-12-15) and VI-10 (2011-08-09), read on the page images; every date is unchanged (v1.15.3). The sections "OBP change history" above and the `iso_primary` row of the class table are read with this amendment.
- **Correspondence with ISO never adopts a date** (an e-mail of the
  Maintenance Agency, Customer Care or an ISO member body). The registry cites
  such a reply only for what it explains about procedure, by its date and the
  sender's role, never as a confirmation of a number or a date.
- The questions sent to the Maintenance Agency on 2026-12-15 (AI, TF, DJ, BJ,
  VU, ZW, KG, III-39, YD, SU and seven old deletions) stay open: its answer
  declines to confirm any of them without the original records.
