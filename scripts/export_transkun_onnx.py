"""Export ONNX de Transkun 2.0 (pip transkun 2.0.1) en deux graphes + constantes du frontal.

- transkun_core.onnx  : features [B, T, 229, 6] -> S [B, 90, T, T] (scores d'intervalle, diagonale
  incluse, = scorer interne avant permutation), ctx [B, 90, T, 256]
- transkun_heads.onnx : attr [N, 768] -> logits vélocité [N, 128], logits fins/attaques [N, 4]
- transkun_frontend.npz : fenêtres [6, 4096] (Hann + 5 gaussiennes apprises), banc mel [2049, 229]

Le frontal (STFT, mel, log) et le décodage semi-CRF restent hors graphe (numpy / Rust).
Usage : .venv/bin/python scripts/export_transkun_onnx.py data/models/onnx
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from piano2score.transcribe import load_model  # noqa: E402


class Core(torch.nn.Module):
    def __init__(self, m):
        super().__init__()
        self.backbone = m.backbone
        self.backbone.useGradientCheckpoint = False
        self.scorer = m.scorer
        self.register_buffer("idx", torch.tensor(m.targetMIDIPitch))

    def forward(self, feat):
        ctx = self.backbone(feat, outputIndices=self.idx)          # [B, P, T, D]
        sc = self.scorer
        q, k, diag = sc.map(ctx).split([sc.size * sc.expansionFactor,
                                        sc.size * sc.expansionFactor, 1], dim=-1)
        q = q / math.sqrt(q.shape[-1])
        S = torch.matmul(q, k.transpose(-1, -2))                    # [B, P, Te, Tb]
        t = torch.arange(S.shape[-1], device=S.device)
        S = S * (t.unsqueeze(-1) - t.unsqueeze(0)).abs().float()
        S = S + diag * torch.eye(S.shape[-1], dtype=S.dtype)  # diag_embed
        return S, ctx


class Heads(torch.nn.Module):
    def __init__(self, m):
        super().__init__()
        self.vel = m.velocityPredictor
        self.of = m.refinedOFPredictor

    def forward(self, attr):
        return self.vel(attr), self.of(attr)


def main(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    m = load_model("cpu")
    fe = m.framewiseFeatureExtractor
    with torch.no_grad():
        sp = fe.spectrogramExtractor
        wins = torch.cat([sp.win.unsqueeze(0), sp.winGen.get().t()], dim=0)
        np.savez(out / "transkun_frontend.npz", windows=wins.numpy().astype(np.float32),
                 mel=fe.freq2mels.numpy().astype(np.float32), eps=np.float32(fe.eps),
                 hop=m.hopSize, win=m.windowSize, fs=m.fs,
                 pitches=np.array(m.targetMIDIPitch, dtype=np.int64))
        # mêmes constantes en binaire brut (f32 petit-boutiste) pour le code Rust
        wins.numpy().astype("<f4").tofile(out / "transkun_windows.f32")
        fe.freq2mels.numpy().astype("<f4").tofile(out / "transkun_mel.f32")
        import json
        (out / "transkun_frontend.json").write_text(json.dumps({
            "hop": m.hopSize, "win": m.windowSize, "fs": m.fs, "eps": float(fe.eps),
            "n_windows": int(wins.shape[0]), "n_freq": int(fe.freq2mels.shape[0]),
            "n_mels": int(fe.freq2mels.shape[1]), "pitches": list(m.targetMIDIPitch),
            "segment_s": m.segmentSizeInSecond, "hop_s": m.segmentHopSizeInSecond}, indent=1))
    T = math.ceil(math.ceil(m.segmentSizeInSecond * m.fs) / m.hopSize) + 1
    feat = torch.randn(1, T, fe.outputDim, fe.nChannel)
    core = Core(m).eval()
    with torch.no_grad():
        torch.onnx.export(core, (feat,), str(out / "transkun_core.onnx"), input_names=["feat"],
                          output_names=["S", "ctx"], dynamic_axes={"feat": {0: "B"}},
                          opset_version=17, dynamo=False)
        heads = Heads(m).eval()
        torch.onnx.export(heads, (torch.randn(7, 768),), str(out / "transkun_heads.onnx"),
                          input_names=["attr"], output_names=["vel", "of"],
                          dynamic_axes={"attr": {0: "N"}}, opset_version=17, dynamo=False)
    print("T =", T, "->", out)


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "data/models/onnx"))
