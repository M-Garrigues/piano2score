"""Banc d'essai qualité piano2score — point d'entrée unique.

    .venv-bench/bin/python bench/run.py all                 # tout (préparation, systèmes, évaluation, rapport)
    .venv-bench/bin/python bench/run.py prepare             # données (MAESTRO par HTTP Range, ASAP)
    .venv-bench/bin/python bench/run.py systems [--systems p2s,rubato,naive_m21] [--force]
    .venv-bench/bin/python bench/run.py eval                # métriques -> bench/results/*.csv
    .venv-bench/bin/python bench/run.py report              # tableaux -> bench/results/tableaux.md
    .venv-bench/bin/python bench/run.py C [--step all|prepare|systems|eval|report] [--part c1,c2] [--conditions ...]
                                                            # banc C « conditions réelles » (bench/README.md)
    .venv-bench/bin/python bench/run.py E [--step all|check|prepare|systems|eval|report] [--systems p2s,p2s_keyauth,rubato]
                                                            # banc E « sans fuite » (bench/e.py, bench/e_manifest.json)

Les sorties lourdes (audio, MIDI, MusicXML produits) vont dans data/ (hors git, licences NC).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import BENCH_DATA  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["all", "prepare", "systems", "eval", "report", "C", "E"])
    ap.add_argument("--step", default="all", choices=["all", "check", "prepare", "systems", "eval", "report"],
                    help="bancs C et E : étape à lancer (check : banc E seulement)")
    ap.add_argument("--part", default="c1,c2", help="banc C : volets (c1 audio dégradé, c2 enregistrements réels)")
    ap.add_argument("--conditions", default=None, help="banc C1 : sous-ensemble de conditions (virgules)")
    ap.add_argument("--systems", default="p2s,rubato,naive_m21")
    ap.add_argument("--force", action="store_true", help="refaire les exécutions déjà réussies")
    a = ap.parse_args()
    if a.cmd == "E":
        import e
        e.main(a.step, a.systems.split(",") if a.systems != "p2s,rubato,naive_m21" else None, force=a.force)
        return
    if a.cmd == "C":
        import bench_c
        bench_c.main(a.step, a.part.split(","), a.conditions, force=a.force)
        return
    if a.cmd in ("all", "prepare"):
        import prepare
        prepare.main()
    manifest = json.loads((BENCH_DATA / "manifest.json").read_text())
    if a.cmd in ("all", "systems"):
        import systems
        systems.run_all(manifest, a.systems.split(","), force=a.force)
    if a.cmd in ("all", "eval"):
        import evaluate
        evaluate.main(manifest)
    if a.cmd in ("all", "report", "eval"):
        import report
        report.main()


if __name__ == "__main__":
    main()
