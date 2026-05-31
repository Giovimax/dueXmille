# Bump Chart — Top 10 Partiti Due per Mille (2015–2025)

## Obiettivo

Bump chart **v2** — visualizzazione in stile data journalism che mostra la **top 10 dei partiti** per ogni anno (2015–2025) in base ai voti nazionali del **2‰**, con:
- **Rank 1 in alto**, Y-invertita
- **Nessuna etichetta sui nodi** — solo etichette a fine linea
- **Linee spline cubiche monotone** (PCHIP) per traiettorie morbide
- **Etichette in-line a destra** con nome abbreviato + percentuale finale
- **Leader line** per partiti con rank spostato o terminati prima del 2025

## Struttura del progetto

```
bump_chart/
├── code/
│   └── bump_chart.py          # Script principale (v2 — refactored)
├── docs/
│   └── RECAP.md               # Questo documento
├── output/
│   ├── bump_chart_top10_2015_2025.png   # PNG 300 DPI (~1.5 MB)
│   └── bump_chart_top10_2015_2025.svg   # SVG vettoriale (~480 KB)
```

## Dati di partenza

- **File**: `merged_data/duex1000_merged_2015_2025_normalized.csv` (6.128 righe)
- **Partiti**: 51 canonici (dopo normalizzazione da 79 varianti)
- **Anni**: 2015 → 2025 (11 anni)
- **Regioni**: 21 (aggregate a livello nazionale)
- **Metadati**: `Anno`, `Regioni`, `Partito`, `Voti`, `Scelte_valide`, `Totale_contribuenti`

## Metodologia v2

1. **Caricamento** del file normalizzato.
2. **Filtraggio**: `Dati oscurati (***)` esclusi dal ranking ma inclusi nel denominatore.
3. **Aggregazione nazionale**: somma voti per anno e partito.
4. **Percentuale**: `Voti / Totale_nazionale * 100`.
5. **Ranking**: per anno, rank 1 = più voti.
6. **Ever top-10**: ogni partito mai entrato in top 10 in almeno un anno viene tracciato (19 partiti).
7. **Smooth curves**: `PchipInterpolator` (monotone cubic spline) con 200 punti per curva.
8. **Glow effect**: linea spessa trasparente dietro ogni tracciato per profondità.
9. **Nessuna etichetta sui nodi**: i pallini dati rimangono, ma senza testo.
10. **Etichette a fine linea**: posizionate a destra del 2025 (o anno finale), con anti-overlap greedy bottom-to-top. Leader line se il rank viene spostato o se il partito termina prima del 2025.
11. **Short names**: nomi partito abbreviati dove necessario (es. "Lega Nord", "Rifondazione Comunista", "Forza Italia").
12. **Path effects**: contorno bianco sulle etichette per leggibilità.
13. **Output**: PNG 300 DPI + SVG vettoriale.

## Novità della v2

| Aspetto | v1 (originale) | v2 (refactored) |
|---------|---------------|-----------------|
| Etichette | Su ogni nodo (caotico) | Solo a fine linea, no overlap |
| Linee | Segmenti retti angolosi | Spline cubiche monotone lisce |
| Palette | Sequenziale base | 20 colori ad alto contrasto curati |
| Legenda | Laterale, occupa spazio | Eliminata — etichette dirette |
| Leader line | Assente | Per partiti spostati o storici |
| Path effects | Nessuno | Contorno bianco su etichette |
| Aspetto | 22×11 | 24×11 (più largo per etichette) |
| Font | Default | Tentativo Inter → DejaVu Sans |

## Ambiente

L'ambiente conda `bump_chart` contiene:

| Pacchetto | Versione |
|-----------|----------|
| python    | 3.12 |
| pandas    | latest |
| matplotlib | latest |
| scipy     | ≥ 1.10 (per PchipInterpolator) |

```bash
# Creazione ambiente
mamba create -n bump_chart python=3.12 pandas matplotlib scipy seaborn -y

# Esecuzione
mamba run -n bump_chart python bump_chart/code/bump_chart.py
```

## Classifica Finale 2025

| # | Partito | % |
|---|---------|---|
| 1 | Partito Democratico | 28.55% |
| 2 | Fratelli d'Italia | 19.66% |
| 3 | Movimento Cinque Stelle | 12.31% |
| 4 | Europa Verde-Verdi | 6.29% |
| 5 | Sinistra Italiana | 5.96% |
| 6 | Lega per Salvini Premier | 3.93% |
| 7 | Più Europa | 3.23% |
| 8 | Azione | 2.99% |
| 9 | Italia Viva | 2.50% |
| 10 | Forza Italia | 2.01% |

### Storici (ex top-10, non in top-10 nel 2025)

| # max | Partito | Ultimo anno | % finale |
|-------|---------|-------------|----------|
| 2 | Lega Nord | 2025 | 1.80% |
| 3 | Rifondazione Comunista | 2021 | 4.03% |
| 9 | Articolo 1 - MDP | 2023 | 2.27% |
| 9 | Italexit per l'Italia | 2022 | 3.05% |
| 10 | Possibile | 2025 | 1.22% |
| 10 | SVP | 2025 | 1.09% |
| 10 | PSI | 2025 | 0.88% |
| 10 | Centro Dem. | 2025 | 0.82% |
| 9 | NCD | 2017 | 1.06% |

## Trend principali

- **PD** domina tutti gli 11 anni: dal 53.87% (2015) al 28.55% (2025), calo progressivo ma sempre primo.
- **Fratelli d'Italia** in forte ascesa: #5 (5.10%) nel 2015 → #2 (19.66%) nel 2025.
- **Lega**: il ramo "Lega Nord" cala dal 12.57% (2015) all'1.80% (2025), mentre "Lega Salvini" emerge al 17.14% (2018) scendendo al 3.93% (2025).
- **M5S**: assente fino al 2022, irrompe al #3 dal 2023 con il 10–12%.
- **Forza Italia**: declino lento da #4 (5.49%) a #10 (2.01%).
- **Europa Verde-Verdi** e **Sinistra Italiana** mantengono posizioni stabili top 5-6.

## Palette colori

20 colori professionali ad alto contrasto, nessuna ambiguità percettiva:

| Partito | Colore |
|---------|--------|
| PD | `#E63946` Rosso |
| FdI | `#1D3557` Blu notte |
| M5S | `#2A9D8F` Verde acqua |
| Lega Salvini | `#E9C46A` Oro |
| Lega Nord | `#F4A261` Arancione |
| Sinistra Italiana | `#A8DADC` Azzurro |
| Europa Verde | `#457B9D` Blu acciaio |
| Forza Italia | `#D9BF77` Sabbia |
| Rifondazione | `#6D597A` Malva |
| Italia Viva | `#B56576` Rosa |
| Più Europa | `#4A8FE4` Blu brillante |
| Azione | `#E56B55` Corallo |
| Articolo 1 | `#52B788` Verde |
| Possibile | `#7B2D8E` Viola |
| PSI | `#9C6644` Marrone |
| Centro Dem. | `#5C80BC` Blu ardesia |
| NCD | `#D4A373` Abbronzato |
| SVP | `#6A994E` Verde foresta |
| Italexit | `#BC6C25` Ambra |
| (riserva) | `#8E9AAF` Grigio-blu |

## File di output

| File | Descrizione |
|------|-------------|
| `output/bump_chart_top10_2015_2025.png` | PNG 6600×3170 px, 300 DPI |
| `output/bump_chart_top10_2015_2025.svg` | SVG vettoriale scalabile |

## Esecuzione

```bash
cd ~/Projects/cinqueXmille
mamba run -n bump_chart python bump_chart/code/bump_chart.py
```

---

*Generato il 2026-05-31 | v2 — bump chart refactored | Dati: MEF Analisi statistiche Due per Mille*
