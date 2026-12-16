"""Quantification dynamique int8 (onnxruntime) du graphe principal de Transkun.

Usage : .venv/bin/python scripts/quantize_transkun_onnx.py data/models/onnx
Poids MatMul/Gemm des 6 couches du transformeur (attention + FFN) en int8 par canal, activations
quantifiées à la volée ; le reste en fp32 (frontal convolutif, plongements de position, projection
de sortie, scorer). Tout quantifier fait chuter le F1 d'attaques à 0,83 (bench/phase1_int8_explore.py).
"""
import sys
from pathlib import Path

from onnxruntime.quantization import QuantType, quantize_dynamic
from onnxruntime.quantization.shape_inference import quant_pre_process

d = Path(sys.argv[1] if len(sys.argv) > 1 else "data/models/onnx")
pre = d / "transkun_core.pre.onnx"
import onnx

m = onnx.load(d / "transkun_core.onnx")
inits = {i.name for i in m.graph.initializer}
nodes = [n.name for n in m.graph.node if n.op_type in ("MatMul", "Gemm")
         and any(x in inits for x in n.input) and "encoderLayers" in n.name]
del m
quant_pre_process(str(d / "transkun_core.onnx"), str(pre), skip_symbolic_shape=True)
quantize_dynamic(str(pre), str(d / "transkun_core.int8.onnx"), weight_type=QuantType.QInt8,
                 per_channel=True, op_types_to_quantize=["MatMul", "Gemm"], nodes_to_quantize=nodes,
                 extra_options={"MatMulConstBOnly": True})  # q.k et attention restent en fp32
pre.unlink()
print((d / "transkun_core.int8.onnx").stat().st_size / 2**20, "Mo")
