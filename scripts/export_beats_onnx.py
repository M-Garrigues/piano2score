"""Export ONNX de Beat This! (réseau seul ; spectrogramme et post-traitement restent ceux du paquet).

Usage : .venv/bin/python scripts/export_beats_onnx.py data/models/onnx [final0|small0]
Sortie : beat_this_<ckpt>.onnx : spect [1, T, 128] -> beat [1, T], downbeat [1, T] (logits)
"""
import sys
from pathlib import Path

import torch
from beat_this.inference import load_model

out = Path(sys.argv[1] if len(sys.argv) > 1 else "data/models/onnx")
ck = sys.argv[2] if len(sys.argv) > 2 else "final0"


class W(torch.nn.Module):
    def __init__(self, m):
        super().__init__()
        self.m = m

    def forward(self, x):
        y = self.m(x)
        return y["beat"], y["downbeat"]


m = W(load_model(ck, "cpu").eval())
with torch.no_grad():
    torch.onnx.export(m, (torch.randn(1, 1500, 128),), str(out / f"beat_this_{ck}.onnx"),
                      input_names=["spect"], output_names=["beat", "downbeat"],
                      dynamic_axes={"spect": {1: "T"}, "beat": {1: "T"}, "downbeat": {1: "T"}},
                      opset_version=17, dynamo=False)
print("ok", ck)
