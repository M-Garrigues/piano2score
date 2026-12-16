"""Exploration de la quantification int8 partielle de Transkun (accord avec fp32 sur 2 pièces A).

Usage : P2S_THREADS=4 .venv/bin/python bench/phase1_int8_explore.py VARIANTE...
Variantes : ffn, ffn_mha, all_but_scorer, fnnT ...
"""
import sys
import time
from pathlib import Path

import numpy as np
import onnx
from onnxruntime.quantization import QuantType, quantize_dynamic

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from piano2score.fast.transkun_onnx import TranskunOnnx  # noqa: E402
from piano2score.transcribe import read_wav  # noqa: E402

D = ROOT / "data/models/onnx"
TMP = Path("/tmp/claude-0/s/525742618190/scratchpad/q")
PIECES = ["A01_Chopin", "A05_Bach"]


def wnodes():
    m = onnx.load(D / "transkun_core.onnx")
    inits = {i.name for i in m.graph.initializer}
    return [n.name for n in m.graph.node if n.op_type in ("MatMul", "Gemm") and any(x in inits for x in n.input)]


RULES = {
    "ffn": lambda n: "fnnBlock" in n,
    "ffnT": lambda n: "fnnBlockT" in n,
    "ffn_mha": lambda n: "encoderLayers" in n,
    "all_but_scorer": lambda n: "scorer" not in n,
    "ffn_l0_4": lambda n: "fnnBlock" in n and "encoderLayers.5" not in n,
}


def agree(a, b, tol=0.05):
    m = 0
    used = set()
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            if j not in used and x.pitch == y.pitch and abs(x.start - y.start) < tol:
                used.add(j); m += 1; break
    return 2 * m / (len(a) + len(b))


ref = {}
base = TranskunOnnx(threads=4)
for p in PIECES:
    fs, a = read_wav(ROOT / f"data/bench/A/{p}/audio.wav")
    ref[p] = (a, base.transcribe(a))
names = wnodes()
for v in sys.argv[1:]:
    sel = [n for n in names if RULES[v](n)]
    out = TMP / f"core.{v}.onnx"
    quantize_dynamic(str(D / "transkun_core.onnx"), str(out), weight_type=QuantType.QInt8,
                     per_channel=True, nodes_to_quantize=sel, op_types_to_quantize=["MatMul", "Gemm"])
    import shutil
    d2 = TMP / v
    d2.mkdir(exist_ok=True)
    for f in ("transkun_heads.onnx", "transkun_frontend.npz"):
        shutil.copy(D / f, d2 / f)
    shutil.move(out, d2 / "transkun_core.int8.onnx")
    eng = TranskunOnnx(d2, int8=True, threads=4)
    res = []
    for p in PIECES:
        a, r = ref[p]
        t = time.perf_counter()
        n = eng.transcribe(a)
        res.append((round(agree(r, n), 4), round(time.perf_counter() - t, 1)))
    print(v, len(sel), "noeuds", res, flush=True)
