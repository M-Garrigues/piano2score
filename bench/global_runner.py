"""Exécute la chaîne p2s en processus (environnement .venv) pour bench/global_eval.py.

    .venv/bin/python bench/global_runner.py <audio> <perf.mid> <sortie> [--global] [--keycfg]

--global : option --global-analysis (mesure et armure décidées sur le morceau entier).
--keycfg : configuration d'armure « validée » des auteurs de DuET (key_switch=20,
           key_model_cost=0.025 ; docs/recherche/04-duet-lecture.md §3.2), injectée dans la
           configuration de gravure DuET. Sinon : chaîne actuelle par défaut.
"""
from __future__ import annotations

import json
import sys
import time


def main() -> int:
    audio, midi, out = sys.argv[1:4]
    flags = set(sys.argv[4:])
    from piano2score import pipeline, polish

    if "--keycfg" in flags:
        polish.DUET_PRESETS["keycfg_auteurs"] = {"key_switch": 20.0, "key_model_cost": 0.025}
    kw = {"global_analysis": True} if "--global" in flags else {}
    t = time.perf_counter()
    res = pipeline.run(audio, out, stage="score", midi=midi, **kw)
    print(json.dumps({"wall": round(time.perf_counter() - t, 2), "timings": res["timings"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
