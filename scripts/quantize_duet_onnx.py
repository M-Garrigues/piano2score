"""int8 dynamique (poids par canal) du pas de décodeur DuET : duet_decoder_step.int8.onnx.

Usage : .venv/bin/python scripts/quantize_duet_onnx.py data/models/onnx
Utilisation : P2S_DUET_DECODER=duet_decoder_step.int8.onnx (expérimental : voir phase3.md).
"""
import sys
from pathlib import Path

from onnxruntime.quantization import QuantType, quantize_dynamic

d = Path(sys.argv[1] if len(sys.argv) > 1 else "data/models/onnx")
quantize_dynamic(str(d / "duet_decoder_step.onnx"), str(d / "duet_decoder_step.int8.onnx"),
                 weight_type=QuantType.QInt8, per_channel=True, op_types_to_quantize=["MatMul", "Gemm"])
print("ok")
