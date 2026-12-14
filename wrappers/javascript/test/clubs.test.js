"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { CountryRegistry, KNOWN_EU_MEMBERS } = require("..");

const reg = new CountryRegistry();

test("UK leaves the EU between 2010 and 2023; ends are inclusive", () => {
  assert.equal(reg.isEuMemberAt("GB", "2010-01-01"), true);
  assert.equal(reg.isEuMemberAt("GB", "2023-01-01"), false);
  assert.equal(reg.isEuMemberAt("GB", "2020-01-31"), true);
  assert.equal(reg.isEuMemberAt("GB", "2020-02-01"), false);
  assert.equal(reg.isEuMemberAt("GB", "1972-12-31"), false);
});

test("Greece: EU from 1981, eurozone from 2001", () => {
  assert.equal(reg.isEuMemberAt("GR", "1980-01-01"), false);
  assert.equal(reg.isEuMemberAt("GR", "2000-01-01"), true);
  assert.equal(reg.isEurozoneMemberAt("GR", "2000-01-01"), false);
  assert.equal(reg.isEurozoneMemberAt("GR", "2000-12-31"), false);
  assert.equal(reg.isEurozoneMemberAt("GR", "2001-01-01"), true);
  assert.equal(reg.isEurozoneMemberAt("GR", "2002-01-01"), true);
});

test("before the first range, EEA and customs union", () => {
  assert.equal(reg.isEuMemberAt("DE", "1950-01-01"), false);
  assert.equal(reg.isInCustomsUnionAt("GB", "2010-01-01"), true);
  assert.equal(reg.isInCustomsUnionAt("GB", "2023-01-01"), false);
  assert.equal(reg.isEeaMemberAt("GB", "2020-12-31"), true);
  assert.equal(reg.isEeaMemberAt("GB", "2021-01-01"), false);
});

test("malformed dates throw TypeError (v1.12.5), bad codes are false", () => {
  for (const fn of ["isEuMemberAt", "isEeaMemberAt", "isEurozoneMemberAt", "isInCustomsUnionAt"]) {
    for (const bad of ["2000-13-01", "2000-1-1", "", null, undefined, 20000101, new Date(2000, 0, 1)]) {
      assert.throws(() => reg[fn]("DE", bad), TypeError, `${fn}(${String(bad)})`);
    }
    assert.equal(reg[fn]("ZZ", "2000-01-01"), false);
    assert.equal(reg[fn](null, "2000-01-01"), false);
    assert.equal(reg[fn]("CH", "2000-01-01"), false);
  }
  assert.equal(reg.isEuMemberAt(" gb ", "2010-01-01"), true);
});

test("current-status aliases match the v1.11.1 answers for every code", () => {
  const EEA_NON_EU = new Set(["IS", "LI", "NO"]);
  for (const c of [...reg.allActive().map((e) => e.alpha_2), "ZZ", ""]) {
    const e = reg.active(c || "ZZ");
    const eu = KNOWN_EU_MEMBERS.has(c);
    const ea = eu || EEA_NON_EU.has(c);
    const ez = eu && Boolean(e && e.currency_codes && e.currency_codes.length === 1 && e.currency_codes[0] === "EUR");
    assert.deepEqual([reg.isEu(c), reg.isEea(c), reg.isEurozone(c)], [eu, ea, ez], c);
  }
  assert.equal(reg.allActive().filter((e) => reg.isEu(e.alpha_2)).length, 27);
  assert.equal(reg.allActive().filter((e) => reg.isEea(e.alpha_2)).length, 30);
  assert.equal(reg.allActive().filter((e) => reg.isEurozone(e.alpha_2)).length, 21);
});

test("EEA provisional application counts (v1.12.1)", () => {
  assert.equal(reg.isEeaMemberAt("BG", "2010-01-01"), true);
  assert.equal(reg.isEeaMemberAt("BG", "2005-01-01"), false);
  assert.equal(reg.isEeaMemberAt("BG", "2007-07-31"), false);
  assert.equal(reg.isEeaMemberAt("BG", "2007-08-01"), true);
  assert.equal(reg.isEeaMemberAt("CY", "2005-01-01"), true);
  assert.equal(reg.isEeaMemberAt("CY", "2003-01-01"), false);
  assert.equal(reg.isEeaMemberAt("HR", "2020-01-01"), false);
});

// v1.12.5, Query 11: activeOn is isActiveOn for every code.
test("activeOn('1990-01-01'): 277 keys, 177 true, 51 false, 49 null", () => {
  const r = reg.activeOn("1990-01-01");
  const vals = Object.values(r);
  assert.equal(vals.length, 277);
  assert.deepEqual(Object.keys(r), [...Object.keys(r)].sort());
  const n = (v) => vals.filter((x) => x === v).length;
  // CS (withdrawn) is dated 2003-07-23 by Newsletter V-8: false on 1990-01-01.
  // NU is quarantined (Newsletter V-4 renames Niue in 2002): null, not false.
  // FX (v1.14.0) has no withdrawal date: null. PU is withdrawn 1986-05-05 by
  // Newsletter No. 41 (v1.15.0): false.
  // RU, CZ and SK are dated by series III newsletters (1992, 1993): false.
  assert.deepEqual([n(true), n(false), n(null)], [177, 52, 48]);
  for (const [code, v] of Object.entries(r)) {
    assert.equal(v, reg.isActiveOn(code, "1990-01-01"), code);
  }
  assert.equal(r.DE, true);
  assert.equal(r.DD, true);
  assert.equal(r.BU, false);
  assert.equal(r.BJ, null);
  assert.equal(r.RU, false);
  assert.equal(r.MM, true); // III-1, 1989-12-15
  assert.equal(vals.filter(Boolean).length, 177); // truthiness drops the 49
  assert.throws(() => reg.activeOn("1990-13-01"), TypeError);
});

test("club ranges are frozen, down to each [from, to] pair", () => {
  const de = reg._clubs.get("DE");
  assert.ok(Object.isFrozen(de));
  for (const field of ["eu_membership", "eea_membership", "eurozone_membership", "customs_union"]) {
    assert.ok(Object.isFrozen(de[field]), field);
    for (const range of de[field]) assert.ok(Object.isFrozen(range), field);
  }
  assert.throws(() => de.eu_membership.push(["2030-01-01", null]), TypeError);
  assert.throws(() => {
    de.eu_membership[0][0] = "1900-01-01";
  }, TypeError);
});

test("member counts match the open-ended ranges in the data", () => {
  const data = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "iso3166.json"), "utf-8"));
  const open = (field) =>
    data.countries.active.filter((e) => (e[field] ?? []).some((r) => r.to === null)).map((e) => e.alpha_2);
  const now = {
    eu_membership: (c) => reg.isEu(c),
    eea_membership: (c) => reg.isEea(c),
    eurozone_membership: (c) => reg.isEurozone(c),
  };
  for (const [field, fn] of Object.entries(now)) {
    const expected = open(field).sort();
    const got = data.countries.active.map((e) => e.alpha_2).filter(fn).sort();
    assert.deepEqual(got, expected, field);
    assert.ok(expected.length > 0, field);
  }
  // The same ranges, read through the date-scoped queries, on a day after the last change.
  assert.deepEqual(
    data.countries.active.map((e) => e.alpha_2).filter((c) => reg.isEuMemberAt(c, "2099-12-31")).sort(),
    open("eu_membership").sort(),
  );
});
