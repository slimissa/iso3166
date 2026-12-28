// Package iso3166 loads and queries the ISO 3166 country registry.
//
// Usage:
//
//	reg, err := iso3166.Load()
//	if err != nil {
//	    log.Fatal(err)
//	}
//	if us := reg.Active("US"); us.Exists() {
//	    fmt.Println(us.Alpha3, us.Name)
//	}
//
// The registry file is bundled inside the package (iso3166.json).
// An alternative path can be passed to LoadFrom.
//
// Active, ByAlpha2, ByAlpha3 and ByNumeric return a Country by value; a
// miss returns the zero Country, for which Exists reports false. The
// value owns private copies of its slice and pointer fields, so
// changing it cannot change the registry. The list queries return nil
// (or an empty slice) on a miss. Only Load and LoadFrom return an
// error. This mirrors the Python and JavaScript
// wrappers, whose cross-language contract is checked against the same
// fixture (tests/cross_language_consistency.json).
package iso3166

import (
	_ "embed"
	"encoding/json"
	"fmt"
	"os"
	"sort"
	"strings"
)

//go:embed iso3166.json
var bundledRegistry []byte

// sentinelNumeric is the placeholder numeric code shared by entries that
// have no assigned numeric code.
const sentinelNumeric = "000"

// Country is one entry from the registry. All pointer fields are nil
// when the registry entry has no value for them.
type Country struct {
	Alpha2             string   `json:"alpha_2"`
	Alpha3             string   `json:"alpha_3"`
	Numeric            string   `json:"numeric"`
	Name               string   `json:"name"`
	Status             string   `json:"status"`
	Independent        bool     `json:"independent"`
	OfficialName       *string  `json:"official_name"`
	Region             *string  `json:"region"`
	Subregion          *string  `json:"subregion"`
	IntermediateRegion *string  `json:"intermediate_region"`
	CurrencyCodes      []string `json:"currency_codes"`
	CallingCodes       []string `json:"calling_codes"`
	TLDs               []string `json:"tlds"`
	Languages          []string `json:"languages"`
	Borders            []string `json:"borders"`
	Note               *string  `json:"note"`
	LastVerified       *string  `json:"last_verified"`
	WithdrawalDate     *string  `json:"withdrawal_date"`
	ReplacedBy         []string `json:"replaced_by"`
	Introduced         *string  `json:"introduced"`
	// Alpha4 is the ISO 3166-3 four-letter code of a withdrawn entry
	// (v1.14.0); nil on active entries and where no ISO page shows it.
	Alpha4 *string `json:"alpha_4"`
	// Reservation is the status ISO 3166-1 shows today for a withdrawn
	// entry's alpha-2 (v1.14.0): "exceptionally-reserved",
	// "transitionally-reserved", or nil when ISO shows the entry as formerly
	// used. nil on active entries. Status stays "withdrawn" either way.
	Reservation *string `json:"reservation"`
}

// Exists reports whether the Country came from a successful lookup. The
// zero Country, returned on a miss, has an empty Alpha2.
func (c Country) Exists() bool { return c.Alpha2 != "" }

// clone returns a copy that shares no slice or pointer with c.
func (c *Country) clone() Country {
	out := *c
	out.OfficialName = cloneStringPtr(c.OfficialName)
	out.Region = cloneStringPtr(c.Region)
	out.Subregion = cloneStringPtr(c.Subregion)
	out.IntermediateRegion = cloneStringPtr(c.IntermediateRegion)
	out.Note = cloneStringPtr(c.Note)
	out.LastVerified = cloneStringPtr(c.LastVerified)
	out.WithdrawalDate = cloneStringPtr(c.WithdrawalDate)
	out.Introduced = cloneStringPtr(c.Introduced)
	out.Alpha4 = cloneStringPtr(c.Alpha4)
	out.Reservation = cloneStringPtr(c.Reservation)
	out.CurrencyCodes = cloneStrings(c.CurrencyCodes)
	out.CallingCodes = cloneStrings(c.CallingCodes)
	out.TLDs = cloneStrings(c.TLDs)
	out.Languages = cloneStrings(c.Languages)
	out.Borders = cloneStrings(c.Borders)
	out.ReplacedBy = cloneStrings(c.ReplacedBy)
	return out
}

func cloneStrings(in []string) []string {
	if in == nil {
		return nil
	}
	out := make([]string, len(in))
	copy(out, in)
	return out
}

func cloneStringPtr(in *string) *string {
	if in == nil {
		return nil
	}
	v := *in
	return &v
}

// IsActive reports whether the entry is one of the three active statuses.
func (c Country) IsActive() bool {
	switch c.Status {
	case "officially-assigned", "user-assigned", "exceptionally-reserved":
		return true
	}
	return false
}

// Meta mirrors the registry's meta block.
type Meta struct {
	Version        string `json:"version"`
	Updated        string `json:"updated"`
	Source         string `json:"source"`
	SchemaVersion  string `json:"schema_version"`
	CountActive    int    `json:"count_active"`
	CountWithdrawn int    `json:"count_withdrawn"`
}

// Summary is returned by CountryRegistry.Summary.
type Summary struct {
	Version   string         `json:"version"`
	Updated   string         `json:"updated"`
	Total     int            `json:"total"`
	Active    int            `json:"active"`
	Withdrawn int            `json:"withdrawn"`
	ByStatus  map[string]int `json:"by_status"`
}

type registryFile struct {
	Meta      Meta `json:"meta"`
	Countries struct {
		Active    []Country `json:"active"`
		Withdrawn []Country `json:"withdrawn"`
	} `json:"countries"`
}

// CountryRegistry is an immutable view of the registry. It is safe for
// concurrent reads.
type CountryRegistry struct {
	meta      Meta
	all       []*Country
	active    []*Country
	withdrawn []*Country

	byAlpha2  map[string]*Country
	byAlpha3  map[string]*Country
	byNumeric map[string]*Country

	// clubs holds the v1.12.0 membership ranges of active entries (clubs.go).
	clubs map[string]clubSet

	path string
}

// Load reads the registry bundled inside the package.
func Load() (*CountryRegistry, error) {
	return LoadFrom("")
}

// LoadFrom reads the registry from path. An empty path uses the
// bundled copy.
func LoadFrom(path string) (*CountryRegistry, error) {
	var data []byte
	var err error

	if path == "" {
		data = bundledRegistry
	} else {
		data, err = os.ReadFile(path)
		if err != nil {
			return nil, fmt.Errorf("registry not found: %s: %w", path, err)
		}
	}

	var file registryFile
	if err := json.Unmarshal(data, &file); err != nil {
		return nil, fmt.Errorf("invalid registry JSON: %w", err)
	}

	clubs, err := loadClubs(data)
	if err != nil {
		return nil, err
	}

	r := &CountryRegistry{
		meta:  file.Meta,
		path:  path,
		clubs: clubs,
	}

	r.active = make([]*Country, len(file.Countries.Active))
	for i := range file.Countries.Active {
		r.active[i] = &file.Countries.Active[i]
	}
	r.withdrawn = make([]*Country, len(file.Countries.Withdrawn))
	for i := range file.Countries.Withdrawn {
		r.withdrawn[i] = &file.Countries.Withdrawn[i]
	}

	r.all = make([]*Country, 0, len(r.active)+len(r.withdrawn))
	r.all = append(r.all, r.active...)
	r.all = append(r.all, r.withdrawn...)

	r.byAlpha2 = make(map[string]*Country, len(r.active))
	for _, c := range r.active {
		r.byAlpha2[c.Alpha2] = c
	}
	r.byAlpha3 = make(map[string]*Country, len(r.active))
	for _, c := range r.active {
		r.byAlpha3[c.Alpha3] = c
	}
	r.byNumeric = make(map[string]*Country, len(r.active))
	for _, c := range r.active {
		// "000" is a placeholder shared by several entries (XK, EU, UK,
		// ...); it is never a valid key.
		if c.Numeric != sentinelNumeric {
			r.byNumeric[c.Numeric] = c
		}
	}

	return r, nil
}

// Meta returns a copy of the registry's meta block.
func (r *CountryRegistry) Meta() Meta { return r.meta }

// Version returns meta.version.
func (r *CountryRegistry) Version() string { return r.meta.Version }

// Updated returns meta.updated.
func (r *CountryRegistry) Updated() string { return r.meta.Updated }

// Path returns the path LoadFrom was given, or "" for the bundled copy.
func (r *CountryRegistry) Path() string { return r.path }

// All returns every entry (active and withdrawn).
func (r *CountryRegistry) All() []*Country {
	out := make([]*Country, len(r.all))
	copy(out, r.all)
	return out
}

// AllActive returns the active entries.
func (r *CountryRegistry) AllActive() []*Country {
	out := make([]*Country, len(r.active))
	copy(out, r.active)
	return out
}

// AllWithdrawn returns the withdrawn entries.
func (r *CountryRegistry) AllWithdrawn() []*Country {
	out := make([]*Country, len(r.withdrawn))
	copy(out, r.withdrawn)
	return out
}

// Active looks up an alpha-2 code. Case-insensitive. A miss returns the
// zero Country (Exists reports false). Only active entries; withdrawn
// codes are reachable via WithAlpha2.
func (r *CountryRegistry) Active(alpha2 string) Country {
	if alpha2 == "" {
		return Country{}
	}
	c, ok := r.byAlpha2[strings.ToUpper(alpha2)]
	if !ok {
		return Country{}
	}
	return c.clone()
}

// WithAlpha2 returns all entries (active and withdrawn) with this
// alpha-2 code. A small number of codes appear twice because ISO
// reassigned them (AI, SK); the active entry comes first.
func (r *CountryRegistry) WithAlpha2(alpha2 string) []*Country {
	if alpha2 == "" {
		return nil
	}
	upper := strings.ToUpper(alpha2)
	var out []*Country
	for _, c := range r.all {
		if c.Alpha2 == upper {
			out = append(out, c)
		}
	}
	return out
}

// WithAlpha3 returns all entries (active and withdrawn) with this
// alpha-3 code. Case-insensitive.
func (r *CountryRegistry) WithAlpha3(alpha3 string) []*Country {
	if alpha3 == "" {
		return nil
	}
	upper := strings.ToUpper(alpha3)
	var out []*Country
	for _, c := range r.all {
		if c.Alpha3 == upper {
			out = append(out, c)
		}
	}
	return out
}

// WithNumeric returns all entries (active and withdrawn) with this
// numeric code. The argument is zero-padded like ByNumeric; the
// sentinel "000" matches nothing.
func (r *CountryRegistry) WithNumeric(numeric string) []*Country {
	padded, ok := padNumeric(numeric)
	if !ok {
		return nil
	}
	var out []*Country
	for _, c := range r.all {
		if c.Numeric == padded {
			out = append(out, c)
		}
	}
	return out
}

// ByAlpha2 is an alias for Active.
func (r *CountryRegistry) ByAlpha2(alpha2 string) Country {
	return r.Active(alpha2)
}

// ByAlpha3 looks up an alpha-3 code. Case-insensitive. A miss returns
// the zero Country. Only active entries.
func (r *CountryRegistry) ByAlpha3(alpha3 string) Country {
	if alpha3 == "" {
		return Country{}
	}
	c, ok := r.byAlpha3[strings.ToUpper(alpha3)]
	if !ok {
		return Country{}
	}
	return c.clone()
}

// ByNumeric looks up a numeric code. The argument is zero-padded to
// three digits, so "20" and "020" are equivalent. "", "0" and "000"
// return the zero Country, and whitespace is not trimmed. Only active
// entries.
func (r *CountryRegistry) ByNumeric(numeric string) Country {
	padded, ok := padNumeric(numeric)
	if !ok {
		return Country{}
	}
	c, ok := r.byNumeric[padded]
	if !ok {
		return Country{}
	}
	return c.clone()
}

// padNumeric left-pads a numeric code to three digits. It reports false
// for "" and for the sentinel "000" (so "0" is rejected too).
func padNumeric(numeric string) (string, bool) {
	if numeric == "" {
		return "", false
	}
	padded := numeric
	for len(padded) < 3 {
		padded = "0" + padded
	}
	if padded == sentinelNumeric {
		return "", false
	}
	return padded, true
}

// Currencies returns the currency codes in circulation in a country.
// Returns nil if the country is unknown or has none.
func (r *CountryRegistry) Currencies(alpha2 string) []string {
	c, ok := r.byAlpha2[strings.ToUpper(alpha2)]
	if alpha2 == "" || !ok || c.CurrencyCodes == nil {
		return nil
	}
	out := make([]string, len(c.CurrencyCodes))
	copy(out, c.CurrencyCodes)
	return out
}

// CountriesWith returns the active countries where a currency
// circulates.
func (r *CountryRegistry) CountriesWith(currencyCode string) []*Country {
	if currencyCode == "" {
		return nil
	}
	target := strings.ToUpper(currencyCode)
	var out []*Country
	for _, c := range r.active {
		for _, cc := range c.CurrencyCodes {
			if cc == target {
				out = append(out, c)
				break
			}
		}
	}
	return out
}

// Region returns the active countries in a macro-region.
// Case-insensitive.
func (r *CountryRegistry) Region(name string) []*Country {
	if name == "" {
		return nil
	}
	target := strings.ToLower(name)
	var out []*Country
	for _, c := range r.active {
		if c.Region != nil && strings.ToLower(*c.Region) == target {
			out = append(out, c)
		}
	}
	return out
}

// Subregion returns the active countries in a sub-region.
// Case-insensitive.
func (r *CountryRegistry) Subregion(name string) []*Country {
	if name == "" {
		return nil
	}
	target := strings.ToLower(name)
	var out []*Country
	for _, c := range r.active {
		if c.Subregion != nil && strings.ToLower(*c.Subregion) == target {
			out = append(out, c)
		}
	}
	return out
}

// Search does a case-insensitive substring search on name,
// official_name, alpha_2, and alpha_3.
func (r *CountryRegistry) Search(query string) []*Country {
	if query == "" {
		return nil
	}
	q := strings.ToLower(query)
	var out []*Country
	for _, c := range r.all {
		haystack := c.Name
		if c.OfficialName != nil {
			haystack += " " + *c.OfficialName
		}
		haystack += " " + c.Alpha2 + " " + c.Alpha3
		if strings.Contains(strings.ToLower(haystack), q) {
			out = append(out, c)
		}
	}
	return out
}

// Summary returns counts per status and the total entry counts.
func (r *CountryRegistry) Summary() Summary {
	byStatus := make(map[string]int)
	for _, c := range r.all {
		byStatus[c.Status]++
	}
	return Summary{
		Version:   r.meta.Version,
		Updated:   r.meta.Updated,
		Total:     len(r.all),
		Active:    len(r.active),
		Withdrawn: len(r.withdrawn),
		ByStatus:  byStatus,
	}
}

// ============================================================
// Derived queries (v1.10.0 — design in docs/QUERIES.md)
//
// docs/QUERIES.md is the contract; each method names its section.
//
// Mirrors wrappers/python/iso3166/derived.py. Unknown codes are not
// errors: bool queries return false, list queries return an empty
// non-nil slice, optional queries return ok == false. Active entries
// win over withdrawn ones (AI and SK exist twice); the succession
// graph is built from withdrawn entries only.
//
// IsEU, IsEEA and IsEurozone are current-status aliases since v1.12.0
// (see clubs.go for the date-scoped *At queries). CurrencyAt (v1.11.1)
// is bounded by the entry's lifetime but returns current currencies: the
// tree stores no currency history.
// ============================================================

// knownEUMembers is the 27 EU member states at v1.9.3. Deprecated since
// v1.12.0 and no longer consulted: IsEU, IsEEA and IsEurozone read the
// membership arrays. It is a frozen snapshot, kept only for tests that
// compare the aliases with the v1.11.1 answers.
var knownEUMembers = map[string]bool{
	"AT": true, "BE": true, "BG": true, "HR": true, "CY": true, "CZ": true,
	"DK": true, "EE": true, "FI": true, "FR": true, "DE": true, "GR": true,
	"HU": true, "IE": true, "IT": true, "LV": true, "LT": true, "LU": true,
	"MT": true, "NL": true, "PL": true, "PT": true, "RO": true, "SK": true,
	"SI": true, "ES": true, "SE": true,
}

// eeaNonEU lists the EEA members that are not EU members (same status as
// knownEUMembers).
var eeaNonEU = map[string]bool{"IS": true, "LI": true, "NO": true}

func dqNorm(code string) string { return strings.ToUpper(strings.TrimSpace(code)) }

func dqSorted(set map[string]bool) []string {
	out := make([]string, 0, len(set))
	for k := range set {
		out = append(out, k)
	}
	sort.Strings(out)
	return out
}

// dqEntry returns the active entry for code, else the withdrawn one.
func (r *CountryRegistry) dqEntry(code string) *Country {
	c := dqNorm(code)
	if c == "" {
		return nil
	}
	if e, ok := r.byAlpha2[c]; ok {
		return e
	}
	for _, w := range r.withdrawn {
		if w.Alpha2 == c {
			return w
		}
	}
	return nil
}

// dqEdges maps each withdrawn code to its replaced_by codes.
func (r *CountryRegistry) dqEdges() map[string][]string {
	edges := make(map[string][]string)
	for _, w := range r.withdrawn {
		if len(w.ReplacedBy) > 0 {
			edges[w.Alpha2] = w.ReplacedBy
		}
	}
	return edges
}

// dqClosure walks edges from start. A code in active ends a walk (v1.14.0):
// a replaced_by that names it means the active entry, so the walk does not
// go on through a withdrawn entry that reuses the code (AN -> BQ is Bonaire,
// not British Antarctic Territory). Only start is expanded whatever it is.
func dqClosure(start string, edges map[string][]string, active map[string]*Country) []string {
	seen := make(map[string]bool)
	stack := []string{start}
	for len(stack) > 0 {
		cur := stack[len(stack)-1]
		stack = stack[:len(stack)-1]
		for _, n := range edges[cur] {
			if n != start && !seen[n] {
				seen[n] = true
				if _, isActive := active[n]; !isActive {
					stack = append(stack, n)
				}
			}
		}
	}
	return dqSorted(seen)
}

// IsEU reports whether code is an EU member state today: its
// eu_membership array has a range whose `to` is null. It is a
// current-status alias; see IsEUMemberAt for date-scoped membership. See
// docs/QUERIES.md, "Query 1".
func (r *CountryRegistry) IsEU(code string) bool { return clubNow(r.clubs[dqNorm(code)].eu) }

// IsEEA reports whether code is a party to the EEA Agreement today (the 27
// EU members plus IS, LI and NO). Current-status alias; see
// IsEEAMemberAt. See docs/QUERIES.md, "Query 1".
func (r *CountryRegistry) IsEEA(code string) bool { return clubNow(r.clubs[dqNorm(code)].eea) }

// IsEurozone reports whether code is in the eurozone today. Euro users
// that are not members (AD, MC, SM, VA, ME, XK) and overseas codes (GF,
// GP, MQ, RE, YT, AX, ...) return false. Current-status alias; see
// IsEurozoneMemberAt. See docs/QUERIES.md, "Query 1".
func (r *CountryRegistry) IsEurozone(code string) bool {
	return clubNow(r.clubs[dqNorm(code)].eurozone)
}

// RegionTree returns [region, subregion, intermediate_region] with
// null entries removed. An unknown code returns an empty slice. See
// docs/QUERIES.md, "Query 2".
func (r *CountryRegistry) RegionTree(code string) []string {
	out := []string{}
	e := r.dqEntry(code)
	if e == nil {
		return out
	}
	for _, v := range []*string{e.Region, e.Subregion, e.IntermediateRegion} {
		if v != nil && *v != "" {
			out = append(out, *v)
		}
	}
	return out
}

// BordersTransitively returns the sorted codes within maxHops of code
// through borders, excluding code itself. See docs/QUERIES.md, "Query 3".
func (r *CountryRegistry) BordersTransitively(code string, maxHops int) []string {
	start := dqNorm(code)
	if start == "" || maxHops < 1 || r.dqEntry(start) == nil {
		return []string{}
	}
	seen := map[string]bool{start: true}
	frontier := []string{start}
	for i := 0; i < maxHops; i++ {
		var next []string
		for _, cur := range frontier {
			if e, ok := r.byAlpha2[cur]; ok {
				for _, b := range e.Borders {
					if !seen[b] {
						seen[b] = true
						next = append(next, b)
					}
				}
			}
		}
		if len(next) == 0 {
			break
		}
		frontier = next
	}
	delete(seen, start)
	return dqSorted(seen)
}

// SuccessionPath returns the shortest replaced_by path from fromCode
// to toCode, both endpoints included. ok is false if there is no path
// or either code is unknown. See docs/QUERIES.md, "Query 4".
func (r *CountryRegistry) SuccessionPath(fromCode, toCode string) ([]string, bool) {
	a, b := dqNorm(fromCode), dqNorm(toCode)
	if r.dqEntry(a) == nil || r.dqEntry(b) == nil {
		return nil, false
	}
	if a == b {
		return []string{a}, true
	}
	edges := r.dqEdges()
	prev := map[string]string{a: ""}
	queue := []string{a}
	for len(queue) > 0 {
		cur := queue[0]
		queue = queue[1:]
		for _, n := range edges[cur] {
			if _, seen := prev[n]; seen {
				continue
			}
			prev[n] = cur
			if n == b {
				path := []string{b}
				for prev[path[len(path)-1]] != "" {
					path = append(path, prev[path[len(path)-1]])
				}
				for i, j := 0, len(path)-1; i < j; i, j = i+1, j-1 {
					path[i], path[j] = path[j], path[i]
				}
				return path, true
			}
			if _, isActive := r.byAlpha2[n]; !isActive { // an active code ends a walk
				queue = append(queue, n)
			}
		}
	}
	return nil, false
}

// Successors returns all descendants: the transitive closure of
// replaced_by, intermediate codes included, excluding code, sorted. The
// CLI returns the same set. See docs/QUERIES.md, "Query 5".
func (r *CountryRegistry) Successors(code string) []string {
	c := dqNorm(code)
	if c == "" {
		return []string{}
	}
	return dqClosure(c, r.dqEdges(), r.byAlpha2)
}

// Predecessors returns all ancestors: every withdrawn code from which
// code is reachable through replaced_by, sorted. See docs/QUERIES.md,
// "Query 5".
func (r *CountryRegistry) Predecessors(code string) []string {
	c := dqNorm(code)
	if c == "" {
		return []string{}
	}
	rev := make(map[string][]string)
	for src, dsts := range r.dqEdges() {
		for _, d := range dsts {
			rev[d] = append(rev[d], src)
		}
	}
	return dqClosure(c, rev, r.byAlpha2)
}

// CallingCodeFor returns the sorted codes whose calling_codes is a
// prefix of the number's digits. Country level only: "+44" returns GB,
// GG, IM and JE, and "+1" returns every NANP entry. See
// docs/QUERIES.md, "Query 6".
func (r *CountryRegistry) CallingCodeFor(number string) []string {
	var digits strings.Builder
	for _, ch := range number {
		switch ch {
		case ' ', '-', '(', ')', '.', '+':
		default:
			if ch < '0' || ch > '9' {
				return []string{}
			}
			digits.WriteRune(ch)
		}
	}
	d := digits.String()
	if d == "" {
		return []string{}
	}
	out := make(map[string]bool)
	for _, e := range r.active {
		for _, cc := range e.CallingCodes {
			if strings.HasPrefix(d, cc) {
				out[e.Alpha2] = true
			}
		}
	}
	return dqSorted(out)
}

// InvalidDateError is returned by the dated queries (IsActiveOn and the
// four club *At queries) when the date is not a real YYYY-MM-DD date.
// v1.12.5: these queries used to return false for a malformed date.
type InvalidDateError struct{ Date string }

func (e *InvalidDateError) Error() string {
	return fmt.Sprintf("malformed date: %q (want YYYY-MM-DD)", e.Date)
}

// ValidDate reports whether s is a real YYYY-MM-DD date, year >= 1. It is the
// check behind InvalidDateError (IsActiveOn, ActiveOn and the four club *At
// queries) and behind CurrencyAt's miss on a malformed date. Exported in
// v1.12.8 (it was the unexported dqValidDate) so a caller can validate a date
// before querying. A trailing newline,
// whitespace, single-digit parts and impossible days are not dates.
func ValidDate(s string) bool {
	if len(s) != 10 || s[4] != '-' || s[7] != '-' {
		return false
	}
	num := func(a, b int) int {
		n := 0
		for i := a; i < b; i++ {
			if s[i] < '0' || s[i] > '9' {
				return -1
			}
			n = n*10 + int(s[i]-'0')
		}
		return n
	}
	y, m, d := num(0, 4), num(5, 7), num(8, 10)
	if y < 1 || m < 1 || m > 12 || d < 1 {
		return false
	}
	feb := 28
	if (y%4 == 0 && y%100 != 0) || y%400 == 0 {
		feb = 29
	}
	dim := []int{31, feb, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31}[m-1]
	return d <= dim
}

// IsActiveOn reports whether code was an assigned ISO 3166-1 code on
// date (YYYY-MM-DD). A malformed date returns a nil pointer and an
// *InvalidDateError (v1.12.5; it used to return a pointer to false).
// Otherwise the result is tri-state: a pointer to false for an unknown
// code, a date before Introduced, or a date
// after a withdrawn entry's withdrawal_date; a pointer to true when the
// code was in force; nil (unknown) for an active entry whose Introduced
// is nil. Active entries are resolved first (AI and SK exist twice). A
// withdrawn entry has no sourced start date: false after
// withdrawal_date, nil before 1974-01-01 (ISO 3166 did not exist), and
// true from 1974-01-01 up to and including withdrawal_date. A withdrawn
// entry whose withdrawal_date is nil (its ISO page gives none; v1.14.0) is
// nil: false only before a known Introduced.
// See docs/QUERIES.md, "Query 9".
//
//	IsActiveOn("DE", "1990-01-01") // true
//	IsActiveOn("DE", "1970-01-01") // false
//	IsActiveOn("BJ", "2000-01-01") // nil
//	IsActiveOn("DD", "1800-01-01") // nil (before 1974)
func (r *CountryRegistry) IsActiveOn(code, date string) (*bool, error) {
	yes, no := true, false
	if !ValidDate(date) {
		return nil, &InvalidDateError{Date: date}
	}
	c := dqNorm(code)
	if e, ok := r.byAlpha2[c]; ok {
		if e.Introduced == nil {
			return nil, nil
		}
		if date >= *e.Introduced {
			return &yes, nil
		}
		return &no, nil
	}
	var wd *Country
	for _, w := range r.withdrawn {
		if w.Alpha2 == c {
			wd = w
			break
		}
	}
	if wd == nil {
		return &no, nil
	}
	if wd.WithdrawalDate == nil {
		// End unknown (v1.14.0): the ISO page gives no date.
		if wd.Introduced != nil && date < *wd.Introduced {
			return &no, nil
		}
		return nil, nil
	}
	if date > *wd.WithdrawalDate {
		return &no, nil
	}
	if wd.Introduced != nil {
		if date < *wd.Introduced {
			return &no, nil
		}
		return &yes, nil
	}
	// Start unknown: ISO 3166 began in 1974, nothing earlier is known.
	if date < "1974-01-01" {
		return nil, nil
	}
	return &yes, nil
}

// ActiveOn is IsActiveOn for every code at once: the 252 active entries
// plus the 25 withdrawn codes that are not also active (AI, BQ, BY, GE and
// SK exist in both; the active entry wins, as in IsActiveOn). 277 keys. A nil
// pointer is unknown, not false: on 1990-01-01 the answer is 177 true, 51
// false and 49 unknown (BJ, KG and UA among them, and PU and FX, which have
// no withdrawal date). A malformed date returns an
// *InvalidDateError. See docs/QUERIES.md, "Query 11".
func (r *CountryRegistry) ActiveOn(date string) (map[string]*bool, error) {
	if !ValidDate(date) {
		return nil, &InvalidDateError{Date: date}
	}
	out := make(map[string]*bool, len(r.active)+len(r.withdrawn))
	for _, e := range r.active {
		out[e.Alpha2], _ = r.IsActiveOn(e.Alpha2, date)
	}
	for _, w := range r.withdrawn {
		if _, done := out[w.Alpha2]; !done {
			out[w.Alpha2], _ = r.IsActiveOn(w.Alpha2, date)
		}
	}
	return out, nil
}

// CurrencyAt returns the currency in force on date (YYYY-MM-DD),
// bounded by the entry's lifetime. Not historical, EUR excepted: the
// tree stores no currency history, so the list is the entry's current
// currency_codes.
//
// Active with Introduced: ok == false before it, else CurrencyCodes.
// EUR (v1.15.12): if CurrencyCodes contains EUR and the entry has a
// eurozone_membership range, ok == false before the first range's from
// (DE in 1990 cannot answer; it is not ["EUR"]). The rule counts from
// euro adoption as currency (currency of account), not from euro cash:
// DE answers ["EUR"] from 1999-01-01, before the 2002-01-01 notes and
// coins. Each from is an
// adopted record in tools/club_evidence.json (club eurozone, boundary
// from). An entry that uses EUR without being a member (ME, AD, MC, SM,
// VA, territories) is unchanged. Every other currency is still not
// historical. Active without Introduced (source
// silent): ok == false. Withdrawn: ok == false after withdrawal_date (or
// before a known Introduced), else the union of the terminal
// successors' current currencies. For withdrawn entries, returns the
// successor's current currency; the withdrawn entry's historical
// currency is not in the tree. For nil Introduced (24 of the 25
// withdrawn-only codes; a dual-status code answers from its active
// entry) it may differ from the withdrawn entry's historical currency.
// ok == false means "cannot answer". See docs/QUERIES.md, "Query 7".
func (r *CountryRegistry) CurrencyAt(code, date string) ([]string, bool) {
	if !ValidDate(date) {
		return nil, false
	}
	c := dqNorm(code)
	if e, ok := r.byAlpha2[c]; ok {
		if e.Introduced == nil || date < *e.Introduced || e.CurrencyCodes == nil {
			return nil, false
		}
		if before, ok := beforeEuro(e.CurrencyCodes, r.clubs[c].eurozone, date); ok && before {
			return nil, false
		}
		return append([]string{}, e.CurrencyCodes...), true
	}
	var wd *Country
	for _, w := range r.withdrawn {
		if w.Alpha2 == c {
			wd = w
			break
		}
	}
	if wd == nil || wd.WithdrawalDate == nil || date > *wd.WithdrawalDate {
		return nil, false
	}
	if wd.Introduced != nil && date < *wd.Introduced {
		return nil, false
	}
	edges := r.dqEdges()
	out := make(map[string]bool)
	seen := make(map[string]bool)
	stack := []string{c}
	for len(stack) > 0 {
		cur := stack[len(stack)-1]
		stack = stack[:len(stack)-1]
		if seen[cur] {
			continue
		}
		seen[cur] = true
		if e, ok := r.byAlpha2[cur]; ok {
			for _, cc := range e.CurrencyCodes {
				out[cc] = true
			}
		} else {
			stack = append(stack, edges[cur]...)
		}
	}
	if len(out) == 0 {
		return nil, false
	}
	return dqSorted(out), true
}

// RegionCountries returns the sorted codes of active entries in region
// and, if subregion is not empty, in subregion. Case-insensitive. See
// docs/QUERIES.md, "Query 8".
func (r *CountryRegistry) RegionCountries(region, subregion string) []string {
	if region == "" {
		return []string{}
	}
	rl, sl := strings.ToLower(region), strings.ToLower(subregion)
	out := []string{}
	for _, e := range r.active {
		if e.Region == nil || strings.ToLower(*e.Region) != rl {
			continue
		}
		if sl != "" && (e.Subregion == nil || strings.ToLower(*e.Subregion) != sl) {
			continue
		}
		out = append(out, e.Alpha2)
	}
	sort.Strings(out)
	return out
}

// beforeEuro reports whether date falls before a euro-area member joined:
// codes contain EUR, the entry has eurozone ranges, and date is before
// the earliest from. ok is false when the rule does not apply.
func beforeEuro(codes []string, euro []clubRange, date string) (before, ok bool) {
	hasEUR := false
	for _, cc := range codes {
		if cc == "EUR" {
			hasEUR = true
			break
		}
	}
	if !hasEUR || len(euro) == 0 {
		return false, false
	}
	first := euro[0].from
	for _, rg := range euro[1:] {
		if rg.from < first {
			first = rg.from
		}
	}
	return date < first, true
}
