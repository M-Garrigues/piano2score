"""Banc C « conditions réelles » — orchestration (appelé par `run.py C`).

    .venv-bench/bin/python bench/run.py C                       # tout : C1 + C2 (préparation, p2s, éval, tableaux)
    .venv-bench/bin/python bench/run.py C --part c1 --step prepare
    .venv-bench/bin/python bench/run.py C --part c1 --conditions clean,reverb_hall --step systems
    .venv-bench/bin/python bench/run.py C --part c2 --step eval

C1 : audio dégradé avec vérité exacte (bench/c1.py, bench/degrade.py).
C2 : enregistrements réels sous licence libre + partition de référence (bench/c2.py, manifeste bench/c2_manifest.json).
C3 : évaluation humaine sans vérité (kit dans bench/c3_eval_humaine/, rien à exécuter ici).
Tableaux générés : bench/results/tableaux_C.md (bench/c_report.py) ; commentaire : bench/results/rapport-C.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import BENCH_DATA  # noqa: E402


def main(step: str, parts: list[str], conds: str | None, force: bool = False) -> None:
    if "c1" in parts:
        import c1
        manifest = json.loads((BENCH_DATA / "manifest.json").read_text())
        c1m = c1.prepare(manifest, conds) if step in ("all", "prepare", "systems", "eval") else None
        if step in ("all", "systems"):
            c1.run(c1m, force)
        if step in ("all", "eval"):
            c1.evaluate_c1(manifest, c1m)
    if "c2" in parts:
        import c2
        items = c2.prepare() if step in ("all", "prepare", "systems", "eval") else None
        if step in ("all", "systems"):
            c2.run(items, force)
        if step in ("all", "eval"):
            c2.evaluate_c2(items)
    if step in ("all", "eval", "report"):
        import c_report
        c_report.main()
