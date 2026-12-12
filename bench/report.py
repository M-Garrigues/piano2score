"""Tableaux Markdown générés automatiquement à partir des CSV -> bench/results/tableaux.md.

Le rapport commenté (bench/results/rapport.md) s'appuie sur ces tableaux.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RESULTS  # noqa: E402


def fmt(v, nd=3):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    if isinstance(v, (bool, np.bool_)):
        return "oui" if v else "non"
    if isinstance(v, (int, np.integer)):
        return str(v)
    if isinstance(v, (float, np.floating)):
        return f"{v:.{nd}f}".replace(".", ",")
    return str(v)


def md_table(df: pd.DataFrame, nd=3) -> str:
    if df.empty:
        return "_(aucune donnée)_\n"
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(fmt(r[c], nd) for c in cols) + " |")
    return "\n".join(out) + "\n"


def _mean(s):
    s = pd.to_numeric(s, errors="coerce")
    return s.mean() if s.notna().any() else np.nan


def section_a(a: pd.DataFrame) -> str:
    if a.empty or "onset_f1" not in a:
        return "## Banc A — notes\n\n_(pas encore de résultats)_\n"
    ok = a[a.status == "ok"]
    g = ok.groupby("system").agg(n=("id", "count"), onset_P=("onset_p", "mean"), onset_R=("onset_r", "mean"),
                                 onset_F1=("onset_f1", "mean"), onoff_F1=("onoff_f1", "mean"),
                                 onoffvel_F1=("onoffvel_f1", "mean")).reset_index()
    per = ok.pivot_table(index=["id", "title"], columns="system",
                         values=["onset_f1", "onoff_f1", "onoffvel_f1"]).reset_index()
    per.columns = [" ".join(c).strip() if isinstance(c, tuple) else c for c in per.columns]
    return ("## Banc A — transcription des notes (MAESTRO v3 test, 10 × 60 s)\n\n"
            "Moyenne par extrait (macro). Tolérances mir_eval standard : attaque ±50 ms ; "
            "fin max(50 ms, 20 % de la durée) ; durées prolongées par la pédale (CC64) des deux côtés.\n\n"
            + md_table(g) + "\nDétail par extrait :\n\n" + md_table(per))


def section_b(b: pd.DataFrame) -> str:
    if b.empty:
        return "## Banc B — partition\n\n_(pas encore de résultats)_\n"
    ok = b[b.status == "ok"].copy()
    for c in ["pres_ts_ok", "pres_key_ok", "pres_two_staves"]:
        if c in ok:
            ok[c] = ok[c].astype(float)
    agg = {"n": ("id", "count"), "OMR-NED↓": ("omr_ned", _mean), "OMR-NED notes↓": ("omr_ned_notes", _mean),
           "MV2H↑": ("mv2h", _mean), "multi-hauteur": ("mv2h_multipitch", _mean), "voix": ("mv2h_voice", _mean),
           "métrique": ("mv2h_meter", _mean), "valeurs": ("mv2h_value", _mean), "harmonie": ("mv2h_harmony", _mean),
           "chiffrage ok": ("pres_ts_ok", "sum"), "armure ok": ("pres_key_ok", "sum"),
           "vérifs réussies /10": ("checks_passed", _mean)}
    if "notes_onset_f1" in ok:
        agg["F1 attaques (MIDI)"] = ("notes_onset_f1", _mean)
    g = ok.groupby(["system", "level"]).agg(**{k: v for k, v in agg.items()}).reset_index()
    tot = b.groupby(["system", "level"]).size().rename("n_attendus").reset_index()
    g = g.merge(tot, on=["system", "level"], how="right")
    per = ok.pivot_table(index="id", columns=["system", "level"], values=["omr_ned", "mv2h"]).reset_index()
    per.columns = [" ".join(str(x) for x in c).strip() if isinstance(c, tuple) else c for c in per.columns]
    chk = [c for c in ok.columns if c.startswith("chk_")]
    cg = ok.groupby(["system", "level"])[chk].mean().reset_index()
    cg.columns = [c.replace("chk_", "") for c in cg.columns]
    pres_cols = ["pres_n_measures", "ref_measures", "pres_time_signature", "ref_ts", "pres_key_sharps", "ref_key",
                 "pres_n_staves", "pres_tuplet_ratio", "pres_very_short_ratio", "pres_accidental_conflict_ratio",
                 "pres_rests_per_measure", "pres_unplayable_chords", "pres_max_voices", "checks_passed"]
    pres_cols = [c for c in pres_cols if c in ok]
    det = ok[["system", "level", "id"] + pres_cols].sort_values(["id", "system", "level"])
    det.columns = [c.replace("pres_", "") for c in det.columns]
    return ("## Banc B — partition (ASAP ∩ MAESTRO test, 12 œuvres, extraits ≈ 30 s coupés sur barre de mesure)\n\n"
            "Niveaux : `audio` = chaîne complète depuis l'audio ; `midi_ref` = depuis le MIDI de jeu de référence "
            "(isole l'étape MIDI → partition). OMR-NED (musicdiff, tous symboles) : plus bas = mieux. "
            "MV2H (non aligné, DTW) : plus haut = mieux.\n\n" + md_table(g)
            + "\nPart des vérifications de présentation réussies (moyenne sur les extraits) :\n\n" + md_table(cg, 2)
            + "\nDétail par extrait (OMR-NED et MV2H) :\n\n" + md_table(per)
            + "\nDétail présentation :\n\n" + md_table(det))


def section_d(d: pd.DataFrame) -> str:
    if d.empty:
        return "## Banc D — vitesse\n\n_(pas encore de résultats)_\n"
    cols = [c for c in ["rtf_ingest", "rtf_transcribe", "rtf_beats", "rtf_score", "rtf_engrave", "rtf_total", "rtf_wall",
                        "peak_rss_mb"] if c in d]
    g = d.groupby(["system", "bench", "level"]).agg(
        n=("id", "count"), audio_s=("audio_s", "mean"),
        **{f"{c}_moy": (c, _mean) for c in cols}, peak_rss_mb_max=("peak_rss_mb", "max")).reset_index()
    return ("## Banc D — vitesse et mémoire (CPU 4 cœurs partagés, sans GPU)\n\n"
            "RTF = temps de calcul / durée audio (plus bas = mieux). `rtf_wall` inclut le démarrage du "
            "processus (chargement des modèles, import Python). Pic RSS : max des processus enfants (Mo).\n\n"
            + md_table(g))


def main() -> None:
    parts = ["# Tableaux du banc d'essai (générés par bench/run.py report)\n"]
    for name, fn in (("bench_A.csv", section_a), ("bench_B.csv", section_b), ("bench_D.csv", section_d)):
        p = RESULTS / name
        df = pd.read_csv(p) if p.exists() and p.stat().st_size > 2 else pd.DataFrame()
        parts.append(fn(df))
    (RESULTS / "tableaux.md").write_text("\n".join(parts))
    print("->", RESULTS / "tableaux.md")


if __name__ == "__main__":
    main()
