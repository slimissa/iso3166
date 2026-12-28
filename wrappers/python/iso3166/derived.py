"""
iso3166.derived — derived queries answered from the registry tree.

v1.10.0 — design in docs/QUERIES.md (rationale in
docs/QUERIES-DECISIONS.md). That document is the contract: every
signature, edge case and worked example below is taken from it, and
each docstring names its section.

Twelve methods (the nine queries of docs/QUERIES.md; the EU
predicates and the succession pair count once each as a family),
mixed into CountryRegistry:

    is_eu, is_eea, is_eurozone            current status (v1.12.0: exact,
                                          read from the membership arrays;
                                          see iso3166.clubs for *_at)
    region_tree, region_countries         exact
    borders_transitively                  exact
    succession_path, successors,
    predecessors                          exact
    calling_code_for                      exact (country-level only)
    currency_at                           bounded by lifetime (v1.11.1)
    is_active_on                          tri-state (v1.11.0)

Conventions
-----------
* Codes are case-insensitive alpha-2 strings. An unknown code is not an
  error: bool queries return False, list queries return [], optional
  queries return None.
* An entry is resolved active-first. AI and SK exist twice (one active,
  one withdrawn); every field lookup uses the active entry. The
  succession graph is built from withdrawn entries only, so
  successors("SK") follows Sikkim's replaced_by (IN) even though SK is
  also active Slovakia. Callers who need to tell them apart use
  with_alpha2().
* Returned lists are fresh copies; mutating them cannot affect the
  registry.

docs/QUERIES.md was written from the tree, and its worked examples index
equals the derived_queries cases in tests/cross_language_consistency.json.
"""
from __future__ import annotations

import re
from collections import deque
from datetime import date as _date
from typing import Optional

from ._dates import require_date as _require_date
from ._dates import valid_date as _valid_date

__all__ = ["DerivedQueries", "KNOWN_EU_MEMBERS", "EEA_NON_EU"]


# Deprecated since v1.12.0 and no longer consulted: is_eu, is_eea and
# is_eurozone now read the date-scoped membership arrays in iso3166.json.
# KNOWN_EU_MEMBERS is the 27 EU member states at v1.9.3. Both names are
# kept only so that ``from iso3166.derived import KNOWN_EU_MEMBERS`` keeps
# importing. They are a frozen snapshot and will not be updated.
KNOWN_EU_MEMBERS = frozenset({
    "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR",
    "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK",
    "SI", "ES", "SE",
})

# EEA members that are not EU members (same status as KNOWN_EU_MEMBERS).
EEA_NON_EU = frozenset({"IS", "LI", "NO"})

_PHONE_JUNK = " -().+"


def _norm(code) -> str:
    return code.strip().upper() if isinstance(code, str) else ""




class DerivedQueries:
    """Mixin: derived queries on top of the CountryRegistry indexes.

    Requires the host class to provide ``_active``, ``_withdrawn`` and
    ``_by_alpha2`` (all set by CountryRegistry.__init__).
    """

    # ------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------

    def _entry(self, code):
        """Active entry if there is one, else the withdrawn entry."""
        c = _norm(code)
        if not c:
            return None
        e = self._by_alpha2.get(c)
        if e is not None:
            return e
        for w in self._withdrawn:
            if w.alpha_2 == c:
                return w
        return None

    def _succession_edges(self) -> dict:
        """code -> list of replaced_by codes, from withdrawn entries."""
        cached = getattr(self, "_dq_edges", None)
        if cached is None:
            cached = {}
            for w in self._withdrawn:
                if w.replaced_by:
                    cached[w.alpha_2] = list(w.replaced_by)
            self._dq_edges = cached
        return cached

    def _reverse_edges(self) -> dict:
        cached = getattr(self, "_dq_rev", None)
        if cached is None:
            cached = {}
            for src, dsts in self._succession_edges().items():
                for d in dsts:
                    cached.setdefault(d, []).append(src)
            self._dq_rev = cached
        return cached

    def _closure(self, start: str, edges: dict) -> list:
        # A code with an active entry ends a walk (v1.14.0): a replaced_by
        # that names it means the active entry, so the walk does not go on
        # through a withdrawn entry that reuses the code (AN -> BQ is
        # Bonaire, not British Antarctic Territory). Only the start code is
        # expanded whatever it is, as successors("AI") has always been DJ.
        seen = set()
        stack = [start]
        while stack:
            cur = stack.pop()
            for nxt in edges.get(cur, ()):
                if nxt not in seen and nxt != start:
                    seen.add(nxt)
                    if nxt not in self._by_alpha2:
                        stack.append(nxt)
        return sorted(seen)

    # ------------------------------------------------------------
    # Query 1 — is_eu / is_eea / is_eurozone (current status)
    # ------------------------------------------------------------

    def is_eu(self, code: str) -> bool:
        """is_eu(code: str) -> bool   [current status]

        True if ``code`` is an EU member state today: its
        ``eu_membership`` array has a range whose ``to`` is null.
        Unlike v1.10.0 to v1.11.1 this reads the registry data, not a
        hardcoded list, and it follows ``eu_membership`` when a state
        joins or leaves.

        See is_eu_member_at for date-scoped membership. (The v1.10.0
        approximation is retired; this method is a current-status alias.)

        >>> CountryRegistry().is_eu("DE")
        True
        >>> CountryRegistry().is_eu("GB")   # left the EU in 2020
        False
        >>> CountryRegistry().is_eu("CH")   # European, not a member
        False
        >>> CountryRegistry().is_eu("XK")   # no region in the tree
        False

        See docs/QUERIES.md, "Query 1".
        """
        return self._club_now("eu_membership", code)

    def is_eea(self, code: str) -> bool:
        """is_eea(code: str) -> bool   [current status]

        True if ``code`` is a party to the EEA Agreement today (its
        ``eea_membership`` array has an open-ended range): the 27 EU
        members plus IS, LI and NO. See is_eea_member_at for
        date-scoped membership.

        >>> CountryRegistry().is_eea("NO")
        True
        >>> CountryRegistry().is_eea("CH")  # EFTA, but not in the EEA
        False

        See docs/QUERIES.md, "Query 1".
        """
        return self._club_now("eea_membership", code)

    def is_eurozone(self, code: str) -> bool:
        """is_eurozone(code: str) -> bool   [current status]

        True if ``code`` is in the eurozone today (its
        ``eurozone_membership`` array has an open-ended range). Entries
        that use the euro without being members (AD, MC, SM, VA, ME, XK)
        and the French and Finnish overseas codes (GF, GP, MQ, RE, YT,
        AX, ...) return False. See is_eurozone_member_at for
        date-scoped membership.

        >>> CountryRegistry().is_eurozone("DE")
        True
        >>> CountryRegistry().is_eurozone("AD")   # uses EUR, not a member
        False
        >>> CountryRegistry().is_eurozone("GB")   # GBP
        False

        See docs/QUERIES.md, "Query 1".
        """
        return self._club_now("eurozone_membership", code)

    # ------------------------------------------------------------
    # Query 2 — region_tree
    # ------------------------------------------------------------

    def region_tree(self, code: str) -> list:
        """region_tree(code: str) -> list[str]

        ``[region, subregion, intermediate_region]`` with null entries
        removed. Unknown code -> []. A withdrawn entry that has only a
        subregion (YU) returns just that subregion, because null levels
        are dropped, not padded.

        >>> reg.region_tree("FR")
        ['Europe', 'Western Europe']
        >>> reg.region_tree("MX")
        ['Americas', 'Latin America and the Caribbean', 'Central America']
        >>> reg.region_tree("AQ")    # no region in the tree
        []
        >>> reg.region_tree("TW")    # no region in the tree either
        []

        See docs/QUERIES.md, "Query 2".
        """
        e = self._entry(code)
        if e is None:
            return []
        return [v for v in (e.region, e.subregion, e.intermediate_region) if v]

    # ------------------------------------------------------------
    # Query 3 — borders_transitively
    # ------------------------------------------------------------

    def borders_transitively(self, code: str, max_hops: int = 2) -> list:
        """borders_transitively(code: str, max_hops: int = 2) -> list[str]

        Sorted alpha-2 codes reachable through ``borders`` in at most
        ``max_hops`` hops, excluding ``code`` itself. max_hops < 1 or an
        unknown code -> [].

        >>> reg.borders_transitively("US", 1)
        ['CA', 'MX']
        >>> reg.borders_transitively("DE", 1)
        ['AT', 'BE', 'CH', 'CZ', 'DK', 'FR', 'LU', 'NL', 'PL']
        >>> reg.borders_transitively("AQ", 2)
        []

        See docs/QUERIES.md, "Query 3".
        """
        start = _norm(code)
        if not start or max_hops < 1 or self._entry(start) is None:
            return []
        seen = {start}
        frontier = [start]
        for _ in range(max_hops):
            nxt = []
            for cur in frontier:
                e = self._by_alpha2.get(cur)
                for b in (e.borders or ()) if e else ():
                    if b not in seen:
                        seen.add(b)
                        nxt.append(b)
            if not nxt:
                break
            frontier = nxt
        seen.discard(start)
        return sorted(seen)

    # ------------------------------------------------------------
    # Queries 4 and 5 — succession
    # ------------------------------------------------------------

    def succession_path(self, from_code: str, to_code: str) -> Optional[list]:
        """succession_path(from_code: str, to_code: str) -> list[str] | None

        Shortest path through ``replaced_by`` edges, both endpoints
        included. Ties are broken by the order of ``replaced_by`` in the
        registry. None if there is no path or either code is unknown;
        a code to itself is ``[code]``.

        >>> reg.succession_path("YU", "RS")
        ['YU', 'CS', 'RS']
        >>> reg.succession_path("YU", "ME")
        ['YU', 'CS', 'ME']
        >>> reg.succession_path("US", "GB") is None
        True
        >>> reg.succession_path("SU", "RU") is None   # SU has no replaced_by
        True

        See docs/QUERIES.md, "Query 4".
        """
        a, b = _norm(from_code), _norm(to_code)
        if self._entry(a) is None or self._entry(b) is None:
            return None
        if a == b:
            return [a]
        edges = self._succession_edges()
        prev = {a: None}
        q = deque([a])
        while q:
            cur = q.popleft()
            for nxt in edges.get(cur, ()):
                if nxt in prev:
                    continue
                prev[nxt] = cur
                if nxt == b:
                    path = [b]
                    while prev[path[-1]] is not None:
                        path.append(prev[path[-1]])
                    return path[::-1]
                if nxt not in self._by_alpha2:   # an active code ends a walk
                    q.append(nxt)
        return None

    def successors(self, code: str) -> list:
        """successors(code: str) -> list[str]

        Returns all descendants: the transitive closure of ``replaced_by``
        starting at ``code``. Every code reachable by following
        ``replaced_by`` one or more times, intermediate codes that were
        themselves withdrawn included, excluding ``code``, sorted. The
        CLI ``successors`` subcommand returns the same set (in v1.9.x
        it returned terminal successors only).

        >>> reg.successors("YU")
        ['CS', 'ME', 'RS']
        >>> reg.successors("RS")
        []
        >>> reg.successors("US")
        []

        See docs/QUERIES.md, "Query 5".
        """
        c = _norm(code)
        return self._closure(c, self._succession_edges()) if c else []

    def predecessors(self, code: str) -> list:
        """predecessors(code: str) -> list[str]

        Returns all ancestors: the transitive closure of ``replaced_by`` read
        backwards. Every withdrawn code from which ``code`` can be
        reached by one or more ``replaced_by`` edges, excluding
        ``code``, sorted. The CLI ``predecessors`` subcommand returns
        the same set.

        >>> reg.predecessors("RS")
        ['CS', 'YU']
        >>> reg.predecessors("CS")
        ['YU']
        >>> reg.predecessors("YU")
        []

        See docs/QUERIES.md, "Query 5".
        """
        c = _norm(code)
        return self._closure(c, self._reverse_edges()) if c else []

    # ------------------------------------------------------------
    # Query 6 — calling_code_for
    # ------------------------------------------------------------

    def calling_code_for(self, number: str) -> list:
        """calling_code_for(number: str) -> list[str]

        Sorted alpha-2 codes of every active entry with a
        ``calling_codes`` value that is a prefix of the number's digits.
        ``+``, spaces, dashes, dots and parentheses are ignored; any
        other character, or no digits at all, -> [].

        Country level only. The tree stores "1", not area codes, so
        "+1 867 ..." (Canada) returns all 26 NANP entries, and +44
        returns GB, GG, IM and JE. The caller narrows the list.

        >>> reg.calling_code_for("+44 20 7946 0958")
        ['GB', 'GG', 'IM', 'JE']
        >>> reg.calling_code_for("+999 123")
        []
        >>> reg.calling_code_for("nonsense")
        []

        See docs/QUERIES.md, "Query 6".
        """
        if not isinstance(number, str):
            return []
        digits = "".join(ch for ch in number if ch not in _PHONE_JUNK)
        if not digits or not (digits.isascii() and digits.isdigit()):
            return []
        out = set()
        for e in self._active:
            for cc in e.calling_codes or ():
                if digits.startswith(cc):
                    out.add(e.alpha_2)
        return sorted(out)

    # ------------------------------------------------------------
    # Query 7 — currency_at (lifetime-bounded)
    # ------------------------------------------------------------

    def currency_at(self, code: str, date: str) -> Optional[list]:
        """Not historical: the current currency inside the lifetime (EUR excepted).

        currency_at(code: str, date: str) -> list[str] | None

        Currency in force on ``date``, bounded by the entry's lifetime
        (v1.11.1). The tree stores no currency history, so the list is
        the entry's *current* ``currency_codes``. One exception (v1.15.12):
        a euro-area member does not answer EUR before it joined.

        * Active entry with ``introduced``: None before ``introduced``,
          else its ``currency_codes``.
        * EUR (v1.15.12): if those codes contain EUR and the entry has a
          ``eurozone_membership`` range, None before the first range's
          ``from`` (DE in 1990 is None, not ['EUR']; this registry does
          not know it was DEM). The rule counts
          from euro adoption as currency (currency of account), not from euro cash:
          DE answers ['EUR'] from 1999-01-01, although euro notes and coins
          came on 2002-01-01. Each ``from`` is an adopted record in
          ``tools/club_evidence.json`` (club ``eurozone``, boundary
          ``from``). An entry that uses EUR without being a member
          (ME, AD, MC, SM, VA, territories) is unchanged: it still
          answers ['EUR'] from ``introduced`` on.
        * Every other currency is still not historical: the current
          codes, whatever the date.
        * Active entry without ``introduced`` (source silent): None.
        * Withdrawn entry: None after ``withdrawal_date`` (or before a
          known ``introduced``); otherwise the sorted union of the
          current currencies of the terminal successors. For withdrawn
          entries, returns the successor's current currency; the
          withdrawn entry's historical currency is not in the tree. For
          null ``introduced`` (24 of the 25 withdrawn-only codes; a
          dual-status code answers from its active entry), it may differ
          from the withdrawn entry's historical currency.

        None means "cannot answer": unknown code, malformed date (not a
        real YYYY-MM-DD), outside the lifetime, no currency data, or no
        successor. An empty list means "no currency" (not reachable
        today: AQ has a null ``introduced``).

        >>> reg.currency_at("DE", "2000-01-01")
        ['EUR']
        >>> reg.currency_at("DE", "1970-01-01") is None  # before introduced
        True
        >>> reg.currency_at("DE", "1990-01-01") is None  # before the euro
        True
        >>> reg.currency_at("DE", "1999-01-01")
        ['EUR']
        >>> reg.currency_at("DE", "2000-06-01")  # currency of account; cash 2002
        ['EUR']
        >>> reg.currency_at("HR", "2022-12-31") is None
        True
        >>> reg.currency_at("HR", "2023-01-01")
        ['EUR']
        >>> reg.currency_at("ME", "2007-01-01")  # uses EUR, not a member
        ['EUR']
        >>> reg.currency_at("DD", "1990-01-01")  # successor's currency
        ['EUR']
        >>> reg.currency_at("DD", "1990-10-31") is None  # after withdrawal
        True
        >>> reg.currency_at("BJ", "2000-01-01") is None  # introduced is null
        True

        See docs/QUERIES.md, "Query 7".
        """
        if not _valid_date(date):
            return None
        c = _norm(code)
        act = self._by_alpha2.get(c)
        if act is not None:
            if act.introduced is None or date < act.introduced:
                return None
            if act.currency_codes is None:
                return None
            if "EUR" in act.currency_codes:
                euro = self._clubs.get(c, {}).get("eurozone_membership", ())
                if euro and date < min(frm for frm, _to in euro):
                    return None
            return list(act.currency_codes)
        wd = next((w for w in self._withdrawn if w.alpha_2 == c), None)
        if wd is None or not wd.withdrawal_date or date > wd.withdrawal_date:
            return None
        if wd.introduced is not None and date < wd.introduced:
            return None
        edges = self._succession_edges()
        out, seen, stack = set(), set(), [c]
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            if cur in self._by_alpha2:
                e = self._by_alpha2[cur]
                out.update(e.currency_codes or ())
            elif cur in edges:
                stack.extend(edges[cur])
        return sorted(out) or None

    # ------------------------------------------------------------
    # Query 9 — is_active_on
    # ------------------------------------------------------------

    def is_active_on(self, code: str, date: str) -> Optional[bool]:
        """is_active_on(code: str, date: str) -> bool | None   [tri-state]

        Was ``code`` an assigned ISO 3166-1 code on ``date``?

        * ``False``: unknown code, a date before an entry's
          ``introduced``, or a date after a withdrawn entry's
          ``withdrawal_date``.
        * ``True``: the code was in force on that date.
        * ``None``: unknown. An active entry whose ``introduced`` is
          null (47 of 252; see docs/QUERIES.md, "Known Nulls") cannot
          be answered, because the source is silent.

        Raises ``ValueError`` on a malformed ``date`` (v1.12.5; it used
        to return False). ``date`` is a YYYY-MM-DD string, or a
        ``datetime.date`` / ``datetime.datetime`` / ``pandas.Timestamp``,
        which is converted with ``.date()`` (time of day and timezone are
        discarded).

        An active entry is resolved first (AI and SK exist twice). A
        withdrawn entry has no sourced start date: it is False after
        ``withdrawal_date``, None before 1974-01-01 (ISO 3166 did not
        exist, so the registry cannot say), and True from 1974-01-01
        up to and including ``withdrawal_date``. A withdrawn entry whose
        ``withdrawal_date`` is null (its ISO page gives none; v1.14.0) is
        None: False only before a known ``introduced``.

        >>> reg.is_active_on("DE", "1990-01-01")
        True
        >>> reg.is_active_on("DE", "1970-01-01")
        False
        >>> reg.is_active_on("BJ", "2000-01-01") is None  # unknown
        True
        >>> reg.is_active_on("DD", "1800-01-01") is None   # before 1974
        True

        See docs/QUERIES.md, "Query 9".
        """
        date = _require_date(date)
        c = _norm(code)
        act = self._by_alpha2.get(c)
        if act is not None:
            if act.introduced is None:
                return None
            return date >= act.introduced
        wd = next((w for w in self._withdrawn if w.alpha_2 == c), None)
        if wd is None:
            return False
        if not wd.withdrawal_date:
            # End unknown (v1.14.0): the ISO page gives no date.
            if wd.introduced is not None and date < wd.introduced:
                return False
            return None
        if date > wd.withdrawal_date:
            return False
        if wd.introduced is None:
            # Start unknown: ISO 3166 began in 1974, so nothing earlier is known.
            return None if date < "1974-01-01" else True
        return wd.introduced <= date

    # ------------------------------------------------------------
    # Query 11 — active_on
    # ------------------------------------------------------------

    def active_on(self, date) -> dict:
        """active_on(date: str) -> dict[str, bool | None]

        ``is_active_on`` for every code at once: ``{alpha_2: True | False |
        None}`` for the 252 active entries and the 25 withdrawn codes that
        are not also active (AI, BQ, BY, GE and SK exist in both lists; the
        active entry wins, exactly as in ``is_active_on``). 277 keys, sorted.
        ``result[code] == reg.is_active_on(code, date)`` for every key.

        **``None`` is not ``False``.** For 1990-01-01 the answer is 177
        True, 51 False and 49 None. Of the 49, 47 are active entries whose
        ``introduced`` is null (the source is silent; they include BJ, KG
        and UA), and two are PU and FX, which have no withdrawal date. Do not write ``[c for c, v in r.items() if v]`` and call it
        "the countries that existed"; it silently drops them. Count them
        separately, or decide per use whether unknown means in or out.

        Raises ``ValueError`` on a malformed date, like ``is_active_on``.

        >>> r = reg.active_on("1990-01-01")
        >>> len(r), r["DE"], r["DD"], r["BJ"]
        (277, True, True, None)

        See docs/QUERIES.md, "Query 11".
        """
        date = _require_date(date)
        codes = {e.alpha_2 for e in self._active} | {w.alpha_2 for w in self._withdrawn}
        return {c: self.is_active_on(c, date) for c in sorted(codes)}

    # ------------------------------------------------------------
    # Query 8 — region_countries
    # ------------------------------------------------------------

    def region_countries(self, region: str, subregion: Optional[str] = None) -> list:
        """region_countries(region: str, subregion: str | None = None) -> list[str]

        Sorted alpha-2 codes of active entries in ``region`` (and
        ``subregion`` if given). Case-insensitive. Entries with no
        region (AQ, TW, XK, EU, UK) are in no region.

        >>> reg.region_countries("Europe", "Western Europe")
        ['AT', 'BE', 'CH', 'DE', 'FR', 'LI', 'LU', 'MC', 'NL']
        >>> reg.region_countries("Antarctica")   # AQ has no region
        []

        See docs/QUERIES.md, "Query 8".
        """
        if not region:
            return []
        r = region.lower()
        s = subregion.lower() if subregion else None
        return sorted(
            e.alpha_2 for e in self._active
            if (e.region or "").lower() == r
            and (s is None or (e.subregion or "").lower() == s)
        )
