#!/usr/bin/env python3
"""
Bump Chart: Top 10 Parties by National Vote Share (2015–2025)

Clean, elegant data-journalism style visualization with:
- No node labels — only end-of-line labels at 2025
- Smooth monotone cubic splines (PCHIP interpolation)
- High-contrast professional palette
- Wider aspect ratio, production-ready quality
"""

import sys
from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as patheffects
from matplotlib import rcParams
from scipy.interpolate import PchipInterpolator

# ── Paths ──────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = PROJECT_ROOT / "merged_data" / "duex1000_merged_2015_2025_normalized.csv"
OUTPUT_DIR = PROJECT_ROOT / "bump_chart" / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ── Typography ────────────────────────────────────────────────────────────
# Try to use Inter if available, fallback to Helvetica Neue / Arial
FONT_CANDIDATES = ["Inter", "Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"]
AVAILABLE_FONTS = {f.name for f in matplotlib.font_manager.fontManager.ttflist}
CHART_FONT = "DejaVu Sans"
for f in FONT_CANDIDATES:
    if f in AVAILABLE_FONTS:
        CHART_FONT = f
        break

rcParams["font.family"] = CHART_FONT
rcParams["font.size"] = 11

# ── 1. Load & prepare ─────────────────────────────────────────────────────
print("Loading data...")
df = pd.read_csv(DATA_PATH)

df_real = df[df["Partito"] != "Dati oscurati (***)"].copy()

# ── 2. Aggregate nationally ────────────────────────────────────────────────
party_yearly = (
    df_real.groupby(["Anno", "Partito"], as_index=False)["Voti"]
    .sum()
    .dropna(subset=["Voti"])
)

total_yearly = (
    df.groupby("Anno", as_index=False)["Voti"]
    .sum()
    .rename(columns={"Voti": "Totale_nazionale"})
)

party_yearly = party_yearly.merge(total_yearly, on="Anno")
party_yearly["Percentuale"] = party_yearly["Voti"] / party_yearly["Totale_nazionale"] * 100

# ── 3. Rank per year ──────────────────────────────────────────────────────
party_yearly["Rank"] = (
    party_yearly.groupby("Anno")["Voti"]
    .rank(method="dense", ascending=False)
    .astype(int)
)

# ── 4. Identify "ever top 10" parties ────────────────────────────────────
top10_each_year = party_yearly[party_yearly["Rank"] <= 10]
ever_top10_parties = sorted(top10_each_year["Partito"].unique())
print(f"Parties that ever made top 10: {len(ever_top10_parties)}")

bump_data = party_yearly[party_yearly["Partito"].isin(ever_top10_parties)].copy()
all_years = sorted(bump_data["Anno"].unique())

# Pivot for line drawing
rank_pivot = bump_data.pivot_table(
    index="Partito", columns="Anno", values="Rank", aggfunc="first"
)
pct_pivot = bump_data.pivot_table(
    index="Partito", columns="Anno", values="Percentuale", aggfunc="first"
)

# ── 5. Professional high-contrast palette ─────────────────────────────────
# Curated for max distinction — 20 colors for 19 ever-top-10 parties
PALETTE = [
    "#E63946",  # Strong red      — PD
    "#1D3557",  # Dark navy       — FdI
    "#2A9D8F",  # Teal            — M5S
    "#E9C46A",  # Gold            — Lega Salvini
    "#F4A261",  # Orange          — Lega Nord
    "#A8DADC",  # Light blue      — Sinistra Italiana
    "#457B9D",  # Steel blue      — Europa Verde
    "#D9BF77",  # Sand            — Forza Italia
    "#6D597A",  # Mauve           — Rifondazione
    "#B56576",  # Rose            — Italia Viva
    "#4A8FE4",  # Bright blue     — Più Europa
    "#E56B55",  # Coral           — Azione
    "#52B788",  # Green           — Articolo 1
    "#7B2D8E",  # Purple          — Possibile
    "#9C6644",  # Brown           — PSI
    "#5C80BC",  # Slate blue      — Centro Democratico
    "#D4A373",  # Tan             — Nuovo CD / Cambiamo
    "#6A994E",  # Forest green    — SVP
    "#BC6C25",  # Amber           — Italexit
    "#8E9AAF",  # Grey-blue       — Radicali / others
]

color_map = {party: PALETTE[i % len(PALETTE)] for i, party in enumerate(ever_top10_parties)}

# ── 6. Build smooth interpolation ─────────────────────────────────────────
def build_smooth_curve(years, ranks, n_points=200):
    """Build monotone cubic spline via PCHIP interpolation."""
    years_a = np.array(years, dtype=float)
    ranks_a = np.array(ranks, dtype=float)
    if len(years_a) < 2:
        return years_a, ranks_a
    interp = PchipInterpolator(years_a, ranks_a)
    x_smooth = np.linspace(years_a.min(), years_a.max(), n_points)
    y_smooth = interp(x_smooth)
    y_smooth = np.clip(y_smooth, 0.5, None)  # never go above rank 1
    return x_smooth, y_smooth


# ── 7. Plot — wider aspect ratio ──────────────────────────────────────────
fig, ax = plt.subplots(figsize=(24, 11))
fig.patch.set_facecolor("#FFFFFF")
ax.set_facecolor("#FFFFFF")

y_max = 11.5  # room for lines exiting top 10

# ── 8. Draw each party line ───────────────────────────────────────────────
# First pass: compute label positions for overlap detection
label_positions = {}  # party -> (x_label, y_label, text, color)

# We draw in order of final rank (2025) so top parties are on top visually
final_year = max(all_years)

# Order parties: those present in final year by rank, then historical ones
if final_year in rank_pivot.columns:
    final_order = rank_pivot[final_year].dropna().sort_values().index.tolist()
else:
    final_order = []

# Add historical parties not in final year
for p in ever_top10_parties:
    if p not in final_order:
        final_order.append(p)

# Draw lines
for party in final_order:
    color = color_map[party]
    years_with_data = rank_pivot.columns[rank_pivot.loc[party].notna()]
    years_list = list(years_with_data)
    ranks = rank_pivot.loc[party, years_with_data].values
    pcts = pct_pivot.loc[party, years_with_data].values

    if len(years_list) < 1:
        continue

    # Build smooth curve
    x_smooth, y_smooth = build_smooth_curve(years_list, ranks)

    # Line with subtle glow effect (draw thick faint line behind)
    ax.plot(
        x_smooth, y_smooth,
        color=color, linewidth=4.5, alpha=0.15, zorder=2,
        solid_joinstyle="round", solid_capstyle="round",
    )
    # Main line
    ax.plot(
        x_smooth, y_smooth,
        color=color, linewidth=2.8, alpha=0.9, zorder=3,
        solid_joinstyle="round", solid_capstyle="round",
    )

    # Data node markers (small circles)
    ax.scatter(
        years_list, ranks,
        color=color, s=70, edgecolors="white",
        linewidth=1.8, zorder=4, alpha=0.95,
    )

    # ── End-of-line label (final data point) ──────────────────────────────
    last_yr = years_list[-1]
    last_rank = ranks[-1]
    last_pct = pcts[-1]

    # Party name — use short display name for very long ones
    display_name = party
    # Shorten some known long names for cleaner labels
    shorten_map = {
        "Lega Nord per l'Indipendenza della Padania": "Lega Nord",
        "Partito della Rifondazione Comunista": "Rifondazione Comunista",
        "Articolo 1 - Movimento Democratico e Progressista": "Articolo 1 - MDP",
        "Movimento Politico Forza Italia": "Forza Italia",
        "Movimento Associativo Italiani all'Estero - MAIE": "MAIE",
        "Partito Autonomista Trentino Tirolese": "PATT",
        "Nuovo Centro Destra": "NCD",
        "Centro Democratico": "Centro Dem.",
        "Partito Socialista Italiano": "PSI",
        "Partito Democratico": "Partito Democratico",
        "Sinistra Ecologia Liberta'": "Sinistra Ecologia Libertà",
        "Democrazia Solidale - DemoS": "DemoS",
        "IDEA - Identita' e Azione": "IDEA",
    }
    for long_n, short_n in shorten_map.items():
        if party == long_n:
            display_name = short_n
            break

    label_text = f"{display_name} — {last_pct:.2f}%"

    # Store for label placement
    # All labels will be placed at x=2025+offset for consistency;
    # parties that end earlier get a leader line from their last dot.
    label_positions[party] = {
        "y": last_rank,
        "text": label_text,
        "color": color,
        "last_yr": last_yr,
    }

# ── 9. Place end-of-line labels with anti-overlap ─────────────────────────
# ALL labels are placed at a single x-coordinate just right of 2025.
# Parties that end before 2025 get a leader line back to their final dot.

label_gap = 0.60       # min vertical gap between label centers
label_anchor_x = max(all_years) + 0.35  # x for the text anchor

# Build list of (party, base_y, last_yr, text, color)
label_items = []
for party, info in label_positions.items():
    label_items.append((party, info["y"], info["last_yr"], info["text"], info["color"]))

# Sort bottom-to-top for stacking
label_items.sort(key=lambda x: x[1], reverse=True)

# Greedy vertical placement
slots = []
for party, base_y, last_yr, text, color in label_items:
    target_y = base_y
    if slots:
        prev_y = slots[-1][1]
        if prev_y - target_y < label_gap:
            target_y = prev_y - label_gap
    target_y = max(target_y, 0.8)
    target_y = min(target_y, y_max - 0.3)
    slots.append((party, target_y, base_y, last_yr, text, color))

# Draw labels and connector lines
for party, label_y, base_y, last_yr, text, color in slots:
    needs_leader = abs(label_y - base_y) > 0.2 or last_yr < max(all_years)

    if needs_leader:
        if last_yr < max(all_years):
            # Party ends before 2025 — leader from termination dot forward then up/down
            elbow_x1 = last_yr + 0.15
            elbow_x2 = label_anchor_x - 0.08
            ax.plot(
                [last_yr, elbow_x1, elbow_x1, label_anchor_x],
                [base_y, base_y, label_y, label_y],
                color=color, linewidth=1.2, alpha=0.45, zorder=2,
                linestyle="-", solid_capstyle="round",
            )
        else:
            # Party ends at 2025 but y-shifted – short elbow
            elbow_x = label_anchor_x - 0.08
            ax.plot(
                [max(all_years), elbow_x, label_anchor_x],
                [base_y, base_y, label_y],
                color=color, linewidth=1.2, alpha=0.45, zorder=2,
                linestyle="-", solid_capstyle="round",
            )
        # Small anchor dot
        ax.scatter(
            max(all_years) if last_yr == max(all_years) else last_yr, base_y,
            color=color, s=12, edgecolors="none",
            alpha=0.5, zorder=2,
        )

    # Label text
    ax.annotate(
        text,
        xy=(label_anchor_x, label_y),
        fontsize=9,
        fontweight="bold",
        color=color,
        ha="left",
        va="center",
        zorder=6,
        path_effects=[patheffects.withStroke(linewidth=2.5, foreground="white")],
    )

# ── 10. Axis styling ──────────────────────────────────────────────────────
ax.set_ylim(y_max + 0.5, 0.5)
ax.set_xlim(min(all_years) - 0.5, max(all_years) + 5.0)

ax.set_ylabel("Rank", fontsize=14, fontweight="bold", labelpad=10, color="#333333")
ax.set_xlabel("Anno (Dichiarazione)", fontsize=14, fontweight="bold", labelpad=10, color="#333333")

# Title — top right, with space above
ax.set_title(
    "Top 10 Partiti — Due per Mille (2015–2025)",
    fontsize=22, fontweight="bold", pad=20, loc="right",
    color="#1a1a1a",
)
# Subtitle — right-aligned, just inside the axes top edge, below the title
ax.text(
    0.01, 0.03,
    "Classifica per voti nazionali con quota percentuale all'ultimo anno disponibile",
    transform=ax.transAxes,
    fontsize=12, color="#666666", ha="left", va="bottom",
    bbox=dict(facecolor="white", edgecolor="none", alpha=0.8, boxstyle="round,pad=0.2"),
)

# Y-axis: show integer ranks 1–10
ax.set_yticks(range(1, 11))
ax.set_yticklabels([str(i) for i in range(1, 11)], fontsize=12, fontweight="bold", color="#444444")

# X-axis: every year
ax.set_xticks(all_years)
ax.set_xticklabels([str(y) for y in all_years], fontsize=12, fontweight="bold", color="#444444")

# Subtle horizontal grid only
ax.grid(axis="y", linestyle="--", alpha=0.3, color="#CCCCCC", linewidth=0.8)
ax.grid(axis="x", linestyle="", alpha=0)

# Clean spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color("#DDDDDD")
ax.spines["left"].set_linewidth(0.8)
ax.spines["bottom"].set_color("#DDDDDD")
ax.spines["bottom"].set_linewidth(0.8)
ax.tick_params(axis="both", which="both", length=0)

# ── 11. Footer annotation ─────────────────────────────────────────────────
fig.text(
    0.5, 0.005,
    "Fonte: Ministero dell'Economia e delle Finanze — Analisi statistiche Due per Mille  |  "
    "Elaborazione su dati dichiarazioni 2015–2025 (redditi 2014–2024)",
    ha="center", fontsize=8.5, color="#999999",
    transform=fig.transFigure,
)

# Light border around the whole figure
for spine in ax.spines.values():
    spine.set_visible(False)

plt.tight_layout(rect=[0, 0.02, 0.88, 0.96])

# ── 12. Save ──────────────────────────────────────────────────────────────
png_path = OUTPUT_DIR / "bump_chart_top10_2015_2025.png"
svg_path = OUTPUT_DIR / "bump_chart_top10_2015_2025.svg"
plt.savefig(png_path, dpi=300, bbox_inches="tight", facecolor=fig.get_facecolor())
plt.savefig(svg_path, bbox_inches="tight", facecolor=fig.get_facecolor())
print(f"✓ Saved {png_path}")
print(f"✓ Saved {svg_path}")

# ── 13. Print summary ─────────────────────────────────────────────────────
print("\n─── Final Rankings (2025) ───")
if final_year in rank_pivot.columns:
    final_ranks = rank_pivot[final_year].dropna().sort_values()
    for party, rank in final_ranks.items():
        pct = pct_pivot.loc[party, final_year]
        display = shorten_map.get(party, party)
        print(f"  #{int(rank):2d}  {display:<40s} {pct:.2f}%")

print(f"\nTotal parties tracked: {len(ever_top10_parties)}")
