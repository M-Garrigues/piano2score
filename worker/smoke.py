"""Essai de fumée de l'image du worker, sans AWS : la vraie chaîne sur un court extrait.

    python smoke.py [audio] [--max-rss-mb N]

Sans fichier : 12 s de piano synthétique (gamme et accords, harmoniques amorties) générés ici,
donc aucun enregistrement sous droits dans le dépôt. Vérifie PDF, MusicXML, MIDI et aperçu, puis
affiche les temps et le pic mémoire. Lancé par scripts/deploy.sh avant de pousser l'image (docker) puis sur Lambda
(événement {"smoke": true}), et par la CI.
"""
from __future__ import annotations

import argparse
import json
import resource
import sys
import tempfile
import time
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import worker  # noqa: E402


def synth(path: Path, seconds: float = 12.0, sr: int = 44100) -> None:
    t = np.arange(int(seconds * sr)) / sr
    y = np.zeros_like(t)
    scale = [60, 62, 64, 65, 67, 69, 71, 72]
    events = [(i * 0.5, [p]) for i, p in enumerate(scale)]
    events += [(4.5 + i, ch) for i, ch in enumerate([[48, 60, 64, 67], [53, 60, 65, 69], [55, 59, 62, 67],
                                                     [48, 55, 64, 72]] * 2)]
    for start, pitches in events:
        for p in pitches:
            f = 440 * 2 ** ((p - 69) / 12)
            seg = t[t >= start] - start
            env = np.exp(-3 * seg) * np.minimum(seg / 0.005, 1)
            tone = sum(np.sin(2 * np.pi * f * k * seg) / k ** 1.5 for k in range(1, 6))
            y[t >= start] += 0.12 * env * tone
    y = np.clip(y / max(1e-9, np.abs(y).max()) * 0.8, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((y * 32767).astype("<i2").tobytes())


def run(audio: str | None = None) -> dict:
    """Chaîne complète sur `audio` (ou l'extrait synthétique) ; rapport JSON (temps, mémoire, manquants)."""
    with tempfile.TemporaryDirectory() as d:
        src = Path(audio) if audio else Path(d) / "Essai synthetique.wav"
        if not audio:
            synth(src)
        dur = worker.probe_duration(src)
        out = Path(d) / "out"
        out.mkdir()
        t0 = time.monotonic()
        res = worker.run_pipeline(src, out, "Essai", "piano2score", timeout=840)
        wall = time.monotonic() - t0
        return {"audio_s": dur, "wall_s": round(wall, 1),
                "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024),
                "timings": res.get("timings"), "warnings": worker.warnings_of(res, out),
                "missing": [n for n in worker.RESULTS.values() if not (out / n).exists()],
                "pdf_bytes": (out / "score.pdf").stat().st_size if (out / "score.pdf").exists() else 0}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("audio", nargs="?")
    ap.add_argument("--max-rss-mb", type=float, default=0, help="échoue si le pic mémoire dépasse N Mo")
    a = ap.parse_args()
    report = run(a.audio)
    print(json.dumps(report, ensure_ascii=False))
    if report["missing"]:
        print(f"smoke : fichiers manquants {report['missing']}", file=sys.stderr)
        return 1
    if a.max_rss_mb and report["peak_rss_mb"] > a.max_rss_mb:
        print(f"smoke : pic mémoire {report['peak_rss_mb']} Mo > {a.max_rss_mb:.0f} Mo", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
