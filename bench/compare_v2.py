"""Tableau avant / après (mesure et armure) -> bench/results/avant_apres_v2.md.

Compare, extrait par extrait, la chaîne avant ces règles (`p2s_base` = commit 8f1d586 ; `p2s_v1` = sorties du banc v1, commit cfb4bef) et la
version courante (`p2s`) sur le banc B, plus les variantes « une règle désactivée »
(`p2s_sans_<règle>`, exécutées par `bench/ablation_v2.py`). Lit bench/results/bench_B.csv
(produit par `run.py eval`) et les review.json des exécutions.

    .venv-bench/bin/python bench/compare_v2.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RESULTS, RUNS  # noqa: E402

ABLATIONS = ("meter", "modulation", "enharmonic")


def fmt(x, nd=3):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "–"
    if isinstance(x, float):
        return f"{x:.{nd}f}".replace(".", ",")
    return str(x)


def review_counts(system: str, sub: str, iid: str) -> dict:
    """Points de review.json par type. Les points `meter` sont recalculés par le code actuel
    (piano2score.meter.review_items) à partir de l'analyse gardée dans run.json, pour refléter
    les derniers réglages des signalements sans relancer DuET."""
    p = RUNS / system / sub / iid / "review.json"
    if not p.exists():
        return {}
    items = json.loads(p.read_text())
    items = [it for it in items if it.get("kind") != "meter"] if isinstance(items, list) else []
    run = json.loads((p.parent / "run.json").read_text())
    m = (run.get("steps", {}).get("score", {}) or {}).get("meter") or {}
    if m.get("final"):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
        from piano2score.meter import review_items
        items += review_items(m["final"], m.get("actions", []))
    out: dict = {}
    for it in items:
        k = it.get("kind")
        out[k] = out.get(k, 0) + 1
        if k == "meter":
            out[f"meter_{it.get('priority')}"] = out.get(f"meter_{it.get('priority')}", 0) + 1
    return out


def per_item(df: pd.DataFrame, level: str, sub: str) -> str:
    a = df[(df.system == "p2s_base") & (df.level == level)].set_index("id")
    b = df[(df.system == "p2s") & (df.level == level)].set_index("id")
    rows = ["| Extrait | OMR-NED avant | après | MV2H avant | après | Mesures avant | après | réf. "
            "| Chiffrage avant | après | réf. | Armure avant | après | réf. | Points `meter` (haute) |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for iid in b.index:
        ra, rb = a.loc[iid] if iid in a.index else None, b.loc[iid]
        g = lambda r, c: (r[c] if r is not None and c in r else None)  # noqa: E731
        rc = review_counts("p2s", sub, iid)
        rows.append("| " + " | ".join([
            iid.split("_", 1)[1][:34],
            fmt(g(ra, "omr_ned")), fmt(g(rb, "omr_ned")),
            fmt(g(ra, "mv2h")), fmt(g(rb, "mv2h")),
            fmt(g(ra, "pres_n_measures")), fmt(g(rb, "pres_n_measures")), fmt(rb["ref_measures"]),
            fmt(g(ra, "pres_time_signature")), fmt(g(rb, "pres_time_signature")), fmt(rb["ref_ts"]),
            fmt(g(ra, "pres_key_sharps")), fmt(g(rb, "pres_key_sharps")), fmt(rb["ref_key"]),
            f"{rc.get('meter', 0)} ({rc.get('meter_high', 0)})",
        ]) + " |")
    return "\n".join(rows)


def summary(df: pd.DataFrame) -> str:
    systems = ["p2s_v1", "p2s_base", "p2s"] + [f"p2s_sans_{r}" for r in ABLATIONS]
    rows = ["| Système | Niveau | n | OMR-NED ↓ | OMR-NED notes ↓ | MV2H ↑ | MV2H métrique ↑ | MV2H harmonie ↑ "
            "| Chiffrage juste | Armure juste | Mesures ±10 % | Vérifs /10 |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for level in ("audio", "midi_ref"):
        for s in systems:
            d = df[(df.system == s) & (df.level == level) & (df.status == "ok")]
            if d.empty:
                continue
            m = lambda c: d[c].mean() if c in d else None  # noqa: E731
            rows.append("| " + " | ".join([
                s, level, str(len(d)), fmt(m("omr_ned")), fmt(m("omr_ned_notes")), fmt(m("mv2h")),
                fmt(m("mv2h_meter")), fmt(m("mv2h_harmony")),
                f"{int(d['chk_chiffrage'].sum())}/{len(d)}", f"{int(d['chk_armure'].sum())}/{len(d)}",
                f"{int(d['chk_nb_mesures_±10%'].sum())}/{len(d)}", fmt(m("checks_passed"), 2),
            ]) + " |")
    return "\n".join(rows)


def main() -> None:
    df = pd.read_csv(RESULTS / "bench_B.csv")
    parts = ["# Banc B — avant / après (mesure et armure), généré par bench/compare_v2.py\n",
             "`p2s_v1` : sorties du banc v1 (chaîne du commit cfb4bef, avant les règles de gravure ; "
             "conservées dans data/bench_runs/p2s_v1). "
             "`p2s_base` (« avant » des tableaux par extrait) : chaîne actuelle avec `meter`, `modulation` et "
             "`enharmonic` désactivées, soit le commit 8f1d586, sur le même MIDI de jeu que `p2s`. "
             "`p2s` : chaîne actuelle (Beat This! + règles `meter`, `modulation`, `enharmonic`). "
             "`p2s_sans_<règle>` : chaîne actuelle, une règle désactivée, même MIDI de jeu que `p2s`. "
             "MV2H : moyenne sur les extraits où il a abouti (Liszt exclu, délai DTW).\n",
             "## Moyennes\n", summary(df), "",
             "## Par extrait — chaîne complète depuis l'audio (niveau ii)\n",
             per_item(df, "audio", "B"), "",
             "## Par extrait — depuis le MIDI de jeu de référence (niveau i, sans audio)\n",
             per_item(df, "midi_ref", "B_refmidi"), ""]
    out = RESULTS / "avant_apres_v2.md"
    out.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print("->", out)


if __name__ == "__main__":
    main()
