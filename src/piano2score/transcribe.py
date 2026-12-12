"""Audio -> MIDI de jeu avec Transkun V2 (paquet pip `transkun` 2.0.1, poids inclus)."""

from __future__ import annotations

import importlib.resources
import os
import wave
from pathlib import Path

import numpy as np

_MODEL = None


def default_threads() -> int:
    """Nombre de fils PyTorch : P2S_THREADS, sinon les cœurs laissés libres par la charge.

    Sur une machine partagée, prendre tous les cœurs alors qu'ils sont déjà occupés
    (sur-souscription OpenMP) ralentit Transkun d'un facteur 5 à 8 (mesuré).
    """
    env = os.environ.get("P2S_THREADS")
    if env:
        return max(1, int(env))
    cpus = os.cpu_count() or 1
    try:
        load = os.getloadavg()[0]
    except OSError:
        load = 0.0
    return max(1, min(cpus, cpus - int(round(load))))


def _set_threads() -> int:
    import torch

    n = default_threads()
    torch.set_num_threads(n)
    return n


def load_model(device: str = "cpu"):
    """Charge le checkpoint Transkun 2.0 livré dans la wheel (une seule fois par processus)."""
    global _MODEL
    if _MODEL is not None:
        return _MODEL
    import moduleconf
    import torch

    res = importlib.resources.files("transkun.pretrained")
    with importlib.resources.as_file(res / "2.0.conf") as conf_path, \
            importlib.resources.as_file(res / "2.0.pt") as weight_path:
        conf = moduleconf.parseFromFile(str(conf_path))["Model"]
        model = conf.module.TransKun(conf=conf.config)
        ckpt = torch.load(weight_path, map_location="cpu", weights_only=False)
        state = ckpt.get("best_state_dict", ckpt.get("state_dict"))
        model.load_state_dict(state, strict=True)
    _MODEL = model.to(device).eval()
    return _MODEL


def read_wav(path: Path) -> tuple[int, np.ndarray]:
    with wave.open(str(path), "rb") as w:
        if w.getsampwidth() != 2:
            raise ValueError("WAV 16 bits attendu (produit par ingest).")
        fs, ch = w.getframerate(), w.getnchannels()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
    return fs, (data.reshape(-1, ch).astype(np.float32) / 32768.0)


def run(wav: Path, midi_out: Path, device: str = "cpu") -> dict:
    import warnings

    import torch
    from transkun.Data import writeMidi

    threads = _set_threads()
    model = load_model(device)
    fs, audio = read_wav(wav)
    if fs != model.fs:
        raise ValueError(f"Fréquence {fs} Hz, Transkun attend {model.fs} Hz.")
    x = torch.from_numpy(audio).to(device)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        with torch.inference_mode():
            notes = model.transcribe(x, stepInSecond=None, segmentSizeInSecond=None,
                                     discardSecondHalf=False)
    midi = writeMidi(notes)
    midi_out.parent.mkdir(parents=True, exist_ok=True)
    midi.write(str(midi_out))
    n = sum(len(i.notes) for i in midi.instruments)
    return {"model": "Transkun 2.0 (pip transkun 2.0.1)", "notes": n, "device": device,
            "threads": threads}
