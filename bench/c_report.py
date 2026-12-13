"""Tableaux du banc C (C1 et C2) -> bench/results/tableaux_C.md (généré ; commentaire : rapport-C.md)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import BENCH, RESULTS  # noqa: E402


def f(v, nd=3):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    if isinstance(v, (float, np.floating)):
        return f"{v:.{nd}f}".replace(".", ",")
    return str(v)


def table(rows: list[dict], cols: list[str]) -> str:
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(f(r.get(c)) for c in cols) + " |")
    return "\n".join(out)


def _paired(df: pd.DataFrame, col: str, cond: str, base: str = "clean") -> float:
    a = df[df.condition == cond].set_index("id")[col]
    b = df[df.condition == base].set_index("id")[col]
    j = a.to_frame("a").join(b.to_frame("b"), how="inner").dropna()
    return float((j.a - j.b).mean()) if len(j) else np.nan


def section_c1(df: pd.DataFrame) -> str:
    conds = list(dict.fromkeys(df.condition))
    A, B = df[df.bench == "A"], df[df.bench == "B"]
    lines = ["## C1 — audio dégradé, vérité exacte", ""]
    rows = []
    for c in conds:
        a = A[A.condition == c]
        rows.append({"condition": c, "type": a.type.iloc[0] if len(a) else "", "niveau": a.level.iloc[0] if len(a) else "",
                     "n": int(a.notes_onset_f1.notna().sum()) if "notes_onset_f1" in a else 0,
                     "P attaques": a.get("notes_onset_p", pd.Series(dtype=float)).mean(),
                     "R attaques": a.get("notes_onset_r", pd.Series(dtype=float)).mean(),
                     "F1 attaques": a.get("notes_onset_f1", pd.Series(dtype=float)).mean(),
                     "Δ F1 att.": _paired(A, "notes_onset_f1", c) if c != "clean" else np.nan,
                     "F1 att.+fin": a.get("notes_onoff_f1", pd.Series(dtype=float)).mean(),
                     "Δ F1 att.+fin": _paired(A, "notes_onoff_f1", c) if c != "clean" else np.nan,
                     "F1 min (extrait)": a.get("notes_onset_f1", pd.Series(dtype=float)).min()})
    lines += ["### Banc A dégradé — notes (10 × 60 s MAESTRO)", "",
              table(rows, ["condition", "type", "niveau", "n", "P attaques", "R attaques", "F1 attaques", "Δ F1 att.",
                           "F1 att.+fin", "Δ F1 att.+fin", "F1 min (extrait)"]), ""]
    # banc B
    mv_ids = set(B[(B.condition == "clean") & B.mv2h.notna()].id) if "mv2h" in B else set()
    for c in conds:
        mv_ids &= set(B[(B.condition == c) & B.mv2h.notna()].id)
    rows = []
    for c in conds:
        b = B[B.condition == c]
        bm = b[b.id.isin(mv_ids)]
        cm = B[(B.condition == "clean") & B.id.isin(mv_ids)]
        rows.append({"condition": c, "F1 att. (B)": b.get("notes_onset_f1", pd.Series(dtype=float)).mean(),
                     "OMR-NED": b.omr_ned.mean(), "Δ OMR-NED": _paired(B, "omr_ned", c) if c != "clean" else np.nan,
                     "OMR-NED notes": b.omr_ned_notes.mean(),
                     f"MV2H ({len(mv_ids)})": bm.mv2h.mean(),
                     "Δ MV2H": (bm.mv2h.mean() - cm.mv2h.mean()) if c != "clean" else np.nan,
                     "MV2H métrique": bm.mv2h_meter.mean(), "MV2H harmonie": bm.mv2h_harmony.mean(),
                     "chiffrage": f"{int(b.chk_chiffrage.sum())}/{len(b)}",
                     "armure": f"{int(b.chk_armure.sum())}/{len(b)}",
                     "mesures ±10 %": f"{int(b['chk_nb_mesures_±10%'].sum())}/{len(b)}",
                     "vérifs /10": b.checks_passed.mean(),
                     "extraits OMR-NED +0,05": int(sum(1 for i in b.id if _row_delta(B, i, c) > 0.05)) if c != "clean" else "",
                     "points meter": b.get("review_meter_points", pd.Series(dtype=float)).sum()})
    lines += [f"### Banc B dégradé — partition ({B[B.condition == 'clean'].id.nunique()} extraits ASAP ≈ 30 s, chaîne complète)", "",
              table(rows, ["condition", "F1 att. (B)", "OMR-NED", "Δ OMR-NED", "OMR-NED notes", f"MV2H ({len(mv_ids)})",
                           "Δ MV2H", "MV2H métrique", "MV2H harmonie", "chiffrage", "armure", "mesures ±10 %",
                           "vérifs /10", "extraits OMR-NED +0,05", "points meter"]), ""]
    # sous-ensemble sans fuite côté DuET (œuvres de son jeu de test) vs le reste (vues à l'entraînement)
    if "duet_test" in B:
        rows = []
        for c in conds:
            r = {"condition": c}
            for lab, sub in (("test DuET", B[B.duet_test == True]), ("entraînement DuET", B[B.duet_test == False])):  # noqa: E712
                b = sub[sub.condition == c]
                r[f"OMR-NED {lab}"] = b.omr_ned.mean()
                r[f"Δ {lab}"] = _paired(sub, "omr_ned", c) if c != "clean" else np.nan
                r[f"MV2H {lab}"] = b.mv2h.mean()
                r[f"n {lab}"] = int(b.omr_ned.notna().sum())
            rows.append(r)
        lines += ["### Banc B dégradé — œuvres du test de DuET (sans fuite) vs œuvres vues par DuET", "",
                  table(rows, ["condition", "n test DuET", "OMR-NED test DuET", "Δ test DuET", "MV2H test DuET",
                               "n entraînement DuET", "OMR-NED entraînement DuET", "Δ entraînement DuET",
                               "MV2H entraînement DuET"]), ""]
    # pire extrait par condition
    rows = []
    for c in conds:
        if c == "clean":
            continue
        d = [(i, _row_delta(B, i, c)) for i in B[B.condition == c].id]
        d = [x for x in d if not np.isnan(x[1])]
        if d:
            i, v = max(d, key=lambda x: x[1])
            dA = [(i2, _row_delta(A, i2, c, "notes_onset_f1")) for i2 in A[A.condition == c].id]
            dA = [x for x in dA if not np.isnan(x[1])]
            ia, va = min(dA, key=lambda x: x[1]) if dA else ("", np.nan)
            rows.append({"condition": c, "pire extrait B": i, "Δ OMR-NED": v, "pire extrait A": ia, "Δ F1 att.": va})
    lines += ["### Pire extrait par condition", "", table(rows, ["condition", "pire extrait B", "Δ OMR-NED",
                                                                 "pire extrait A", "Δ F1 att."]), ""]
    return "\n".join(lines)


def _row_delta(df, i, c, col="omr_ned", base="clean"):
    a = df[(df.condition == c) & (df.id == i)][col]
    b = df[(df.condition == base) & (df.id == i)][col]
    if len(a) == 0 or len(b) == 0 or pd.isna(a.iloc[0]) or pd.isna(b.iloc[0]):
        return np.nan
    return float(a.iloc[0] - b.iloc[0])


def section_c2(df: pd.DataFrame) -> str:
    man = {it["id"]: it for it in json.loads((BENCH / "c2_manifest.json").read_text())["items"]}
    lines = ["## C2 — enregistrements réels, partition de référence", ""]
    rows = []
    for _, r in df.iterrows():
        it = man.get(r.id, {})
        rows.append({"extrait": r.id.split("_", 2)[-1], "genre": it.get("genre"), "prise": it.get("recording_kind"),
                     "durée s": r.duration, "mesures réf.": r.n_measures,
                     "F1 att. ≈ (±100 ms)": r.get("approx_onset_f1"), "F1 classes ≈": r.get("approx_onset_f1_pc"),
                     "OMR-NED": r.get("omr_ned"), "OMR-NED notes": r.get("omr_ned_notes"), "MV2H": r.get("mv2h"),
                     "chiffrage sortie (réf.)": f"{r.get('out_ts')} ({r.get('ref_ts')})",
                     "armure sortie (réf.)": f"{f(r.get('out_key'))} ({f(r.get('ref_key'))})",
                     "mesures sortie (réf.)": f"{f(r.get('out_measures'))} ({f(r.n_measures)})",
                     "vérifs /10": r.get("checks_passed"), "points review": r.get("review_points")})
    cols = ["extrait", "genre", "prise", "durée s", "F1 att. ≈ (±100 ms)", "F1 classes ≈", "OMR-NED", "OMR-NED notes",
            "MV2H", "chiffrage sortie (réf.)", "armure sortie (réf.)", "mesures sortie (réf.)", "vérifs /10",
            "points review"]
    ok = df[df.status == "ok"]
    rows.append({"extrait": f"**moyenne ({len(ok)})**", "durée s": ok.duration.mean(),
                 "F1 att. ≈ (±100 ms)": ok.get("approx_onset_f1", pd.Series(dtype=float)).mean(),
                 "F1 classes ≈": ok.get("approx_onset_f1_pc", pd.Series(dtype=float)).mean(),
                 "OMR-NED": ok.omr_ned.mean(), "OMR-NED notes": ok.omr_ned_notes.mean(), "MV2H": ok.mv2h.mean(),
                 "chiffrage sortie (réf.)": f"{int(ok.chk_chiffrage.sum())}/{len(ok)} justes",
                 "armure sortie (réf.)": f"{int(ok.chk_armure.sum())}/{len(ok)} justes",
                 "mesures sortie (réf.)": f"{int(ok['chk_nb_mesures_±10%'].sum())}/{len(ok)} à ±10 %",
                 "vérifs /10": ok.checks_passed.mean(), "points review": ok.get("review_points", pd.Series(dtype=float)).mean()})
    lines += [table(rows, cols), ""]
    return "\n".join(lines)


def main() -> None:
    parts = ["# Banc C — tableaux générés (bench/c_report.py)", "",
             "Commentaire, méthode et limites : `rapport-C.md`. Ne pas éditer à la main.", ""]
    p1, p2 = RESULTS / "bench_C1.csv", RESULTS / "bench_C2.csv"
    if p1.exists():
        parts.append(section_c1(pd.read_csv(p1)))
    if p2.exists():
        parts.append(section_c2(pd.read_csv(p2)))
    v = RESULTS / "c2_validation_alignement.csv"
    if v.exists():
        d = pd.read_csv(v)
        parts += ["### Validation de l'alignement C2 sur le banc B (barres de mesure vs annotations ASAP)", "",
                  f"Erreur absolue médiane par extrait : médiane {f(d.median_abs_err_s.median())} s ; "
                  f"part des barres à ±150 ms : {f(d.share_within_150ms.mean(), 2)} (min {f(d.share_within_150ms.min(), 2)}) ; "
                  f"erreur max. : {f(d.max_abs_err_s.max(), 2)} s.", ""]
    (RESULTS / "tableaux_C.md").write_text("\n".join(parts))
    print(f"-> {RESULTS / 'tableaux_C.md'}")


if __name__ == "__main__":
    main()
