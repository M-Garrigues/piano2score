"""Tableaux avant / après de la v4 (bench/meter_v4.py report) -> bench/results/meter_v4_avant_apres.md."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RESULTS  # noqa: E402

TITLES = {"nonvu": "Œuvres non vues par DuET (B04 + T01-T03 30 s, 10 extraits longs Lpropre)",
          "c1": "Banc C1 : B02, B03 (vues), B04, T01-T03 (non vues) × smartphone fort, grande salle, piano droit, codec 128",
          "c2": "Banc C2 : 8 enregistrements réels",
          "bvu": "Banc B vu (11 extraits, audio propre) : non-régression"}


def f(x, nd=3):
    if x is None or x != x:
        return "–"
    return f"{x:.{nd}f}".replace(".", ",")


def summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for g in ("nonvu", "c1", "c2", "bvu"):
        x = df[df.group == g]
        a, b = x[x.variant == "avant"].set_index(["cond", "id"]), x[x.variant == "apres"].set_index(["cond", "id"])
        idx = a.index.intersection(b.index)
        a, b = a.loc[idx], b.loc[idx]
        r = {"groupe": g, "n": len(idx)}
        for col, name in (("omr_ned", "OMR-NED ↓"), ("mv2h", "MV2H ↑"), ("muster_newmean", "MUSTER ↓"),
                          ("dbF", "F barres ↑")):
            m = a[col].notna() & b[col].notna()
            r[name] = f"{f(a[col][m].mean())} → {f(b[col][m].mean())}" + (f" (n={int(m.sum())})" if m.sum() < len(idx) else "")
        for col, name in (("ts_ok", "chiffrage"), ("measures_ok", "mesures ±10 %")):
            r[name] = f"{int(a[col].sum())} → {int(b[col].sum())}/{len(idx)}"
        d = (b.omr_ned - a.omr_ned)
        r["mieux / pire (±0,05)"] = f"{int((d < -0.05).sum())} / {int((d > 0.05).sum())}"
        rows.append(r)
    return pd.DataFrame(rows)


def stability(df: pd.DataFrame) -> dict:
    """Part des cas C1 dégradés dont la sortie (nb de mesures, chiffrage) est celle de l'audio propre."""
    out = {}
    for v in ("avant", "apres"):
        clean = df[(df.variant == v) & (df.cond == "clean")].set_index("id")
        deg = df[(df.variant == v) & (df.group == "c1")]
        same = [(r.out_measures == clean.loc[r.id, "out_measures"]) and (r.out_ts == clean.loc[r.id, "out_ts"])
                for r in deg.itertuples() if r.id in clean.index]
        out[v] = (sum(same), len(same))
    return out


def main() -> None:
    df = pd.read_csv(RESULTS / "meter_v4_eval.csv")
    s = summary(df)
    lines = ["# v4 — mesure robuste (`--meter-robust`) : avant / après", "",
             "Généré par `bench/meter_v4.py report` depuis `meter_v4_eval.csv`. Moyennes appariées.", ""]
    lines += ["| Groupe | n | OMR-NED ↓ | MV2H ↑ | MUSTER ↓ | F barres ↑ | Chiffrage | Mesures ±10 % | OMR-NED mieux / pire |",
              "|---|---|---|---|---|---|---|---|---|"]
    for r in s.itertuples(index=False):
        lines.append("| " + " | ".join(str(x) for x in r) + " |")
    st = stability(df)
    lines += ["", f"Stabilité C1 (sortie identique à l'audio propre, nb de mesures et chiffrage) : "
              f"avant {st['avant'][0]}/{st['avant'][1]}, après {st['apres'][0]}/{st['apres'][1]}.", ""]
    for g, title in TITLES.items():
        x = df[df.group == g]
        lines += [f"## {title}", "", "| Cond. | Extrait | OMR-NED av. → ap. | MV2H av. → ap. | Mesures (réf.) av. → ap. | "
                  "Chiffrage (réf.) | F barres av. → ap. | Actions après |", "|---|---|---|---|---|---|---|---|"]
        for (cond, iid), y in x.groupby(["cond", "id"], sort=False):
            a = y[y.variant == "avant"].iloc[0] if (y.variant == "avant").any() else None
            b = y[y.variant == "apres"].iloc[0] if (y.variant == "apres").any() else None
            if a is None or b is None:
                continue
            lines.append(f"| {cond} | {iid[:34]} | {f(a.omr_ned)} → {f(b.omr_ned)} | {f(a.mv2h)} → {f(b.mv2h)} | "
                         f"{a.out_measures} → {b.out_measures} ({a.ref_measures}) | {a.out_ts} → {b.out_ts} ({a.ref_ts}) | "
                         f"{f(a.dbF, 2)} → {f(b.dbF, 2)} | {b.actions if isinstance(b.actions, str) else ''} "
                         f"{'(' + str(b.level_status) + ', phase ' + str(b.phase_status) + ')'} |")
        lines.append("")
    (RESULTS / "meter_v4_avant_apres.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:12]))


if __name__ == "__main__":
    main()
