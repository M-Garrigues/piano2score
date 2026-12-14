"""Ré-attribution voix / portées par piano_svsep (CPJKU, MIT) des sorties DuET de la chaîne par défaut v5.
Comparaison indicative pour bench/results/diag-voix.md ; aucune intégration dans src/.

    .venv-bench/bin/python bench/svsep_run.py [--groups=nonvu,c2,bvu]
    .venv-bench/bin/python bench/diag_voix.py eval --variant=svsep

Prérequis : third_party/piano_svsep (git clone https://github.com/CPJKU/piano_svsep), venv .venv-svsep
(torch 2.8 CPU, torch_geometric, torch-scatter, partitura 1.8.0, pytorch_lightning, pandas...).
Sortie : data/bench_v5/runs/svsep/<groupe>/<cond>/<id>/score.musicxml (notes, durées, mesures de DuET ;
voix et portées de svsep)."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, ROOT  # noqa: E402
import diag_voix as dv  # noqa: E402

SV = ROOT / "third_party" / "piano_svsep"
PY = ROOT / ".venv-svsep" / "bin" / "python"
OUT = DATA / "bench_v5" / "runs" / "svsep"


def main(groups=None):
    for it, est in dv.bench_items():
        if groups and it["group"] not in groups:
            continue
        out = OUT / it["group"] / it["cond"] / it["id"] / "score.musicxml"
        if out.exists():
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run([str(PY), "launch_scripts/predict.py", "--model_path", "pretrained_models/model.ckpt",
                            "--score_path", str(est), "--save_path", str(out)], cwd=SV,
                           env={**os.environ, "PYTHONPATH": str(SV), "OMP_NUM_THREADS": "2"},
                           capture_output=True, text=True, timeout=1800)
        print(it["id"], "ok" if out.exists() else "ÉCHEC " + r.stderr[-300:], flush=True)


if __name__ == "__main__":
    g = [a.split("=", 1)[1].split(",") for a in sys.argv[1:] if a.startswith("--groups=")]
    main(g[0] if g else None)
