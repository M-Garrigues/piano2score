"""Parité et vitesse du binaire Rust p2s-transcribe sur le banc A (vs MIDI PyTorch).

1) .venv/bin/python bench/phase1_rust_parity.py gen [--int8] [--hop-s 12]   (crée data/phase1/parity/rust[...])
2) puis .venv-bench/bin/python bench/phase1_parity.py eval                   (tableau commun)
Variable ORT_DYLIB_PATH : libonnxruntime.so (celle de la roue Python onnxruntime convient).
"""
import json
import os
import resource
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "rust/target/release/p2s-transcribe"
extra = sys.argv[2:]
name = "rust" + "".join(x.replace("--", "-").replace("-s", "") for x in extra if x.startswith("--"))
name += "".join(f"{x}" for x in extra if not x.startswith("--"))
out = ROOT / "data/phase1/parity" / name
out.mkdir(parents=True, exist_ok=True)
env = dict(os.environ)
env.setdefault("ORT_DYLIB_PATH", str(next((ROOT / ".venv/lib").glob(
    "python3*/site-packages/onnxruntime/capi/libonnxruntime.so.*"))))
times = {}
for p in sorted((ROOT / "data/bench/A").iterdir()):
    t = time.perf_counter()
    r = subprocess.run([str(BIN), str(p / "audio.wav"), str(out / f"{p.name}.mid"),
                        "--models", str(ROOT / "data/models/onnx"), *extra],
                       capture_output=True, text=True, env=env, check=True)
    times[p.name] = round(time.perf_counter() - t, 3)
    print(name, p.name, r.stdout.strip(), flush=True)
peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
(out / "times.json").write_text(json.dumps({"pieces": times, "peak_rss_mb": round(peak)}, indent=1))
print(name, "total", round(sum(times.values()), 1), "s ; pic", round(peak), "Mo")
