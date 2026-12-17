"""DuET (MIDI de jeu -> partition) exécuté par onnxruntime, sans calcul PyTorch.

Modèles : scripts/export_duet_onnx.py (dossier `P2S_ONNX_DIR`, défaut data/models/onnx).
- encodeur ONNX : une passe par fenêtre (32 s + 8 s d'historique), K/V de cross-attention
  précalculés pour les 8 blocs du décodeur, têtes de gravure (temps, phase) en sortie ;
- pas de décodeur ONNX avec cache self-attention explicite ;
- boucle gloutonne et contrainte de décodage (`DuETModel.constrain`) en numpy, à l'identique.
Le reste (fenêtres, assemblage, gravure lisible) est le code de DuET, inchangé : `DuETOnnx`
remplace seulement `DuET.model` et `predict_engraving_frames`. Les sorties d'encodeur sont mises
en cache par fenêtre : la passe « gravure » de DuET ré-encodait les mêmes fenêtres.
Poids DuET : CC BY-NC 4.0.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np

from .transkun_onnx import model_dir

ENC_INPUTS = ("roll", "frame_times_rel", "frame_valid", "frame_is_context", "note_pitch",
              "note_onset_rel", "note_duration_sec", "note_velocity", "note_masked", "note_mask",
              "note_is_context")
TAU = np.float32(0.02)


class _Codec:
    """Sous-ensemble de duet.codec.Codec lu dans duet_codec.json (sans torch)."""

    def __init__(self, d: dict):
        from duet.codec import Codec

        self._c = Codec()  # mêmes valeurs ; vérifie que le vocabulaire installé correspond
        assert list(self._c.sizes) == d["sizes"], "vocabulaire DuET différent de l'export ONNX"
        self.sizes = tuple(d["sizes"])
        self.width = d["width"]
        self.bar_offset = d["bar_offset"]
        self.tick_values = self._c.tick_values
        self.fractions = self._c.fractions
        self.denominators = self._c.denominators

    def __getattr__(self, k):
        return getattr(self._c, k)


def _np(x):
    return x.detach().cpu().numpy() if hasattr(x, "detach") else np.asarray(x)


class OnnxDuETModel:
    """Remplace duet.model.DuETModel pour DuET.transcribe (generate_rows, constrain, codec)."""

    def __init__(self, directory: Path | None = None, enc_threads: int | None = None,
                 dec_threads: int | None = None, opt: str | None = None):
        import onnxruntime as ort

        d = Path(directory or model_dir())
        meta = json.loads((d / "duet_codec.json").read_text())
        self.meta = meta
        self.codec = _Codec(meta)
        opt = opt or os.environ.get("P2S_DUET_ORT_OPT", "all")
        lvl = {"none": ort.GraphOptimizationLevel.ORT_DISABLE_ALL,
               "basic": ort.GraphOptimizationLevel.ORT_ENABLE_BASIC,
               "extended": ort.GraphOptimizationLevel.ORT_ENABLE_EXTENDED,
               "all": ort.GraphOptimizationLevel.ORT_ENABLE_ALL}[opt]
        if enc_threads is None:
            enc_threads = int(os.environ.get("P2S_DUET_ENCODE_THREADS", str(min(4, os.cpu_count() or 1))) or 0) or 1
        if dec_threads is None:
            # 2 fils : meilleur compromis mesuré sous charge (T108 : 1 fil 44 s, 2 fils 35 s, 4 fils 60 s)
            dec_threads = int(os.environ.get("P2S_DUET_ONNX_THREADS", str(min(2, os.cpu_count() or 1))))

        def sess(name, threads):
            so = ort.SessionOptions()
            so.intra_op_num_threads = threads
            so.inter_op_num_threads = 1
            so.graph_optimization_level = lvl
            so.enable_mem_pattern = False
            so.enable_cpu_mem_arena = os.environ.get("P2S_DUET_ORT_ARENA", "1") == "1"
            if os.environ.get("P2S_DUET_ORT_PREPACK", "1") == "0":
                so.add_session_config_entry("session.disable_prepacking", "1")
            return ort.InferenceSession(str(d / name), so, providers=["CPUExecutionProvider"])

        self.enc = sess("duet_encoder.onnx", enc_threads)
        self.dec = sess(os.environ.get("P2S_DUET_DECODER", "duet_decoder_step.onnx"), dec_threads)
        self.sizes = np.asarray(self.codec.sizes)
        self.bounds = np.concatenate(([0], np.cumsum(self.sizes)))
        lengths = np.asarray(self.codec.tick_values["bar_length"], dtype=np.int64)
        self._len_bad = lengths <= 0
        self._lengths = lengths
        fr = np.asarray(self.codec.fractions, dtype=np.int64)
        self._positions = np.arange(64)[:, None] * 480 + fr[None, :]
        self._nfrac = len(fr)
        self._cache: dict = {}
        self.steps = 0

    # ---------------------------------------------------------------- encodeur (avec cache)
    def encode_np(self, batch, need_kv: bool = True) -> dict:
        feeds = {k: np.ascontiguousarray(_np(batch[k])) for k in ENC_INPUTS}
        h = hashlib.sha1()
        for k in ENC_INPUTS:
            h.update(feeds[k].tobytes())
        key = h.hexdigest()
        out = self._cache.get(key)
        if out is None or "ck0" not in out and need_kv:
            names = [o.name for o in self.enc.get_outputs()]
            out = dict(zip(names, self.enc.run(None, feeds)))
            out["frame_valid_in"] = feeds["frame_valid"][0]
            self._cache[key] = out
        return out

    def clear_cache(self):
        self._cache.clear()

    # ---------------------------------------------------------------- contrainte (numpy)
    def constrain(self, logits, anchor):
        """= DuETModel.constrain ; logits : liste de 11 tableaux [1, 1, n] (ou tenseurs)."""
        scores = [np.array(_np(x)[0, -1], dtype=np.float32) for x in logits]
        n0 = len(scores[0])
        scores[0][np.arange(n0) - self.codec.bar_offset + anchor < 0] = -np.inf
        scores[5][self._len_bad] = -np.inf
        row = np.array([int(np.argmax(v)) for v in scores], dtype=np.int64)
        length = self._lengths[row[5]]
        joint = scores[1][:, None] + scores[2][None, :]
        joint[self._positions >= length] = -np.inf
        best = int(np.argmax(joint))
        row[1] = best // self._nfrac
        row[2] = best % self._nfrac
        if row[10]:
            row[3] = 0
        else:
            scores[3][0] = -np.inf
            row[3] = int(np.argmax(scores[3]))
        return row

    # ---------------------------------------------------------------- génération gloutonne
    def generate_rows(self, batch, *, prefix_rows=None, prefix_known=None, anchor=0, use_cache=True):
        import torch  # entrée/sortie au format attendu par DuET.transcribe (pas de calcul)

        e = self.encode_np(batch)
        slots = _np(batch["query_note_slots"])[0]
        pitch = _np(batch["note_pitch"])[0][slots]
        onset = _np(batch["note_onset_rel"])[0].astype(np.float32)[slots]
        nmask = _np(batch["note_mask"])[0][slots].astype(bool)
        masked = _np(batch["note_masked"])[0][slots].astype(bool)
        prefix = np.zeros((0, self.codec.width), np.int64) if prefix_rows is None else _np(prefix_rows).astype(np.int64)
        pknown = np.ones_like(prefix, dtype=bool) if prefix_known is None else _np(prefix_known).astype(bool)
        rows = self.generate_np(e, pitch, onset, nmask, masked, prefix, pknown, anchor)
        for k in [k for k in e if k[:2] in ("ck", "cv")]:
            del e[k]  # K/V de cross-attention (≈ 65 Mo par fenêtre) : inutiles à la gravure
        return torch.from_numpy(rows)

    def generate_np(self, e, pitch, onset, nmask, masked, prefix, pknown, anchor):
        n = len(pitch)
        W = self.codec.width
        pitch_id = np.where(masked, 128, pitch).astype(np.int64)
        pitch_id[~nmask] = 0
        q_note = np.stack((onset, np.where(nmask, pitch.astype(np.float32) - 60, 0).astype(np.float32),
                           nmask.astype(np.float32)), -1).astype(np.float32)
        q_frame = (onset / TAU).astype(np.float32)
        b = self.dec.io_binding()
        keep = []  # tableaux liés : à garder vivants pendant les appels
        for k, src in [("note_valid", "note_valid"), ("frame_valid", "frame_valid_m")] + \
                [(f"{a}{j}", f"{a}{j}") for j in range(8) for a in ("ck", "cv")]:
            arr = np.ascontiguousarray(e[src])
            keep.append(arr)
            b.bind_cpu_input(k, arr)
        # cache self-attention préalloué, rangé temps d'abord : [:i] est contigu
        kbuf = np.zeros((8, 1, max(n, 1), 8, 64), np.float32)
        vbuf = np.zeros_like(kbuf)
        rows = np.zeros((n, W), np.int64)
        ids = np.zeros((1, 1, W), np.int64)
        known = np.zeros((1, 1, W), np.float32)
        ones = np.ones((1, 1, W), np.float32)
        bounds = self.bounds
        custom = "constrain" in self.__dict__  # contrainte remplacée (globalan.constrained_decoding)
        for i in range(n):
            if i > 0:
                ids = rows[i - 1][None, None]
                known = pknown[i - 1][None, None].astype(np.float32) if i - 1 < len(prefix) else ones
            small = dict(ids=ids, known=known, context=np.array([[int(i < len(prefix))]], np.int64),
                         first=np.array(1.0 if i == 0 else 0.0, np.float32),
                         pitch_id=pitch_id[i:i + 1][None], position=np.array([[float(i)]], np.float32),
                         q_note=q_note[i:i + 1][None], q_frame=q_frame[i:i + 1][None])
            for k, v in small.items():
                b.bind_cpu_input(k, np.ascontiguousarray(v))
            for j in range(8):
                b.bind_cpu_input(f"past_k{j}", kbuf[j, :, :i])
                b.bind_cpu_input(f"past_v{j}", vbuf[j, :, :i])
            for nm in ("logits", "new_k", "new_v"):
                b.bind_output(nm, "cpu")
            self.dec.run_with_iobinding(b)
            logits, nk, nv = (o.numpy() for o in b.get_outputs())
            kbuf[:, 0, i] = nk[:, 0]
            vbuf[:, 0, i] = nv[:, 0]
            self.steps += 1
            if i < len(prefix):
                rows[i] = prefix[i]
                continue
            parts = [logits[:, None, bounds[j]:bounds[j + 1]] for j in range(len(self.sizes))]
            if custom:
                import torch
                parts = [torch.from_numpy(np.ascontiguousarray(p)) for p in parts]
            rows[i] = _np(self.constrain(parts, anchor))
        return rows

    # ---------------------------------------------------------------- têtes de gravure
    def engraving_frames(self, data):
        """= duet.engraving.predict_engraving_frames, sorties de l'encodeur ONNX (cache)."""
        import pandas as pd
        from duet.config import CORE_SECONDS
        from duet.engraving import COLUMNS
        from duet.features import build_window

        end = float(data["duration_sec"])
        tables = []
        for start in np.arange(0.0, end, CORE_SECONDS):
            batch, _, left = build_window(data, float(start))
            e = self.encode_np(batch, need_kv=False)
            probability = e["beat_prob"]
            phase = e["phase"]
            ticks = np.rint((left + np.arange(len(probability)) / 50.0) * 50.0).astype(int)
            times = ticks / 50.0
            own = ((times >= start) & (times < start + CORE_SECONDS) & (times < end)
                   & e["frame_valid_in"].astype(bool))
            angle = np.mod(np.arctan2(phase[:, 1], phase[:, 0]) / (2 * np.pi), 1.0)
            tables.append(np.column_stack((times, probability, probability[:, 1:].sum(1), phase, angle))[own])
        table = np.concatenate(tables)
        if not len(table) or not np.isfinite(table).all() or not np.allclose(np.diff(table[:, 0]), 0.02):
            raise ValueError("Incomplete engraving frame predictions")
        return pd.DataFrame(table, columns=COLUMNS.split(","))


def load(directory: Path | None = None, **kw):
    """DuET complet (API identique à duet.DuET) avec calcul onnxruntime."""
    from duet import DuET

    class DuETOnnx(DuET):
        def __init__(self, model, metadata):
            self.model = model
            self.metadata = metadata
            import torch
            self.device = torch.device("cpu")

        def transcribe(self, *a, **k):
            import duet.pipeline as dp

            self.model.clear_cache()
            old = dp.predict_engraving_frames
            dp.predict_engraving_frames = lambda model, data, device: model.engraving_frames(data)
            try:
                return super().transcribe(*a, **k)
            finally:
                dp.predict_engraving_frames = old
                self.model.clear_cache()

    m = OnnxDuETModel(directory, **kw)
    meta = {"weights_sha256": m.meta["weights_sha256"], "format": m.meta.get("model_version"),
            "backend": "onnx"}
    return DuETOnnx(m, meta)


