"""Temps et premiers temps estimés sur l'audio avec Beat This! (Foscarin et al., ISMIR 2024).

Code MIT (paquet PyPI `beat-this`, github.com/CPJKU/beat_this) ; checkpoint « final0 »
téléchargé au premier appel depuis cloud.cp.jku.at puis mis en cache par torch.hub
(`~/.cache/torch/hub/checkpoints/beat_this-final0.ckpt`, 80 Mo).

Sans audio (entrée MIDI seule), on synthétise un rendu « piano » rudimentaire du MIDI de jeu
(sinusoïdes amorties + bruit d'attaque) et on le donne à Beat This! : le modèle ne voit que des
attaques et des hauteurs, ce qui suffit pour la pulsation. Le résultat est marqué
`source: midi-synth` et traité comme moins fiable.
"""

from __future__ import annotations

import os
import time
import wave
from pathlib import Path

import numpy as np

SR = 22050          # fréquence attendue par Beat This!
_MODEL = None


def _load_model(device: str = "cpu"):
    global _MODEL
    if _MODEL is None:
        from beat_this.inference import Audio2Beats

        _MODEL = Audio2Beats(checkpoint_path=os.environ.get("P2S_BEAT_MODEL", "final0"),
                             device=device, dbn=False)
    return _MODEL


def read_wav(path: Path) -> tuple[np.ndarray, int]:
    """WAV PCM 16 bits (sortie ffmpeg de `ingest`) -> signal mono float32, fréquence."""
    with wave.open(str(path)) as w:
        sr, n, ch, width = w.getframerate(), w.getnframes(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(n)
    if width != 2:
        raise ValueError(f"WAV {width * 8} bits non pris en charge (16 bits attendus)")
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    return x, sr


def synth_midi(pm, sr: int = SR) -> np.ndarray:
    """Rendu additif très simple d'un MIDI de jeu (pour la pulsation seulement)."""
    end = pm.get_end_time() + 1.0
    out = np.zeros(int(end * sr) + 1, dtype=np.float32)
    # pédale de sustain : prolonge les notes jusqu'au relâchement
    import bisect

    cc = sorted((c.time, c.value) for i in pm.instruments for c in i.control_changes if c.number == 64)
    cc_t = [t for t, _ in cc]
    rng = np.random.default_rng(0)
    for inst in pm.instruments:
        if inst.is_drum:
            continue
        for n in inst.notes:
            stop = n.end
            j = bisect.bisect_right(cc_t, n.end) - 1
            if j >= 0 and cc[j][1] >= 64:
                stop = next((t for t, v in cc[j + 1:] if v < 64), n.end + 2.0)
            dur = min(max(stop - n.start, 0.05) + 0.15, 4.0)
            i0 = int(n.start * sr)
            m = min(int(dur * sr), len(out) - i0)
            if m <= 0:
                continue
            t = np.arange(m, dtype=np.float32) / sr
            f0 = 440.0 * 2 ** ((n.pitch - 69) / 12)
            tau = float(np.clip(1.2 * (261.6 / f0) ** 0.6, 0.15, 3.0))
            env = np.exp(-t / tau)
            rel = max(0, m - int(0.1 * sr))
            env[rel:] *= np.linspace(1, 0, m - rel, dtype=np.float32)
            sig = np.zeros(m, dtype=np.float32)
            for k in range(1, 7):
                if f0 * k < sr / 2:
                    sig += np.sin(2 * np.pi * f0 * k * t) / k
            na = min(m, int(0.012 * sr))
            sig[:na] += rng.standard_normal(na).astype(np.float32) * np.linspace(1, 0, na) * 0.6
            out[i0:i0 + m] += (n.velocity / 127.0) ** 1.6 * env * sig
    peak = float(np.abs(out).max()) or 1.0
    return out / peak * 0.8


def track(audio_path: Path | None = None, pm=None, device: str = "cpu",
          threads: int | None = None) -> dict:
    """Temps et premiers temps (s). Audio si fourni, sinon rendu synthétique du MIDI."""
    import torch

    t0 = time.perf_counter()
    if threads is None:
        threads = int(os.environ.get("P2S_BEAT_THREADS", os.environ.get("P2S_THREADS", "2")))
    prev = torch.get_num_threads()
    torch.set_num_threads(max(1, threads))
    try:
        model = _load_model(device)
        if audio_path is not None:
            x, sr = read_wav(Path(audio_path))
            source = "audio"
        else:
            x, sr = synth_midi(pm), SR
            source = "midi-synth"
        beats, downbeats = model(x, sr)
    finally:
        torch.set_num_threads(prev)
    return {"source": source, "beats": [round(float(b), 4) for b in beats],
            "downbeats": [round(float(b), 4) for b in downbeats],
            "seconds": round(time.perf_counter() - t0, 3)}


def window(beat_info: dict, start: float, end: float) -> dict:
    """Restriction (et remise à zéro) des temps à [start, end[ (chapitres)."""
    sel = lambda xs: [round(x - start, 4) for x in xs if start <= x < end]  # noqa: E731
    res = {**beat_info, "beats": sel(beat_info["beats"]), "downbeats": sel(beat_info["downbeats"]),
           "offset": start}
    if isinstance(beat_info.get("explore_this"), dict):      # second suiveur (--meter-robust)
        res["explore_this"] = window(beat_info["explore_this"], start, end)
    return res
