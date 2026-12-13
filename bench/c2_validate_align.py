"""Validation de l'alignement partition -> audio du banc C2 sur les extraits du banc B (vérité connue).

Même procédure que c2.prepare_item (rendu échantillonné de la partition ASAP, chromas CQT, DTW en
sous-séquence), puis comparaison des barres de mesure obtenues avec les premiers temps annotés par
ASAP. Écrit bench/results/c2_validation_alignement.csv.

    .venv-bench/bin/python bench/c2_validate_align.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import c2  # noqa: E402
from c1 import UPRIGHT_SFZ, ensure_upright  # noqa: E402
from common import ASAP, BENCH_DATA, RESULTS  # noqa: E402


def main():
    import librosa
    from sfz_render import render
    ensure_upright()
    man = json.loads((BENCH_DATA / "manifest.json").read_text())
    meta_asap = pd.read_csv(ASAP / "metadata.csv").set_index("midi_performance")
    rows = []
    tmp = BENCH_DATA.parent / "bench_c" / "C2_validation"
    tmp.mkdir(parents=True, exist_ok=True)
    for it in man["B"]:
        xml = ASAP / meta_asap.loc[it["asap_perf"]].xml_score
        s = c2.load_score(xml, False)
        mi = c2.measure_info(s)
        K = it["n_measures"]
        upto = mi[K - 1]["offset"] + mi[K - 1]["ql"]
        spq = 0.7 * it["duration"] / upto  # rendu plus court que l'audio (DTW en sous-séquence)
        notes = c2.score_notes(s, upto, spq)
        c2.write_midi(notes, tmp / f"{it['id']}.mid")
        synth = render(tmp / f"{it['id']}.mid", UPRIGHT_SFZ)
        y, sr = sf.read(it["audio"], dtype="float32", always_2d=True)
        y = librosa.resample(y.mean(axis=1), orig_sr=sr, target_sr=22050)
        fmap, cost = c2.align(y, librosa.resample(synth, orig_sr=c2.SR, target_sr=22050))
        off = K - (len(it["downbeats"]) - 1)  # indice de mesure du premier temps annoté (cf. prepare_b)
        dbs = it["downbeats"]
        errs = []
        for j, t_true in enumerate(dbs):
            k = j + off
            if k >= K:
                break
            errs.append(float(fmap(mi[k]["offset"] * spq)) - t_true)
        errs = np.abs(np.array(errs))
        rows.append({"id": it["id"], "dtw_cost": cost, "n_barlines": len(errs),
                     "median_abs_err_s": float(np.median(errs)), "p90_abs_err_s": float(np.percentile(errs, 90)),
                     "max_abs_err_s": float(errs.max()), "share_within_150ms": float(np.mean(errs <= 0.15))})
        print(rows[-1], flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / "c2_validation_alignement.csv", index=False)
    print(df.describe())


if __name__ == "__main__":
    main()
