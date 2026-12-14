"""Tableaux de la v5 (bench/spell_v5.py report) -> bench/results/spell_v5_avant_apres.md."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RESULTS  # noqa: E402

TITLES = {"nonvu": "Œuvres non vues par DuET (B04 + T01-T03 30 s, 10 extraits longs)",
          "c2": "C2 : 8 enregistrements réels", "bvu": "Banc B vu (11 extraits) : contrôle"}
ORDER = ["base", "keycfg", "pse_notes", "pse", "keycfg_pse_notes", "keycfg_pse"]


def f(x, nd=3):
    if x is None or x != x:
        return "–"
    return f"{x:.{nd}f}".replace(".", ",")


def summary(df: pd.DataFrame) -> str:
    lines = []
    for g in ("nonvu", "c2", "bvu"):
        x = df[df.group == g]
        ids = set.intersection(*[set(x[x.variant == v].id) for v in ORDER if (x.variant == v).any()])
        x = x[x.id.isin(ids)]
        lines += [f"\n### {TITLES[g]} (n = {len(ids)})\n",
                  "| Variante | Armure juste | Orthographe (notes) | Orth. notes altérées | Erreurs | OMR-NED ↓ | MV2H ↑ | MV2H harmonie | MUSTER ↓ |",
                  "|---|---|---|---|---|---|---|---|---|"]
        base = x[x.variant == "base"].set_index("id")
        for v in ORDER:
            y = x[x.variant == v].set_index("id")
            if y.empty:
                continue
            acc = 1 - y.spell_err.sum() / y.spell_n.sum()
            acc_alt = (y.spell_acc_alt * y.spell_n_alt).sum() / y.spell_n_alt.sum()
            cells = [v, f"{int(y.key_ok.sum())}/{len(y)}", f"{100 * acc:.2f} %", f"{100 * acc_alt:.1f} %",
                     str(int(y.spell_err.sum()))]
            for col in ("omr_ned", "mv2h", "mv2h_harmony", "muster_newmean"):
                if col not in y:
                    cells.append("–")
                    continue
                m = y[col].notna() & base[col].reindex(y.index).notna()
                s = f(y[col][m].mean(), 3 if col != "muster_newmean" else 1)
                if m.sum() < len(y):
                    s += f" (n={int(m.sum())})"
                cells.append(s)
            lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def per_piece(df: pd.DataFrame) -> str:
    vs = [v for v in ORDER if (df.variant == v).any()]
    lines = ["| Groupe | Extrait | Armure réf. | " + " | ".join(f"{v} (armure / erreurs)" for v in vs) + " |",
             "|---|---|---|" + "---|" * len(vs)]
    for (g, i), x in df.groupby(["group", "id"], sort=False):
        x = x.set_index("variant")
        cells = [g, i[:34], str(int(x.ref_key.iloc[0]))]
        for v in vs:
            if v in x.index:
                r = x.loc[v]
                k = "–" if r.out_key != r.out_key else f"{int(r.out_key):+d}"
                cells.append(f"{k}{'' if r.key_ok else ' ✗'} / {int(r.spell_err) if r.spell_err == r.spell_err else '–'}")
            else:
                cells.append("–")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> None:
    df = pd.read_csv(RESULTS / "spell_v5_eval.csv")
    txt = ["# v5 — orthographe et armure : tableaux par extrait\n",
           "Produit par `bench/spell_v5.py report` (données : `spell_v5_eval.csv`). Orthographe : notes "
           "appariées à la référence (alignement des suites de hauteurs MIDI), nom + altération identiques ; "
           "moyennes micro (toutes notes). OMR-NED, MV2H, MUSTER : moyennes sur les extraits où la variante "
           "et la base sont évaluées.\n",
           "## Résumé par groupe", summary(df), "\n## Par extrait (armure sortie, ✗ = fausse ; erreurs d'orthographe)\n",
           per_piece(df)]
    (RESULTS / "spell_v5_avant_apres.md").write_text("\n".join(txt) + "\n", encoding="utf-8")
    print(summary(df))


if __name__ == "__main__":
    main()
