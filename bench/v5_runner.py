"""Étape partition de p2s (environnement .venv) pour bench/spell_v5.py.

    .venv/bin/python bench/v5_runner.py <audio> <perf.mid> <sortie> [--keycfg]

Chaîne par défaut (mesure v4 comprise), **sans** la ré-orthographe PSE (appliquée ensuite hors
ligne par spell_v5.py, pour comparer les variantes sur la même sortie DuET).
--keycfg : configuration d'armure des auteurs de DuET (key_switch=20, key_model_cost=0.025).
"""
from __future__ import annotations

import json
import sys
import time


def main() -> int:
    audio, midi, out = sys.argv[1:4]
    from piano2score import pipeline, polish

    if "--keycfg" in sys.argv[4:]:
        polish.DUET_PRESETS["keycfg_auteurs"] = {"key_switch": 20.0, "key_model_cost": 0.025}
    dis = ("spelling",) if "spelling" in polish.RULES else ()
    t = time.perf_counter()
    res = pipeline.run(audio, out, stage="score", midi=midi, disabled_rules=dis)
    print(json.dumps({"wall": round(time.perf_counter() - t, 2), "timings": res["timings"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
