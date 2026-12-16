"""Profil détaillé de la chaîne (phase 1 Rust/ONNX) : imports, chargement des poids, inférence.

Usage : P2S_THREADS=4 .venv/bin/python bench/phase1_profile.py audio.wav sortie_dir [--transcribe onnx|onnx-int8]
Écrit sortie_dir/profile.json (temps en s, RSS en Mo) et profile_score.txt (cProfile de l'étape partition).
"""
import cProfile
import json
import pstats
import resource
import sys
import time
from pathlib import Path

T0 = time.perf_counter()
prof = {"steps": []}


def rss():
    return round(int(open("/proc/self/statm").read().split()[1]) * 4096 / 2**20, 1)


def mark(name, t):
    prof["steps"].append({"step": name, "s": round(time.perf_counter() - t, 3), "rss_mb": rss(),
                          "peak_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)})
    print(prof["steps"][-1], flush=True)


audio, out = Path(sys.argv[1]), Path(sys.argv[2])
backend = sys.argv[sys.argv.index("--transcribe") + 1] if "--transcribe" in sys.argv else "torch"
t = time.perf_counter(); import numpy  # noqa
mark("import numpy", t)
t = time.perf_counter(); import torch  # noqa
mark("import torch", t)
t = time.perf_counter()
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from piano2score import beats, meter_robust, pipeline, score, transcribe  # noqa
import music21, partitura, verovio  # noqa
mark("import piano2score+music21+partitura+verovio", t)
t = time.perf_counter()
if backend == "torch":
    transcribe.load_model()
else:
    from piano2score.fast import transkun_onnx
    transkun_onnx._ENGINES[(backend == "onnx-int8", transcribe.default_threads())] = \
        transkun_onnx.TranskunOnnx(int8=backend == "onnx-int8", threads=transcribe.default_threads())
mark(f"load transkun ({backend})", t)
t = time.perf_counter(); beats._load_model(); mark("load beat_this", t)
t = time.perf_counter(); meter_robust._load_et(); mark("load explore_this", t)
t = time.perf_counter(); score._load_duet(); mark("load duet", t)
prof["cold_start_s"] = round(time.perf_counter() - T0, 3)
pr = cProfile.Profile()
t = time.perf_counter()
kw = {"transcribe_backend": backend} if backend != "torch" else {}
pr.enable()
res = pipeline.run(str(audio), str(out), **kw)
pr.disable()
mark("pipeline.run (modèles chargés)", t)
prof["timings_warm"] = res.get("timings")
prof["total_s"] = round(time.perf_counter() - T0, 3)
out.mkdir(parents=True, exist_ok=True)
(out / "profile.json").write_text(json.dumps(prof, indent=1, ensure_ascii=False))
with open(out / "profile_score.txt", "w") as f:
    pstats.Stats(pr, stream=f).sort_stats("cumulative").print_stats(45)
