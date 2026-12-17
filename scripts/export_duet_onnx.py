"""Export ONNX de DuET (poids epoch83, CC BY-NC) : encodeur + pas de décodeur avec cache KV.

Usage : .venv/bin/python scripts/export_duet_onnx.py data/models/onnx

- duet_encoder.onnx : entrées de build_window -> K/V de cross-attention (déjà tournées) des
  8 blocs (4 sur le flux « note », 4 sur le flux « frame »), masques de mémoire, et les têtes de
  gravure (probabilités de temps, phase) utilisées par predict_engraving_frames.
- duet_decoder_step.onnx : un pas de génération (DecoderBlock.step x 8, final_norm, 11 têtes)
  avec cache self-attention explicite : past_k{j}/past_v{j} [1, i, 8, 64] (temps d'abord) en
  entrée, nouvelles clés/valeurs new_k/new_v [8, 1, 8, 64] en sortie (l'appelant les range).
- duet_codec.json : tailles des champs, valeurs en ticks (pour la contrainte de décodage).
La boucle gloutonne et `constrain` sont hors graphe (src/piano2score/fast/duet_onnx.py, Rust).
"""
import json
import sys
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

from duet import DuET
from duet.layers import apply_rotary, time_pitch_positions


class Enc(nn.Module):
    def __init__(self, m):
        super().__init__()
        self.m = m

    def forward(self, roll, frame_times_rel, frame_valid, frame_is_context, note_pitch,
                note_onset_rel, note_duration_sec, note_velocity, note_masked, note_mask,
                note_is_context):
        m = self.m
        batch = dict(roll=roll, frame_times_rel=frame_times_rel, frame_valid=frame_valid,
                     frame_is_context=frame_is_context, note_pitch=note_pitch,
                     note_onset_rel=note_onset_rel, note_duration_sec=note_duration_sec,
                     note_velocity=note_velocity, note_masked=note_masked, note_mask=note_mask,
                     note_is_context=note_is_context)
        memory, valid, out = m.encode(batch)
        coords = time_pitch_positions(note_onset_rel, note_pitch, valid=note_mask)
        nkey = torch.cat((coords, coords.new_zeros(1, 1, 3)), 1)
        fkey = torch.cat((frame_times_rel / m.config.tau, frame_times_rel.new_zeros(1, 1)), 1)
        ks = {"note": [], "frame": []}
        vs = {"note": [], "frame": []}
        for j, blk in enumerate(m.blocks):
            s = m.decoder_stream(j)
            a = blk.cross_attention
            w = a.in_proj_weight.chunk(3)
            b = a.in_proj_bias.chunk(3)
            split = blk.self_attention._split
            kp = nkey if s == "note" else fkey
            ks[s].append(m.cross_rotary(s).rotate(split(F.linear(memory[s], w[1], b[1])), kp))
            vs[s].append(split(F.linear(memory[s], w[2], b[2])))
        hidden = out["frame"]
        prob = m.beat_head(hidden.transpose(1, 2)).transpose(1, 2)[0].float().softmax(-1)
        phase = torch.cat((m.frame_phase_cos_head(hidden), m.frame_phase_sin_head(hidden)), -1)[0]
        kv = []
        for j in range(8):
            s, r = m.decoder_stream(j), j // 2
            kv += [ks[s][r], vs[s][r]]
        return (*kv, valid["note"], valid["frame"], prob, phase)


class Step(nn.Module):
    def __init__(self, m):
        super().__init__()
        self.m = m
        # projections de requête de la cross-attention en poids séparés (sinon Split du poids
        # in_proj complet à chaque pas : 7 ms/pas mesurés)
        self.cq = nn.ModuleList()
        for blk in m.blocks:
            a = blk.cross_attention
            lin = nn.Linear(a.embed_dim, a.embed_dim)
            lin.weight.data = a.in_proj_weight.chunk(3)[0].clone()
            lin.bias.data = a.in_proj_bias.chunk(3)[0].clone()
            self.cq.append(lin)

    def forward(self, ids, known, context, first, pitch_id, position, q_note, q_frame,
                note_valid, frame_valid, *kv):
        m = self.m
        ck, cv, past_k, past_v = kv[0:16:2], kv[1:16:2], kv[16::2], kv[17::2]
        x = sum(e(ids[..., i]) * known[..., i, None] for i, e in enumerate(m.embeddings))
        x = torch.where(first > 0, m.bos_embedding.expand_as(x), x)
        x = x + m.decoder_region_embedding(context)
        x = x + m.current_pitch_embedding(pitch_id)
        pk, pv = [], []
        for j, blk in enumerate(m.blocks):
            a = blk.self_attention
            q = blk.norms[0](x)
            cos, sin = m.rotary(position)
            query = apply_rotary(a._split(a.q_proj(q)), cos, sin)
            key = apply_rotary(a._split(a.k_proj(q)), cos, sin)
            value = a._split(a.v_proj(q))
            pk.append(key[:, :, 0])  # nouvelle clé [1, 8, 64]
            pv.append(value[:, :, 0])
            # cache rangé temps d'abord [1, L, 8, 64] : la tranche [:L] d'un tampon est contiguë
            key = torch.cat((past_k[j].transpose(1, 2), key), 2)
            value = torch.cat((past_v[j].transpose(1, 2), value), 2)
            y = F.scaled_dot_product_attention(query, key, value)
            x = x + a.o_proj(y.transpose(1, 2).reshape_as(x))
            # cross-attention, K/V précalculés par l'encodeur
            s = m.decoder_stream(j)
            ca = blk.cross_attention
            h = blk.norms[1](x)
            qp = q_note if s == "note" else q_frame
            qq = m.cross_rotary(s).rotate(a._split(self.cq[j](h)), qp)
            k, v = ck[j], cv[j]
            mv = note_valid if s == "note" else frame_valid
            yc = F.scaled_dot_product_attention(qq, k, v, attn_mask=mv[:, None, None, :])
            x = x + ca.out_proj(yc.transpose(1, 2).reshape_as(h))
            x = x + blk.ffn(blk.norms[2](x))
        hdn = m.final_norm(x)
        logits = torch.cat([hd(hdn) for hd in m.heads], -1)[:, 0]
        return logits, torch.stack(pk), torch.stack(pv)


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    duet = DuET.from_pretrained("Wayne42/DuET", device="cpu")
    m = duet.model.eval()
    N, Fr = 37, 2000
    g = torch.Generator().manual_seed(0)
    enc_in = (torch.rand(1, 354, Fr, generator=g), torch.arange(Fr).float()[None] / 50,
              torch.ones(1, Fr, dtype=torch.bool), torch.zeros(1, Fr, dtype=torch.bool),
              torch.randint(21, 108, (1, N)), torch.sort(torch.rand(1, N) * 40)[0],
              torch.rand(1, N), torch.rand(1, N), torch.zeros(1, N, dtype=torch.bool),
              torch.ones(1, N, dtype=torch.bool), torch.zeros(1, N, dtype=torch.bool))
    names = ["roll", "frame_times_rel", "frame_valid", "frame_is_context", "note_pitch",
             "note_onset_rel", "note_duration_sec", "note_velocity", "note_masked", "note_mask",
             "note_is_context"]
    dyn = {n: {1: "N"} for n in names if n.startswith("note")}
    dyn.update(roll={2: "F"}, frame_times_rel={1: "F"}, frame_valid={1: "F"},
               frame_is_context={1: "F"})
    kvn = [f"{a}{j}" for j in range(8) for a in ("ck", "cv")]
    onames = kvn + ["note_valid", "frame_valid_m", "beat_prob", "phase"]
    dyn.update({n: {2: "Mn" if int(n[2:]) % 2 == 0 else "Mf"} for n in kvn})
    dyn.update(note_valid={1: "Mn"}, frame_valid_m={1: "Mf"}, beat_prob={0: "F"}, phase={0: "F"})
    with torch.no_grad():
        torch.onnx.export(Enc(m), enc_in, str(out / "duet_encoder.onnx"), input_names=names,
                          output_names=onames, dynamic_axes=dyn, opset_version=17, dynamo=False)
        eo = Enc(m)(*enc_in)
        L = 5
        past = []
        for j in range(8):
            past += [torch.randn(1, L, 8, 64), torch.randn(1, L, 8, 64)]
        st_in = (torch.zeros(1, 1, 11, dtype=torch.long), torch.ones(1, 1, 11),
                 torch.zeros(1, 1, dtype=torch.long), torch.tensor(0.0),
                 torch.full((1, 1), 60, dtype=torch.long), torch.full((1, 1), float(L)),
                 torch.zeros(1, 1, 3), torch.zeros(1, 1), eo[16], eo[17], *eo[:16], *past)
        pn = [f"{a}{j}" for j in range(8) for a in ("past_k", "past_v")]
        snames = ["ids", "known", "context", "first", "pitch_id", "position", "q_note",
                  "q_frame", "note_valid", "frame_valid"] + kvn + pn
        sdyn = {n: {2: "Mn" if int(n[2:]) % 2 == 0 else "Mf"} for n in kvn}
        sdyn.update({n: {1: "L"} for n in pn})
        sdyn.update(note_valid={1: "Mn"}, frame_valid={1: "Mf"})
        torch.onnx.export(Step(m), st_in, str(out / "duet_decoder_step.onnx"), input_names=snames,
                          output_names=["logits", "new_k", "new_v"], dynamic_axes=sdyn,
                          opset_version=17, dynamo=False)
    c = m.codec
    (out / "duet_codec.json").write_text(json.dumps(dict(
        sizes=list(c.sizes), bar_offset=c.bar_offset, width=c.width,
        bar_length_ticks=c.tick_values["bar_length"].tolist(),
        duration_ticks=c.tick_values["duration"].tolist(), fraction_ticks=c.fractions.tolist(),
        weights_sha256=duet.metadata["weights_sha256"], model_version=duet.metadata.get("format"),
    )) + "\n")
    print("ok", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/models/onnx")
