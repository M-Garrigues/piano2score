"""Étape partition de p2s (environnement .venv) pour bench/meter_v4.py.

    .venv/bin/python bench/v4_runner.py <audio> <perf.mid> <sortie> [--robust]
"""
from __future__ import annotations

import json
import sys
import time


def main() -> int:
    audio, midi, out = sys.argv[1:4]
    from piano2score import pipeline

    kw = {"meter_robust": True} if "--robust" in sys.argv[4:] else {}
    t = time.perf_counter()
    res = pipeline.run(audio, out, stage="score", midi=midi, **kw)
    print(json.dumps({"wall": round(time.perf_counter() - t, 2), "timings": res["timings"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
