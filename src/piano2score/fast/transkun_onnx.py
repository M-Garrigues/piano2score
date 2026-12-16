"""Transkun 2.0 sans PyTorch : frontal numpy + graphe ONNX (onnxruntime) + semi-CRF numpy.

Reproduit `TransKun.transcribe(x, stepInSecond=None, segmentSizeInSecond=None,
discardSecondHalf=False)` du paquet transkun 2.0.1 :
- découpage en segments de 16 s avec pas de 8 s (rembourrage de 8 s des deux côtés) ;
- le réseau (et la programmation dynamique du semi-CRF) ne dépend pas du segment précédent :
  seuls le retour arrière (position de départ forcée) et la fusion des notes sont séquentiels.
  Le frontal est calculé en parallèle et le réseau du segment k+1 tourne pendant le décodage du k.
Modèles produits par scripts/export_transkun_onnx.py (dossier `P2S_ONNX_DIR`, défaut
data/models/onnx ; variante int8 : transkun_core.int8.onnx).
"""
from __future__ import annotations

import math
import os
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DIR = ROOT / "data" / "models" / "onnx"

SEG_S = 16
# Pas entre segments (s). 8 = comportement de Transkun (chaque instant vu deux fois). Une valeur
# plus grande réduit le calcul (12 : -33 % de segments) mais change la sortie : expérimental.
HOP_S = float(os.environ.get("P2S_TK_HOP_S", "8"))


def model_dir() -> Path:
    return Path(os.environ.get("P2S_ONNX_DIR", DEFAULT_DIR))


class TranskunOnnx:
    def __init__(self, directory: Path | None = None, int8: bool = False, threads: int | None = None):
        import onnxruntime as ort

        d = Path(directory or model_dir())
        fe = np.load(d / "transkun_frontend.npz")
        self.windows = fe["windows"].astype(np.float64)       # [6, 4096]
        self.mel = fe["mel"].astype(np.float64)               # [2049, 229]
        self.eps = float(fe["eps"])
        self.hop, self.win, self.fs = int(fe["hop"]), int(fe["win"]), int(fe["fs"])
        self.pitches = [int(p) for p in fe["pitches"]]
        so = ort.SessionOptions()
        if threads:
            so.intra_op_num_threads = threads
            so.inter_op_num_threads = 1
        so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        so.enable_mem_pattern = False  # même vitesse, pic mémoire -300 Mo (mesuré)
        core = d / ("transkun_core.int8.onnx" if int8 else "transkun_core.onnx")
        self.core = ort.InferenceSession(str(core), so, providers=["CPUExecutionProvider"])
        self.heads = ort.InferenceSession(str(d / "transkun_heads.onnx"), so,
                                          providers=["CPUExecutionProvider"])
        self.variant = "onnx-int8" if int8 else "onnx"
        self.threads = threads or 1

    # ---------------------------------------------------------------- frontal
    def features(self, seg: np.ndarray) -> np.ndarray:
        """seg [ch, segmentSize] -> features [T, 229, 6] (float32), comme processFramesBatch."""
        hop, win = self.hop, self.win
        n = seg.shape[-1]
        nframe = math.ceil(n / hop) + 1
        lpad = win // 2
        rpad = (nframe - 1) * hop + win // 2 - n
        x = np.pad(seg.astype(np.float32), ((0, 0), (lpad, rpad)))
        idx = np.arange(nframe)[:, None] * hop + np.arange(win)[None, :]
        frames = x[:, idx]                                     # [ch, T, win] float32
        mean = frames.mean(dtype=np.float64)
        std = frames.std(dtype=np.float64, ddof=1)
        frames = ((frames - mean) / (std + 1e-8)).astype(np.float32)
        melw = self.mel.astype(np.float32)
        eps = self.eps
        out = np.empty((frames.shape[1], melw.shape[1], len(self.windows)), dtype=np.float32)
        for w, win_w in enumerate(self.windows.astype(np.float32)):   # une fenêtre à la fois
            spec = np.fft.rfft(frames * win_w, axis=-1, norm="ortho")  # [ch, T, 2049]
            power = (spec.real ** 2 + spec.imag ** 2).astype(np.float32).mean(axis=0)
            mel = power @ melw                                          # [T, 229]
            out[:, :, w] = (np.log(mel + eps) - math.log(eps)) / (-math.log(eps))
        return out

    # ---------------------------------------------------------------- semi-CRF
    @staticmethod
    def viterbi_tables(S: np.ndarray, block: int = 10):
        """S [P, Te, Tb] -> (ptr [T-1, P] int, diag>0 [P, T]) ; viterbiBackward de transkun.

        Les hauteurs sont indépendantes : traitées par blocs (transposée locale de ~20 Mo au lieu
        d'une copie complète de S).
        """
        P, T, _ = S.shape
        diag = np.ascontiguousarray(np.diagonal(S, axis1=1, axis2=2))  # [P, T]
        ptr = np.empty((T - 1, P), dtype=np.int32)
        for p0 in range(0, P, block):
            p1 = min(P, p0 + block)
            nb = p1 - p0
            St = np.ascontiguousarray(S[p0:p1].transpose(2, 1, 0))  # [Tb, Te, nb]
            dg = diag[p0:p1]
            q = np.zeros((T, nb), dtype=np.float32)
            q[T - 1] = dg[:, T - 1] * (dg[:, T - 1] > 0)
            ar = np.arange(nb)
            for i in range(1, T):
                b = T - i - 1
                tmp = np.empty((i + 1, nb), dtype=np.float32)
                tmp[0] = q[b + 1]                               # saut (bruit nul)
                tmp[1:] = q[b + 1:] + St[b, b + 1:]
                sel = tmp.argmax(axis=0)
                ptr[i - 1, p0:p1] = sel - 1
                q[b] = tmp[sel, ar] + dg[:, b] * (dg[:, b] > 0)
            del St
        return ptr, diag > 0

    @staticmethod
    def backtrack(ptr, diag_pos, forced):
        T = diag_pos.shape[1]
        out = []
        for p in range(diag_pos.shape[0]):
            j = forced[p]
            res = []
            dp = diag_pos[p]
            while j < T - 1:
                s = int(ptr[T - j - 2, p])
                if dp[j]:
                    res.append((j, j))
                if s < 0:
                    j += 1
                else:
                    i = s + j + 1
                    res.append((j, i))
                    j = i
            if dp[T - 1]:
                res.append((T - 1, T - 1))
            out.append(res)
        return out

    # ---------------------------------------------------------------- notes
    def _notes(self, intervals, ctx, last_frame_idx):
        from transkun.Data import Note

        sym, ia, ib = [], [], []
        for p, ivs in enumerate(intervals):
            for a, b in ivs:
                sym.append(p); ia.append(a); ib.append(b)
        if not sym:
            return [], [0] * len(intervals)
        sym = np.array(sym); ca = ctx[sym, np.array(ia)]; cb = ctx[sym, np.array(ib)]
        attr = np.concatenate([ca, cb, ca * cb], axis=-1).astype(np.float32)
        vel_logits, of = self.heads.run(None, {"attr": attr})
        velocity = vel_logits.argmax(-1).tolist()
        of_val = _cb_mean(of[:, :2])
        of_val = np.clip((of_val - 0.5) / 0.99, -0.5, 0.5).tolist()
        of_pres = (of[:, 2:] > 0).tolist()
        frame_dur = self.hop / self.fs
        notes, last_p, n = [], [], 0
        for j, pitch in enumerate(self.pitches):
            last_end, cur_last = 0, 0
            for a, b in intervals[j]:
                off = of_val[n]
                start = (a + off[0]) * frame_dur
                end = (b + off[1]) * frame_dur
                has_on = (a > 0) or of_pres[n][0]
                has_off = (b < last_frame_idx) or of_pres[n][1]
                start = max(start, last_end)
                end = max(end, start + 1e-8)
                last_end = end
                notes.append(Note(start=start, end=end, pitch=pitch, velocity=velocity[n],
                                  hasOnset=has_on, hasOffset=has_off))
                if has_off:
                    cur_last = b
                n += 1
            last_p.append(cur_last)
        notes.sort(key=lambda x: (x.start, x.end, x.pitch))
        return notes, last_p

    def segments(self, audio: np.ndarray):
        """audio [n, ch] -> liste de segments [ch, segSize], temps de début, tailles."""
        fs, hop = self.fs, self.hop
        x = audio.T
        pad = SEG_S - HOP_S
        npad = math.ceil(pad * fs)
        x = np.pad(x, ((0, 0), (npad, npad)))
        n = x.shape[-1]
        step = math.ceil(HOP_S * fs / hop) * hop
        seg = math.ceil(SEG_S * fs)
        segs, begins = [], []
        for i in range(0, n, step):
            cur = x[:, i:min(i + seg, n)]
            if cur.shape[-1] < seg:
                cur = np.pad(cur, ((0, 0), (0, seg - cur.shape[-1])))
            segs.append(cur)
            begins.append(i / fs - pad)
        return segs, begins, step, seg

    def transcribe(self, audio: np.ndarray, batch: int = 1):
        from transkun.Data import resolveOverlapping

        segs, begins, step, seg = self.segments(audio)
        fs, hop = self.fs, self.hop
        start_pos = [math.floor((SEG_S - HOP_S) * fs / hop)] * len(self.pitches)
        last_frame_idx = round(seg / hop)
        by_pitch = defaultdict(list)
        from concurrent.futures import ThreadPoolExecutor

        # frontal en parallèle (numpy libère le GIL), puis réseau du segment k+1 pendant le
        # décodage du segment k : le résultat est identique au traitement séquentiel.
        with ThreadPoolExecutor(max_workers=max(2, self.threads)) as pool:
            feats = list(pool.map(self.features, segs))
            run_core = lambda k: self.core.run(None, {"feat": feats[k][None]})  # noqa: E731
            fut = pool.submit(run_core, 0)
            for k in range(len(segs)):
                S_b, ctx_b = fut.result()
                if k + 1 < len(segs):
                    fut = pool.submit(run_core, k + 1)
                ptr, dpos = self.viterbi_tables(S_b[0])
                del S_b
                intervals = self.backtrack(ptr, dpos, start_pos)
                events, last_p = self._notes(intervals, ctx_b[0], last_frame_idx)
                start_pos = [max(v - int(step / hop), 0) for v in last_p]
                _merge(events, begins[k], by_pitch)
        for evs in by_pitch.values():
            if evs:
                evs[-1].hasOffset = True
        allev = sum(by_pitch.values(), [])
        allev = [e for e in allev if e.hasOffset]
        return resolveOverlapping(allev)


def _merge(events, begin, by_pitch):
    for e in events:
        e.start += begin
        e.end += begin
        e.start = max(e.start, 0)
        e.end = max(e.end, e.start)
    for e in events:
        lst = by_pitch[e.pitch]
        if lst:
            last = lst[-1]
            if e.start < last.end:
                if e.hasOnset:
                    lst[-1] = e
                else:
                    last.hasOffset = e.hasOffset
                    last.end = max(e.end, last.end)
                continue
        if e.hasOnset:
            lst.append(e)


def _cb_mean(logits: np.ndarray) -> np.ndarray:
    """Moyenne de torch.distributions.ContinuousBernoulli(logits=...) (float32)."""
    logits = logits.astype(np.float32)
    eps = np.finfo(np.float32).eps
    p = 1.0 / (1.0 + np.exp(-logits))
    p = np.clip(p, eps, 1 - eps).astype(np.float32)
    lo, hi = 0.499, 0.501
    outside = (p <= lo) | (p >= hi)
    cut = np.where(outside, p, np.float32(lo))
    mus = cut / (2.0 * cut - 1.0) + 1.0 / (np.log1p(-cut) - np.log(cut))
    x = p - 0.5
    taylor = 0.5 + (1.0 / 3.0 + 16.0 / 45.0 * x ** 2) * x
    return np.where(outside, mus, taylor).astype(np.float32)


_ENGINES: dict = {}


def run(wav: Path, midi_out: Path, int8: bool = False, threads: int | None = None,
        batch: int = 1) -> dict:
    from transkun.Data import writeMidi

    from ..transcribe import read_wav, default_threads

    threads = threads or default_threads()
    key = (int8, threads)
    if key not in _ENGINES:
        _ENGINES[key] = TranskunOnnx(int8=int8, threads=threads)
    eng = _ENGINES[key]
    fs, audio = read_wav(wav)
    if fs != eng.fs:
        raise ValueError(f"Fréquence {fs} Hz, Transkun attend {eng.fs} Hz.")
    notes = eng.transcribe(audio, batch=batch)
    midi = writeMidi(notes)
    midi_out.parent.mkdir(parents=True, exist_ok=True)
    midi.write(str(midi_out))
    n = sum(len(i.notes) for i in midi.instruments)
    return {"model": f"Transkun 2.0 ({eng.variant}, onnxruntime)", "notes": n, "device": "cpu",
            "threads": threads}
