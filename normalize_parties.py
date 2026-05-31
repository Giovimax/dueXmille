#!/usr/bin/env python3
"""
Normalize party names in the merged dataset.

Groups equivalent party names (typos, spacing, punctuation variants)
and maps them to canonical names.

Creates: merged_data/duex1000_merged_2015_2025_normalized.csv
"""

import pandas as pd
from pathlib import Path

# === PARTY NAME NORMALIZATION MAP ===
# Maps each variant → canonical name
# Groups are determined by:
#   - Same party across years (never coexist in same year)
#   - Obvious typos/OCR errors in source files

PARTY_NORMALIZATION = {
    # 1. Fratelli d'Italia (multiple naming conventions)
    "Fratelli d'Italia Alleanza Nazionale": "Fratelli d'Italia",
    "Fratelli d'Italia - Alleanza Nazionale": "Fratelli d'Italia",
    "Fratelli d'ltalia - Alleanza Nazionale": "Fratelli d'Italia",  # typo: ltalia → Italia

    # 2. Partito Autonomista Trentino Tirolese
    "PATT - Partito Autonomista Trentino Tirolese": "Partito Autonomista Trentino Tirolese",
    "Partito Autonomista Trentino Titolese": "Partito Autonomista Trentino Tirolese",  # typo: Titolese → Tirolese

    # 3. Stella Alpina
    "Movimento Stella Alpina": "Stella Alpina",

    # 4. SVP
    "SVP - Sudtiroler Volkspartei": "Sudtiroler Volkspartei",

    # 5. Rifondazione Comunista
    "Partito della Rifondazione Comunista-Sinistra Europea": "Partito della Rifondazione Comunista",
    # Note: "Partito della Rifondazione Comunista - Sinistra Europea" is kept as-is
    # because in 2020-2021 it coexists with Sinistra Italiana (different party)
    # and in 2015-2016 it coexists with Sinistra Ecologia Liberta'. 
    # But actually: "Partito della Rifondazione Comunista - Sinistra Europea" 
    # in 2015-2016 and 2020-2021 vs "Partito della Rifondazione Comunista" in 2018-2019
    # Never coexist → same party, just abbreviated name.
    "Partito della Rifondazione Comunista - Sinistra Europea": "Partito della Rifondazione Comunista",

    # 6. Articolo 1
    "Articolo 1 Movimento Democratico e Progressista": "Articolo 1 - Movimento Democratico e Progressista",
    "Articolo 1- Movimento Democratico e Progressista": "Articolo 1 - Movimento Democratico e Progressista",

    # 7. Nuovo Centrodestra
    "Nuovo Centrodestra": "Nuovo Centro Destra",

    # 8. Forza Italia (case difference)
    "Movimento politico Forza Italia": "Movimento Politico Forza Italia",

    # 9. Democrazia Solidale (hyphen/period spacing)
    "Democrazia Solidale - Demo. S": "Democrazia Solidale - DemoS",
    "Democrazia Solidale - Demo.S": "Democrazia Solidale - DemoS",

    # 10. IDEA / DEA (party naming evolution)
    "Idea Identita' e Azione": "IDEA - Identita' e Azione",
    "IDEA - Identita' e Azione - popolo e liberta'": "IDEA - Identita' e Azione",
    "DEA - Identita' e Azione - popolo e liberta'": "IDEA - Identita' e Azione",

    # 11. Italia dei Valori (case)
    "Italia Dei Valori": "Italia dei Valori",

    # 12. Lega Nord (case)
    "Lega Nord per l'indipendenza della Padania": "Lega Nord per l'Indipendenza della Padania",

    # 13. Noi con l'Italia (case)
    "Noi con L'Italia": "Noi con l'Italia",

    # 14. UDC (capitalization variations)
    "Unione di Centro": "UDC - Unione di Centro",
    "UDC - Unione di centro": "UDC - Unione di Centro",

    # 15. MAIE (with/without acronym)
    "Movimento Associativo Italiani all'Estero": "Movimento Associativo Italiani all'Estero - MAIE",

    # 16. La Puglia (accent case)
    "Movimento La Puglia in piu'": "Movimento La Puglia in Piu'",

    # 17. 2018 processing artifact
    "della Padania": "Lega Nord per l'Indipendenza della Padania",

    # 18. Sinistra — party rename (SEL became Sinistra Italiana)
    "Sinistra Ecologia Liberta'": "Sinistra Italiana",

    # 19. Verdi — party rename
    "Federazione dei Verdi": "Europa Verde-Verdi",
}

# Parties that are intentionally separate (not to be normalized)
# - Azione vs IDEA: coexist in 2021-2022 → different parties
# - Lega Nord per l'Indipendenza della Padania vs Lega per Salvini Premier: coexist → different parties
# - Rifondazione Comunista vs Sinistra Ecologia/Sinistra Italiana: coexist → different parties


def main():
    merged_path = Path("merged_data/duex1000_merged_2015_2025.csv")
    output_path = Path("merged_data/duex1000_merged_2015_2025_normalized.csv")

    print(f"Reading {merged_path}...")
    df = pd.read_csv(merged_path)

    original_count = df['Partito'].nunique()
    print(f"Original unique parties: {original_count}")

    # Count occurrences before normalization
    pre_counts = {}
    for variant, canonical in PARTY_NORMALIZATION.items():
        n = (df['Partito'] == variant).sum()
        if n > 0:
            pre_counts[variant] = n

    print(f"\nVariants to be normalized:")
    for variant in sorted(PARTY_NORMALIZATION.keys()):
        n = pre_counts.get(variant, 0)
        canonical = PARTY_NORMALIZATION[variant]
        if n > 0:
            arrow = "→" if variant != canonical else "="
            print(f"  {n:4d} rows: {variant} {arrow} {canonical}")
        else:
            print(f"  (not found): {variant}")

    # Apply normalization
    df['Partito'] = df['Partito'].replace(PARTY_NORMALIZATION)

    normalized_count = df['Partito'].nunique()
    print(f"\nNormalized unique parties: {normalized_count}")
    print(f"Reduced by: {original_count - normalized_count}")

    # Verification: all mapped parties should maintain region totals
    print(f"\nVerifying that region sums still match Scelte_valide...")
    errors = 0
    for (anno, regione), group in df.groupby(['Anno', 'Regioni']):
        scelte = group['Scelte_valide'].iloc[0]
        if pd.notna(scelte):
            sum_voti = group['Voti'].sum()
            if abs(sum_voti - scelte) > 0.001:
                print(f"  MISMATCH: {anno}, {regione}: sum={sum_voti}, scelte={scelte}")
                errors += 1

    if errors == 0:
        print("  All region sums match ✅")
    else:
        print(f"  {errors} mismatches found ❌")

    # Save
    df.to_csv(output_path, index=False)
    print(f"\nSaved to {output_path}")
    print(f"Rows: {len(df)}, Columns: {list(df.columns)}")


if __name__ == "__main__":
    main()
