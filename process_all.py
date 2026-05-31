#!/usr/bin/env python3
"""
Process all DUEXM Due per Mille CSV files into unpivoted normal form.

Handles multiple year-specific formats:
  - 2015-2016: no Scelte valide / Numero totale contribuenti columns
  - 2018: header split across 2 rows
  - 2017, 2019-2025: standard format with id columns

Outputs: output_files/DUEXM{year}tab_02_01__unpivoted.csv
"""

import pandas as pd
import numpy as np
from pathlib import Path

INPUT_DIR = Path("input_files")
OUTPUT_DIR = Path("output_files")
OUTPUT_DIR.mkdir(exist_ok=True)

files = sorted(INPUT_DIR.glob("DUEXM*.csv"))
# Filter out Zone.Identifier files
files = [f for f in files if "Zone" not in f.name]

print(f"Found {len(files)} files to process\n")

results = []

for fpath in files:
    year_str = fpath.stem.split("tab")[0].replace("DUEXM", "")
    year = int(year_str)

    print(f"{'='*70}")
    print(f"Processing: {fpath.name} (year {year})")
    print(f"{'='*70}")

    # Read raw lines to handle different formats
    with open(fpath, 'r', encoding='utf-8-sig') as f:
        raw_lines = [line.rstrip('\n') for line in f.readlines()]

    # Remove empty lines
    raw_lines = [l for l in raw_lines if l.strip()]

    # Lines 0-2 are metadata, line 3 starts the header (or header spans lines 3+4 for 2018)
    header_start = 3
    header_lines = [raw_lines[header_start]]

    # Detect 2018-style: header split across 2 rows
    # In 2018, line 3 has 'Regioni' and first 12 party cols; line 4 has continuation
    if year == 2018:
        # Merge header rows
        h1 = raw_lines[header_start]
        h2 = raw_lines[header_start + 1]
        # h1 ends with 'Lega Nord per l'Indipendenza' and h2 starts with 'della Padania'
        # The last col of h1 is empty; merge by taking first n-1 cols from h1, then all of h2
        h1_parts = h1.split(';')
        h2_parts = h2.split(';')
        merged = h1_parts[:-1] + h2_parts
        merged_str = ';'.join(merged)
        header_lines = [merged_str]
        data_start = header_start + 2  # data starts at line 5
    else:
        data_start = header_start + 1  # data starts at line 4

    # Parse header
    header_parts = header_lines[0].split(';')
    # Drop trailing empty column if present
    if header_parts[-1] == '':
        header_parts = header_parts[:-1]

    # Detect format
    has_id_cols = ('Scelte valide' in header_parts and 
                   any('contribuenti' in c.lower() for c in header_parts))

    if has_id_cols:
        # Format: Regioni, Scelte valide, Numero totale contribuenti, [parties...]
        id_cols = ['Regioni', 'Scelte valide']
        # Find the contribuenti column
        for c in header_parts:
            if 'contribuenti' in c.lower():
                id_cols.append(c)
                break
        party_cols = [c for c in header_parts if c not in id_cols]
        print(f"  Format: standard (id_cols={id_cols}, parties={len(party_cols)})")
    else:
        # Format: Regioni, [parties...], (no Scelte valide / contribuenti)
        id_cols = ['Regioni']
        party_cols = [c for c in header_parts if c != 'Regioni']
        print(f"  Format: simple (no id columns, parties={len(party_cols)})")

    # Parse data rows
    data_rows = []
    for line in raw_lines[data_start:]:
        parts = line.split(';')
        region = parts[0]

        # Stop at footnote rows
        if region.startswith(('La metodologia', '* Dato')):
            break

        # Pad to match header length (ignore trailing empty cells beyond our cols)
        if len(parts) > len(header_parts):
            parts = parts[:len(header_parts)]

        data_rows.append(parts)

    # Build DataFrame
    all_cols = header_parts  # same as id_cols + party_cols
    df = pd.DataFrame(data_rows, columns=all_cols)
    df = df.apply(lambda col: col.str.strip() if col.dtype == 'object' else col)

    print(f"  Raw rows: {len(df)}")

    # Separate TOTALE row
    if 'TOTALE' in df['Regioni'].values:
        totale_row_data = df[df['Regioni'] == 'TOTALE'].iloc[0]
        df_regions = df[~df['Regioni'].isin(['TOTALE'])].copy()
    else:
        totale_row_data = None
        df_regions = df.copy()

    n_regions = len(df_regions)
    print(f"  Regions: {n_regions}")

    # Melt/unpivot
    df_melted = df_regions.melt(
        id_vars=id_cols,
        var_name='Partito',
        value_name='Voti'
    )

    # Clean: remove dots (thousands separators in Italian numbers)
    # Also strip spaces from party names
    df_melted['Partito'] = df_melted['Partito'].str.strip()

    # Clean Voti: replace *** with NaN, remove dots
    df_melted['Voti'] = (
        df_melted['Voti']
        .str.strip()
        .str.replace('.', '', regex=False)
        .replace('***', pd.NA)
        .replace('', pd.NA)
    )
    df_melted['Voti'] = pd.to_numeric(df_melted['Voti'], errors='coerce').astype('Int64')

    # Clean id columns: same treatment for dots
    for col in id_cols[1:]:  # skip 'Regioni'
        df_melted[col] = (
            df_melted[col]
            .str.strip()
            .str.replace('.', '', regex=False)
        )
        df_melted[col] = pd.to_numeric(df_melted[col], errors='coerce').astype('Int64')

    # Compute suppressed differences per region
    region_known_sum = df_melted.groupby('Regioni')['Voti'].sum()

    if len(id_cols) >= 2:
        region_scelte = df_melted[['Regioni', id_cols[1]]].drop_duplicates().set_index('Regioni')[id_cols[1]]
    else:
        # No Scelte valide column — region total = sum of known votes (no dummy needed)
        region_scelte = region_known_sum

    diff = (region_scelte - region_known_sum)

    # Create dummy rows only for positive differences
    dummy_rows = []
    for reg in diff.index:
        d = diff[reg]
        if pd.notna(d) and d > 0:
            dummy_row = {'Regioni': reg, 'Partito': 'Dati oscurati (***)', 'Voti': d}
            for col in id_cols[1:]:
                dummy_row[col] = region_scelte[reg] if col == id_cols[1] else df_melted[df_melted['Regioni'] == reg][col].iloc[0]
            dummy_rows.append(dummy_row)

    if dummy_rows:
        print(f"  Regions with suppressed data: {len(dummy_rows)}")
        for dr in dummy_rows:
            print(f"    {dr['Regioni']:30s} → {dr['Voti']} votes")

    df_dummy = pd.DataFrame(dummy_rows)
    if len(dummy_rows) > 0:
        df_final = pd.concat([df_melted, df_dummy], ignore_index=True)
    else:
        df_final = df_melted.copy()

    df_final = df_final.sort_values(['Regioni', 'Partito']).reset_index(drop=True)

    # ============================================================
    # VERIFICATION
    # ============================================================
    print(f"\n  --- Verification ---")

    region_errors = 0
    if len(id_cols) >= 2:
        region_totals = df_final.groupby('Regioni')['Voti'].sum()
        region_expected = df_final[['Regioni', id_cols[1]]].drop_duplicates().set_index('Regioni')[id_cols[1]]
        for reg in region_expected.index:
            if reg in ['TOTALE']:
                continue
            exp = region_expected[reg]
            comp = region_totals[reg]
            if pd.isna(exp):
                # No expected value (e.g. Non indicata without Scelte valide) — skip
                continue
            if pd.notna(exp) and pd.notna(comp):
                if exp != comp:
                    region_errors += 1
                    print(f"    ❌ {reg}: expected={exp}, got={comp}")
        if region_errors == 0:
            n_checked = sum(1 for r in region_expected.index if r != 'TOTALE' and pd.notna(region_expected[r]))
            print(f"    ✅ Region sums: all {n_checked} regions match")
        else:
            print(f"    ❌ Region sums: {region_errors} mismatches")
    else:
        print(f"    ⚠ No Scelte valide column — skipping region sum check")

    # Overall: sum ALL regions (Including Non indicata/Non residenti)
    if totale_row_data is not None and len(id_cols) >= 2:
        totale_scelte = str(totale_row_data[id_cols[1]]).replace('.', '')
        totale_scelte = pd.to_numeric(totale_scelte, errors='coerce')
        overall_sum = df_final['Voti'].sum()
        overall_ok = overall_sum == totale_scelte

        print(f"    Sum all regions: {overall_sum:>8,}")
        print(f"    TOTALE value:    {totale_scelte:>8,}")
        print(f"    Overall match:   {'✅' if overall_ok else '❌'}")

        if not overall_ok:
            overall_sum_no_na = df_final.dropna(subset=['Voti'])['Voti'].sum()
            print(f"    Sum (no NA):     {overall_sum_no_na:>8,}")
    else:
        overall_ok = region_errors == 0

    # Non indicata / Non residenti check
    for excl_name in ['Non indicata', 'Non residenti']:
        if excl_name in df_final['Regioni'].values:
            non_ind_sum = df_final[df_final['Regioni'] == excl_name]['Voti'].sum()
            print(f"    {excl_name} sum: {non_ind_sum}")

    # ============================================================
    # Write output
    # ============================================================
    out_name = fpath.stem.replace('tab_02_01_', 'tab_02_01_unpivoted') + '.csv'
    # Or simpler: just append _unpivoted
    out_name = fpath.stem + '_unpivoted.csv'
    out_path = OUTPUT_DIR / out_name

    if overall_ok and region_errors == 0:
        df_final.to_csv(out_path, index=False)
        print(f"\n  ✅ Written: {out_path}")
        results.append((year, len(df_final), True))
    else:
        print(f"\n  ❌ CHECKS FAILED — not written. Debugging needed.")
        results.append((year, len(df_final), False))

    print()

# Summary
print(f"\n{'='*70}")
print("SUMMARY")
print(f"{'='*70}")
print(f"{'Year':>6}  {'Rows':>6}  {'Status':>10}")
print("-" * 28)
for year, nrows, ok in results:
    status = "✅ PASS" if ok else "❌ FAIL"
    print(f"{year:>6}  {nrows:>6}  {status:>10}")
print("-" * 28)
all_ok = all(r[2] for r in results)
print(f"\n{'All files processed successfully!' if all_ok else 'Some files failed!'}")
print(f"Output directory: {OUTPUT_DIR.resolve()}")
