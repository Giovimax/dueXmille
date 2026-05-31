# Technical Field Notes: DUEXM Due per Mille Dataset

## For Future Agents Processing Similar Italian Government CSV Data

---

## 1. Dataset Identity & Context

**What it is:** Italian "Due per mille" (2 ‰) tax allocation data — taxpayers designate 0.2% of their income tax to a political party. Published annually by the Italian government.

**File naming:** `DUEXM{YYYY}tab_02_01_.csv` (e.g., `DUEXM2025tab_02_01_.csv`)

**Time span processed:** 2015–2025 (11 years). The series likely extends further back and forward.

**Character encoding:** All files use **UTF-8 with BOM** (`utf-8-sig`). The BOM (`\ufeff`) is present at the start of every file. **Do not assume plain UTF-8** — use `utf-8-sig` when reading with pandas or Python's `open()`.

---

## 2. File Structure — Two Distinct Formats

### Format A: "Simple" (2015–2016)
```
Row 0: Analisi statistiche - Due per mille
Row 1: Ripartizione regionale delle scelte per partito politico
Row 2: Dichiarazioni 2015 - redditi 2014
Row 3: [HEADER] Regioni;PartitoA;PartitoB;...  (no Scelte valide / Totale contribuenti)
Row 4+: [DATA] Regione;votes;votes;...
```
- **No `Scelte valide` or `Numero totale contribuenti` columns.** Just `Regioni` + party columns.
- The last column is always blank (trailing semicolon) — must be dropped.
- These years cannot be verified against `Scelte valide` totals.

### Format B: "Standard" (2017–2025)
```
Row 0: Analisi statistiche - Due per mille
Row 1: Ripartizione regionale delle scelte per partito politico
Row 2: Dichiarazioni 2025 - redditi 2024
Row 3: [HEADER] Regioni;Scelte valide;Numero totale contribuenti;PartitoA;PartitoB;...
Row 4+: [DATA] Regione;scelte_valide;tot_contribuenti;votes;votes;...
```
- Has `Scelte valide` and `Numero totale contribuenti` columns after `Regioni`.
- The `contribuenti` column name varies:
  - `Numero totale contribuenti` (2017–2024)
  - `Numero totale contribuenti*` (2025, with asterisk footnote marker)
  - Check for either via `'contribuenti' in c.lower()`.

---

## 3. ⚠️ Known Pitfalls & Traps

### 3.1 The 2018 Multi-Line Header
**This is the most dangerous trap.** In 2018, the header is split across **two consecutive rows**:

```
Row 3: Regioni;Scelte valide;Numero totale contribuenti;Alternativa Popolare;...;Lega Nord per l'Indipendenza;  (13 cols)
Row 4: della Padania;Lega per Salvini Premier;...;Unione per il Trentino;  (19 cols)
```

**How to detect:** If `pd.read_csv(skiprows=3)` produces a DataFrame where the first `Scelte valide` value is `"della Padania"` (a fragment of a party name), you have not handled the merged header.

**How to handle:**
```python
if year == 2018:
    h1_parts = raw_lines[3].split(';')
    h2_parts = raw_lines[4].split(';')
    merged = h1_parts[:-1] + h2_parts  # drop trailing empty from h1
    data_start = 5  # data starts at line 5 after merging header
```

| Column | What it contains |
|--------|-----------------|
| `h1[-1]` | Empty string (trailing semicolon) |
| `h2[0]` | `"della Padania"` — completion of `"Lega Nord per l'Indipendenza"` |

**Do not hardcode `year == 2018` as the only trigger.** Check if `raw_lines[4].startswith('della Padania')` or if the header length is much shorter than the data rows.

### 3.2 Suppressed Values — `***`
Cells with vote counts **< 10** are replaced with `***` for statistical disclosure control (privacy).

**The suppression algorithm** (from the source footnote):
> "Values below 10 are suppressed. In the presence of a single suppressed value, the next smallest value in that column is also suppressed. Suppression is applied column-first, then row-first if needed."

**Impact on totals:**
- The `TOTALE` row includes the real values, not `***`.
- When summing across regions, suppressed cells contribute 0 instead of the real value.
- This creates a **systematic discrepancy** between the sum of known party votes and `Scelte_valide`.
- **Solution:** Add a dummy row per affected region with `Partito = "Dati oscurati (***)"` and `Voti = Scelte_valide - sum(known_votes)`.

**Affected regions are consistently small/population-light:**
- Basilicata (almost every year)
- Molise (almost every year)
- Valle d'Aosta (almost every year)
- Abruzzo, Calabria, Umbria, Marche (sporadically)
- Trentino Alto Adige (2024–2025, when it also has local parties with tiny counts)

### 3.3 Italian Number Format
All numbers use **`.` as thousands separator** (Italian convention), **not** as decimal point.

| Raw value | Actual integer |
|-----------|---------------|
| `185.516` | 185,516 |
| `3.239.693` | 3,239,693 |
| `5.853` | 5,853 |

**Do not use `pd.to_numeric()` directly** on the raw strings — the dots will cause parsing errors. Always strip dots first:
```python
df[col].str.replace('.', '', regex=False)
```

### 3.4 Trailing Empty Column
Every CSV has a trailing semicolon (`;`) on the header and data rows. When read with `sep=';'`, this produces an `Unnamed: N` column (name varies by column count).
- **Drop it:** `.iloc[:, :-1]`
- **Alternatively:** specify `usecols` parameter.
- **Danger:** If not dropped, the last column will introduce an extra party with no name and `NaN` values.

### 3.5 Footnote Rows
After the `TOTALE` row, there are footnote rows that look like data if not filtered:
```
La metodologia utilizzata per oscurare i dati sensibili...
* Dato provvisorio riferito all'anno di imposta 2023
```
These are single-column rows with no delimiters. They can be filtered by checking if the row starts with `"La metodologia"` or `"* Dato"`.

### 3.6 Region Name Inconsistencies Across Years

| Year | Raw value | Expected | Notes |
|------|-----------|----------|-------|
| 2015 | `Venero` | `Veneto` | **Typo** in original — "Venero" instead of "Veneto" |
| 2016 | `Friulia Venezia Giulia` | `Friuli Venezia Giulia` | **Typo** — "Friulia" instead of "Friuli" |
| 2015 | `Trentino Alto Adige (P.A. Trento)` | `Trentino Alto Adige` | Split into two rows (Trento province vs Bolzano province) |
| 2015 | `Trentino Alto Adige (P.A. Bolzano)` | `Trentino Alto Adige` | Same — merge into one |
| 2015 | `Non residenti` | `Non indicata` | Label difference — other years use "Non indicata" |

**This matters for:** Cross-year joins, time-series analysis, any groupby operations. Always normalize before merging years.

### 3.7 Party Name Inconsistencies
Party names are not stable across years — they change spelling, gain/remove spaces, include/exclude punctuation, and undergo genuine renames. Examples:

| Year | Party name |
|------|-----------|
| 2016 | ` Centro Democratico` (leading space!) |
| 2016 | ` Federazione dei Verdi ` (leading and trailing spaces!) |
| 2017 | `Partito della Rifondazione Comunista-Sinistra Europea` |
| 2018 | `Articolo 1 Movimento Democratico e Progressista` (no hyphen) |
| 2020 | `Articolo 1- Movimento Democratico e Progressista` (with hyphen) |
| 2020 | `Democrazia Solidale - Demo.S` (with period) |
| 2021 | `Democrazia Solidale - DemoS` (no period) |
| 2015 | `Sinistra Ecologia Liberta'` (apostrophe at end) |
| 2016 | `Sinistra Ecologia Liberta' ` (apostrophe + trailing space!) |
| 2015 | `Movimento Politico Forza Italia` (capital P) |
| 2016 | ` Movimento Politico Forza Italia ` (leading/trailing spaces!) |

**What to do:**
- Always `.str.strip()` party names.
- For cross-year matching, use `normalize_parties.py` which contains a manual mapping table.
- The raw merged file has 79 unique names; the normalized one has 51.

### 3.7.1 Party Name Normalization Map

Below is the complete mapping table from `normalize_parties.py`. Groups are determined by:
- **Never coexist in the same year** (same party with different naming)
- **Obvious typos/OCR errors** (e.g., `d'ltalia` → `d'Italia`, `Titolese` → `Tirolese`)
- **Genuine party renames** (e.g., `Federazione dei Verdi` → `Europa Verde-Verdi` in 2022)

```
PARTY_NORMALIZATION = {
    # 1. Fratelli d'Italia — 4 variants
    "Fratelli d'Italia Alleanza Nazionale"      : "Fratelli d'Italia",
    "Fratelli d'Italia - Alleanza Nazionale"     : "Fratelli d'Italia",
    "Fratelli d'ltalia - Alleanza Nazionale"     : "Fratelli d'Italia",  # typo: ltalia

    # 2. Partito Autonomista Trentino Tirolese — 3 variants
    "PATT - Partito Autonomista Trentino Tirolese" : "Partito Autonomista Trentino Tirolese",
    "Partito Autonomista Trentino Titolese"        : "Partito Autonomista Trentino Tirolese",  # typo

    # 3. Stella Alpina
    "Movimento Stella Alpina"                      : "Stella Alpina",

    # 4. SVP
    "SVP - Sudtiroler Volkspartei"                 : "Sudtiroler Volkspartei",

    # 5. Rifondazione Comunista — 3 variants (short vs long, hyphen spacing)
    "Partito della Rifondazione Comunista-Sinistra Europea" : "Partito della Rifondazione Comunista",
    "Partito della Rifondazione Comunista - Sinistra Europea": "Partito della Rifondazione Comunista",

    # 6. Articolo 1 — 3 variants
    "Articolo 1 Movimento Democratico e Progressista"     : "Articolo 1 - Movimento Democratico e Progressista",
    "Articolo 1- Movimento Democratico e Progressista"    : "Articolo 1 - Movimento Democratico e Progressista",

    # 7. Nuovo Centrodestra
    "Nuovo Centrodestra"                        : "Nuovo Centro Destra",

    # 8. Forza Italia (case)
    "Movimento politico Forza Italia"            : "Movimento Politico Forza Italia",

    # 9. Democrazia Solidale — 3 variants (period spacing)
    "Democrazia Solidale - Demo. S"              : "Democrazia Solidale - DemoS",
    "Democrazia Solidale - Demo.S"               : "Democrazia Solidale - DemoS",

    # 10. IDEA / DEA (party naming evolution) — 4 variants
    "Idea Identita' e Azione"                    : "IDEA - Identita' e Azione",
    "IDEA - Identita' e Azione - popolo e liberta'" : "IDEA - Identita' e Azione",
    "DEA - Identita' e Azione - popolo e liberta'"  : "IDEA - Identita' e Azione",  # DEA typo

    # 11. Italia dei Valori (case)
    "Italia Dei Valori"                          : "Italia dei Valori",

    # 12. Lega Nord (case)
    "Lega Nord per l'indipendenza della Padania" : "Lega Nord per l'Indipendenza della Padania",

    # 13. Noi con l'Italia (case)
    "Noi con L'Italia"                           : "Noi con l'Italia",

    # 14. UDC (capitalization) — 3 variants
    "Unione di Centro"                           : "UDC - Unione di Centro",
    "UDC - Unione di centro"                     : "UDC - Unione di Centro",

    # 15. MAIE (with/without acronym)
    "Movimento Associativo Italiani all'Estero"  : "Movimento Associativo Italiani all'Estero - MAIE",

    # 16. Movimento La Puglia in Piu' (accent)
    "Movimento La Puglia in piu'"                : "Movimento La Puglia in Piu'",

    # 17. 2018 processing artifact
    "della Padania"                              : "Lega Nord per l'Indipendenza della Padania",

    # 18. Sinistra — party rename
    "Sinistra Ecologia Liberta'"                 : "Sinistra Italiana",  # SEL → SI (2018)

    # 19. Verdi — party rename
    "Federazione dei Verdi"                      : "Europa Verde-Verdi",  # Fed Verdi → Europa Verde (2022)
}
```

### 3.7.2 Parties Intentionally Kept Separate

These parties coexist in the same year as separate columns in the source data.
**Do not merge them:**

| Left | Right | Coexists in years | Notes |
|------|-------|-------------------|-------|
| `Azione` (Calenda) | `IDEA` / `DEA` (Quagliariello) | 2021–2022 | Different political parties |
| `Lega Nord per l'Indipendenza della Padania` | `Lega per Salvini Premier` | 2019–2025 | Two separate entities within the Lega ecosystem |
| `Partito della Rifondazione Comunista` | `Sinistra Italiana` | 2020–2021 | Different parties |

### 3.8 Zone.Identifier Artifacts
When files are downloaded from Windows/network sources, auxiliary files like `DUEXM2015tab_02_01_.csv:Zone.Identifier` may appear. These are metadata files, not real CSVs. Filter by `"Zone" not in filename` or check for `.csv` extension only.

### 3.9 The 2018 "della Padania" Artifact
When the 2018 multi-line header is merged, `h1[-1]` is `"Lega Nord per l'Indipendenza"`
and `h2[0]` is `" della Padania"`. The merged header produces a column named
`"della Padania"` — a fragment of the full party name **`Lega Nord per l'Indipendenza della Padania`**.

This is **not** a separate party. The column `"della Padania"` contains vote data for
`Lega Nord per l'Indipendenza della Padania` in 2018, which coexists with
`Lega per Salvini Premier` (the renamed Lega Nord led by Salvini).

**Always rename `"della Padania"` → `"Lega Nord per l'Indipendenza della Padania"`**
in post-processing.

---

## 4. Verification Protocol

For each year, a correct pipeline must pass:

1. **Region-level sums:** `sum(Voti per region) == Scelte_valide` for every region (where `Scelte_valide` exists).
2. **Overall sum:** `sum(Voti across all regions) == TOTALE row's Scelte_valide`.
3. **`Non indicata` sanity:** Sum should be 0 in years where it's purely residual (2017–2025). Year 2018 is an exception — `Non indicata` has 23 real votes.
4. **Dummy rows count:** Should match regions with suppressed `***` values.

**Edge case — 2017 `Non indicata`:** `Non indicata` has `Scelte_valide = NA` in the raw data (empty cell). Skip this region in sum comparisons rather than flagging a mismatch.

---

## 5. Code Patterns That Work

### Reading the files robustly:
```python
# Read raw lines, not directly with pandas
with open(fpath, 'r', encoding='utf-8-sig') as f:
    raw_lines = [line.rstrip('\n') for line in f.readlines()]
raw_lines = [l for l in raw_lines if l.strip()]

# Handle 2018 merged header
if raw_lines[4].startswith('della Padania') or (len(raw_lines) > 5 and 'della Padania' in raw_lines[4]):
    h1, h2 = raw_lines[3].split(';'), raw_lines[4].split(';')
    header = h1[:-1] + h2
    data_start = 5
else:
    header = raw_lines[3].split(';')
    data_start = 4

# Drop trailing empty col
header = [h for h in header if h.strip()] or header[:-1]  # careful: some party names have spaces
```

### Cleaning numbers:
```python
def clean_italian_number(s):
    """Convert Italian-formatted number string to integer."""
    return (
        s.strip()
        .replace('.', '', regex=False)
        .replace('***', np.nan)
    )
```

### Verification:
```python
# Never compare with pd.NA directly using != — use pd.notna()
if pd.notna(expected) and pd.notna(computed):
    assert expected == computed, f"{region}: {expected} != {computed}"
elif pd.isna(expected) and pd.isna(computed):
    pass  # both NA = acceptable
else:
    raise ValueError(f"Mismatch: expected={expected}, computed={computed}")
```

---

## 6. Data Flow Summary

```
input_files/
  DUEXM2015tab_02_01_.csv     ─┐
  DUEXM2016tab_02_01_.csv     ─┤
  ...                          ├─→ process_all.py ─→ output_files/
  DUEXM2025tab_02_01_.csv     ─┘       │               *_unpivoted.csv
                                        │
                                        ├─→ merged_data/
                                        │     duex1000_merged_2015_2025.csv  (79 party names)
                                        │
                                        └─→ normalize_parties.py ─→ merged_data/
                                                                    duex1000_merged_2015_2025_normalized.csv
                                                                    (51 canonical party names)
```

**Key transformations applied per file:**
1. Skip metadata rows (lines 0–2)
2. Handle 2018 multi-line header
3. Parse header → detect simple vs standard format
4. Parse data rows (stop at footnote rows)
5. Extract `TOTALE` row for verification, then discard
6. Melt party columns into long format
7. Clean Italian number formatting (strip dots, convert `***` to NA)
8. Compute suppressed differences → add dummy rows
9. Verify region sums and total
10. Write clean CSV

---

## 7. Recommended Future Improvements

- **Expand to earlier years:** The `tab_02_01` convention may extend before 2015. The "simple" format likely applies to even earlier years.
- **Integration with ISTAT data:** The `Numero totale contribuenti` column represents the total taxpayer base per region — useful for calculating participation rates when joined with population data.
- **Automated sanity checks:** Flag years where the total suppressed votes exceed a threshold (e.g., >0.1% of total), which may indicate a processing error rather than legitimate suppression.
- **Semantic version of the merged dataset:** Tag each release with the date range and number of normalized parties for reproducibility.
- **Fuzzy matching fallback:** Add a fuzzy name matcher to `normalize_parties.py` to flag potential new variants when processing future years.

---

*Written 2026-05-30 after processing 11 years (2015–2025) of Italian Due per Mille data.*

*Party normalization added 2026-05-30: 79 names → 51 canonical names (see sections 3.7, 3.9).*
