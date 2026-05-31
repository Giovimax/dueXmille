# dueXmille

Data processing and analysis pipeline for the Italian "Due per mille" regional allocations by political party (2015-2025).

The source of the data can be accessed here: https://www1.finanze.gov.it/finanze/2xmille/public/index.php?tree=2025AADUEXM0201

## What this repository contains

- Raw yearly source CSVs in input_files/
- Unpivoted yearly outputs in output_files/
- Merged datasets in merged_data/
- Processing scripts:
  - process_all.py
  - normalize_parties.py
- Bump chart code and outputs in bump_chart/

## Data scope

The CSV data in this repository are aggregate regional counts (no person-level records).

Source context and technical details are documented in:
- RECAP.md
- TECHNICAL_NOTES.md
- bump_chart/docs/RECAP.md

## Quick start

1) Create and activate a Python environment.
2) Install dependencies:

```bash
pip install -r requirements.txt
```

3) Build yearly unpivoted files and merged outputs:

```bash
python process_all.py
python normalize_parties.py
```

4) Build the bump chart outputs:

```bash
python bump_chart/code/bump_chart.py
```

## Repository policy

- The folder .pi/ is intentionally ignored (local tooling workspace).
- Windows metadata artifacts (*Zone.Identifier*) are ignored.
- CSV datasets are intentionally versioned in this repository.

## Notes on reuse

Please verify source-data redistribution terms from the original publisher before downstream republication.
