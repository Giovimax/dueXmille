# Due per Mille — Data Processing Recap

## 1. Data Source

The files come from **"Analisi statistiche - Due per mille"** — the Italian tax allocation system
where taxpayers can designate **2 ‰ (0.2%)** of their income tax to a political party of their choice.

| Source field | Value |
|---|---|
| **Dataset** | Ripartizione regionale delle scelte per partito politico |
| **Declaration years** | 2015–2025 (tax years 2014–2024) |
| **Original source** | Italian government / Ministry of Economy |
| **Files processed** | 11 CSV files, one per year: `DUEXM{YYYY}tab_02_01_.csv` |

---

## 2. File Formats

Two distinct formats were found across years:

### Format A: Simple (2015–2016)
No `Scelte valide` / `Totale contribuenti` columns. Just region name + party votes.

| Year | Regions | Parties | Notes |
|------|---------|---------|-------|
| 2015 | 22 (incl. `Non residenti` + `TOTALE`) | 19 | Header typo: `Venero` (should be `Veneto`); split Trentino into Trento/Bolzano |
| 2016 | 20 (incl. `TOTALE`) | 21 | Header typo: `Friulia` (should be `Friuli`); party names padded with spaces |

### Format B: Standard (2017–2025)
Columns: `Regioni`, `Scelte valide`, `Numero totale contribuenti`, then party columns.

| Year | Regions | Parties | Notes |
|------|---------|---------|-------|
| 2017 | 21 (incl. `Non indicata` + `TOTALE`) | 27 | — |
| 2018 | 21 | 27 | Header **split across 2 rows** (merged in processing) |
| 2019 | 21 | 22 | — |
| 2020 | 21 | 27 | — |
| 2021 | 21 | 30 | — |
| 2022 | 21 | 29 | — |
| 2023 | 21 | 29 | — |
| 2024 | 21 | 29 | — |
| 2025 | 21 | 30 | Column name: `Numero totale contribuenti*` (with asterisk) |

---

## 3. Data Quality Issues & Fixes Applied

### 3.1 Suppressed Values (`***`)
Cells with values **< 10** are replaced with `***` for privacy (per footnote in source files).
When a single suppressed value exists, the next smallest value in that column is also suppressed.
Total suppressed votes across all years: **~1,500**, comprising **40 dummy rows**.

**Handling:**
- `***` → `NaN` in the `Voti` column
- A dummy row with `Partito = "Dati oscurati (***)"` is added for each affected region
- The dummy row captures the exact difference between `Scelte valide` and the sum of known party votes
- This ensures **region totals exactly match** the `Scelte valide` column

### 3.2 Region Name Inconsistencies

| As found in source | Corrected to | Year(s) |
|---|---|---|
| `Venero` | `Veneto` | 2015 (source typo) |
| `Friulia Venezia Giulia` | `Friuli Venezia Giulia` | 2016 (source typo) |
| `Trentino Alto Adige (P.A. Trento)` | `Trentino Alto Adige` | 2015 (split county) |
| `Trentino Alto Adige (P.A. Bolzano)` | `Trentino Alto Adige` | 2015 (split county) |
| `Non residenti` | `Non indicata` | 2015 (harmonized label) |

### 3.3 Column Name Inconsistencies

| As found | Standardized to | Years |
|---|---|---|
| `Numero totale contribuenti` | `Totale_contribuenti` | 2017–2024 |
| `Numero totale contribuenti*` | `Totale_contribuenti` | 2025 |
| `Scelte valide` | `Scelte_valide` | all standard-format years |

### 3.4 2018: Multi-line Header
The 2018 header is split across **2 rows** in the raw CSV (row 3 has 13 columns, row 4 has 19 columns). These were merged into a single header line.

### 3.5 Party Name Inconsistencies
Party names vary across years due to typos, spacing/punctuation differences, case inconsistencies,
and genuine party renames. **79 distinct names** were found in the merged file, of which
**28 were variants of the same 19 parties**.

**Fix applied:** `normalize_parties.py` maps all 79 names to **51 canonical names**.
See the [full normalization table](#pick-nick-party-name-normalization-map) in the technical notes.

**Key groups normalized:**

| Canonical name | Variants merged | Issue |
|---|---|---|
| `Fratelli d'Italia` | `Alleanza Nazionale` (no hyphen), `- Alleanza Nazionale` (hyphen), `d'ltalia` (typo) | Punctuation + typo |
| `Partito Autonomista Trentino Tirolese` | `PATT - ...`, `...Titolese` (typo) | Abbrev + typo |
| `Stella Alpina` | `Movimento Stella Alpina` | Prefix removal |
| `Sudtiroler Volkspartei` | `SVP - ...` | Abbreviation |
| `Articolo 1 - Movimento Democratico e Progressista` | No hyphen, hyphen-without-space | Punctuation |
| `Nuovo Centro Destra` | `Nuovo Centrodestra` | Orthography |
| `Movimento Politico Forza Italia` | `Movimento politico` (lowercase `p`) | Case |
| `Democrazia Solidale - DemoS` | `Demo. S`, `Demo.S` (period variants) | Punctuation |
| `IDEA - Identita' e Azione` | `Idea Identita'`, `- popolo e liberta'`, `DEA` (typo) | Case + typo |
| `Lega Nord per l'Indipendenza della Padania` | lowercase `indipendenza`, `della Padania` (2018 artifact) | Case + processing bug |
| `Partito della Rifondazione Comunista` | `- Sinistra Europea`, `-Sinistra Europea` | Punctuation |
| `Sinistra Italiana` | `Sinistra Ecologia Liberta'` (SEL rename) | Party rename (2018) |
| `Europa Verde-Verdi` | `Federazione dei Verdi` | Party rename (2022) |
| `Movimento Associativo Italiani all'Estero - MAIE` | Without `- MAIE` suffix | Abbreviation |
| `UDC - Unione di Centro` | `Unione di Centro`, `Unione di centro` | Abbrev + case |

**Not merged (intentionally separate parties):**
- `Azione` vs `IDEA - Identita' e Azione` — coexist as separate columns in 2021–2022
- `Lega Nord per l'Indipendenza della Padania` vs `Lega per Salvini Premier` — coexist 2019–2025
- `Partito della Rifondazione Comunista` vs `Sinistra Italiana` — coexist 2020–2021
- `Popolari per l'Italia`, `Centro Democratico`, `Alternativa Popolare`, etc. — genuinely distinct

### 3.6 Year-Specific Quirks
- **2015**: Trentino is split into two separate rows (P.A. Trento + P.A. Bolzano) — they are merged into one `Trentino Alto Adige` in the output.
- **2015–2016**: No `Scelte valide` / `Totale contribuenti` data available, so these columns are `NaN` in the merged file.
- **2018**: `Non indicata` has actual votes (23 total), unlike other years where it's always 0.

---

## 4. Output Files

### 4.1 Per-Year Unpivoted Files
`output_files/DUEXM{YYYY}tab_02_01__unpivoted.csv`

Each file contains:
- **Columns**: `Regioni`, `Scelte_valide` (if available), `Totale_contribuenti` (if available), `Partito`, `Voti`
- **No TOTALE row** (removed; verified against it)
- **`***` → `NaN`**, with `Dati oscurati (***)` dummy rows

### 4.2 Merged Files

#### Raw merged (before party normalization)
`merged_data/duex1000_merged_2015_2025.csv`

| Property | Value |
|---|---|
| **Rows** | 6,128 |
| **Columns** | `Anno`, `Regioni`, `Partito`, `Voti`, `Scelte_valide`, `Totale_contribuenti` |
| **Years** | 2015 → 2025 (11 years) |
| **Regions** | 21 (all corrected, harmonized) |
| **Unique parties** | 79 (varies by year as parties merge/rename) |
| **NaN values** | 311 (all originally `***`) |
| **Dummy rows** | 40 (`Dati oscurati (***)`) |

#### Normalized merged (with party name harmonization)
`merged_data/duex1000_merged_2015_2025_normalized.csv`

| Property | Value |
|---|---|
| **Rows** | 6,128 |
| **Columns** | `Anno`, `Regioni`, `Partito`, `Voti`, `Scelte_valide`, `Totale_contribuenti` |
| **Years** | 2015 → 2025 (11 years) |
| **Regions** | 21 (all corrected, harmonized) |
| **Unique parties** | **51** (down from 79 — 28 variants normalized) |
| **NaN values** | 311 (unchanged) |
| **Dummy rows** | 40 (unchanged) |

---

## 5. Verification Protocol

Every per-year file underwent verification before being saved:

1. **Per-region sum check**: Sum of all party votes (including dummy) = `Scelte_valide` for that region
2. **Overall sum check**: Sum of all region votes = the original `TOTALE` row's `Scelte_valide`
3. **`Non indicata` check**: Ensured no unexpected votes in the `Non indicata` residual category
4. **For 2015–2016**: Only check 3 was possible (no `Scelte_valide` column available)

All 11 files passed all applicable checks ✅

---

## 6. Processing Scripts

### `process_all.py`
Handles all format variations automatically:
- Detects format (simple vs. standard) by scanning column headers
- Handles multi-line headers (2018)
- Cleans number formatting (`.` as thousands separator)
- Suppresses `***` → `NaN` with dummy rows
- Normalizes region and column names
- Runs verification before writing output
- Generates summary report

Re-run with: `python3 process_all.py`

### `normalize_parties.py`
Post-processing script that normalizes party names in the merged file:
- Contains a manual mapping of 28 variant names → canonical names
- Reads `duex1000_merged_2015_2025.csv`
- Writes `duex1000_merged_2015_2025_normalized.csv`
- Verifies region sums still match `Scelte_valide` after normalization

Run separately after `process_all.py`: `python3 normalize_parties.py`
