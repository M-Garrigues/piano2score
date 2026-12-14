"""Figure de comparaison piano2score / autres systèmes sur les métriques prioritaires.

Chiffres repris de bench/results/tableaux.md (bancs A, B, D). Sortie : bench/results/comparaison.png
    .venv-bench/bin/python bench/plot_comparaison.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402

OUT = Path(__file__).parent / "results" / "comparaison.png"

INK, INK2, GRID, SURF = "#191919", "#666666", "#e6e6e6", "#ffffff"
SYS = {  # couleur suit le système, jamais son rang
    "piano2score (actuel)": "#257de0",
    "piano2score v1": "#a6a6a6",  # contexte : version précédente
    "Rubato (2026)": "#f47230",
    "music21 naïf": "#00b894",
}

# (titre, sens, max axe, format, {système: valeur})
ROWS = [
    ("1 · Justesse des notes", "Banc A : MAESTRO test, 10 extraits de 60 s, depuis l'audio", [
        ("Attaques justes (F1)", "↑", 1.0, "{:.3f}", {"piano2score (actuel)": 0.986, "Rubato (2026)": 0.971}),
        ("Attaques + fins (F1)", "↑", 1.0, "{:.3f}", {"piano2score (actuel)": 0.927, "Rubato (2026)": 0.829}),
        ("Attaques + fins + nuances (F1)", "↑", 1.0, "{:.3f}", {"piano2score (actuel)": 0.922, "Rubato (2026)": 0.788}),
    ]),
    ("2 · Qualité de la partition", "Banc B : ASAP, 12 extraits de 30 s, depuis l'audio (music21 : depuis le MIDI parfait)", [
        ("Distance à la partition (OMR-NED)", "↓", 1.0, "{:.2f}",
         {"piano2score (actuel)": 0.418, "piano2score v1": 0.550, "Rubato (2026)": 0.513, "music21 naïf": 0.959}),
        ("Qualité musicale (MV2H)", "↑", 1.0, "{:.2f}",
         {"piano2score (actuel)": 0.900, "piano2score v1": 0.862, "Rubato (2026)": 0.805, "music21 naïf": 0.455}),
        ("Chiffrage juste (sur 12)", "↑", 12, "{:.0f}",
         {"piano2score (actuel)": 11, "piano2score v1": 10, "Rubato (2026)": 6, "music21 naïf": 3}),
        ("Armure juste (sur 12)", "↑", 12, "{:.0f}",
         {"piano2score (actuel)": 11, "piano2score v1": 8, "Rubato (2026)": 8, "music21 naïf": 2}),
    ]),
    ("3 · Vitesse et mémoire", "2 pièces de ≈ 108 s, CPU 4 cœurs, sans GPU", [
        ("Temps de calcul / durée audio", "↓", 1.4, "{:.2f}", {"piano2score (actuel)": 1.19, "Rubato (2026)": 0.53}),
        ("Mémoire de pointe (Go)", "↓", 6.0, "{:.1f}", {"piano2score (actuel)": 1.43, "Rubato (2026)": 5.11}),
    ]),
]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK})

fig = plt.figure(figsize=(13, 9.6), facecolor=SURF)
fig.suptitle("piano2score face aux autres systèmes, dans l'ordre de nos priorités",
             x=0.03, y=0.985, ha="left", fontsize=15, fontweight="bold")
fig.text(0.03, 0.948, "Chaque barre = un système. La flèche dit dans quel sens c'est mieux ; "
         "la barre la plus favorable de chaque panneau porte un ◆.", fontsize=10, color=INK2)

top, row_h = [0.875, 0.56, 0.20], [0.20, 0.25, 0.135]
for (title, sub, panels), y0, h in zip(ROWS, top, row_h):
    fig.text(0.03, y0 + 0.045, title, fontsize=12.5, fontweight="bold")
    fig.text(0.03, y0 + 0.022, sub, fontsize=9, color=INK2)
    n = 4
    w = 0.94 / n
    for i, (name, sens, xmax, fmt, vals) in enumerate(panels):
        left = 0.15 if i == 0 else 0.15 + i * 0.212
        ax = fig.add_axes([left, y0 - h, 0.17, h - 0.03])
        names = [s for s in SYS if s in vals]
        v = [vals[s] for s in names]
        best = (min if sens == "↓" else max)(v)
        ys = list(range(len(names)))[::-1]
        ax.barh(ys, v, height=0.62, color=[SYS[s] for s in names], edgecolor=SURF, linewidth=2,
                hatch=None)
        for y, s, x in zip(ys, names, v):
            lab = fmt.format(x).replace(".", ",") + ("  ◆" if x == best else "")
            ax.text(x + xmax * 0.015, y, lab, va="center", fontsize=9,
                    color=INK, fontweight="bold" if x == best else "normal")
        ax.set_yticks(ys, names if i == 0 else [""] * len(ys), fontsize=9)
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
            lambda x, _: f"{x:g}".replace(".", ",")))
        ax.set_xlim(0, xmax * 1.28)
        ax.set_title(name, loc="left", fontsize=9.5, fontweight="bold", color=INK, pad=16)
        ax.text(0, 1.02, "plus bas = mieux ↓" if sens == "↓" else "plus haut = mieux ↑",
                transform=ax.transAxes, fontsize=8.5, color=INK2, va="bottom")
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="y", length=0)
        ax.tick_params(axis="x", labelsize=7.5, length=0)
        ax.xaxis.grid(True, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)

fig.text(0.03, 0.012,
         "Attention : DuET (notre étape partition) et Beat This! ont vu 11 des 12 pièces du banc B à l'entraînement, "
         "Rubato non : le banc B nous avantage.\nSur des œuvres jamais vues, notre distance OMR-NED monte à ≈ 0,59 "
         "(rapports C et v4). Rubato est plus rapide mais prend 3,6× plus de mémoire. Sources : bench/results/tableaux.md.",
         fontsize=8.5, color=INK2, va="bottom")
fig.savefig(OUT, dpi=200, facecolor=SURF)
print(OUT)
