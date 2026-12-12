"""MIDI de jeu -> partition MusicXML.

Voie principale : DuET (Zeng & Wang 2026, code MIT, poids CC BY-NC 4.0 sur Hugging Face
`Wayne42/DuET`). DuET sort un MusicXML déjà « lisible » (armure, orthographe, mains,
mesures) et un `review.json` des passages incertains.

Plan B (si DuET est absent ou échoue) : quantification simple maison + music21
(tempo global estimé par autocorrélation, grille à la double croche, mains séparées au do 4,
armure par l'algorithme de Krumhansl de music21). Beaucoup moins bon sur le rythme.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import traceback
from pathlib import Path
from xml.sax.saxutils import escape

DUET_MODEL_ID = os.environ.get("P2S_DUET_MODEL", "Wayne42/DuET")

_DUET = None


# --------------------------------------------------------------------------- DuET
def _load_duet(device: str = "cpu"):
    global _DUET
    if _DUET is None:
        from duet import DuET

        _DUET = DuET.from_pretrained(DUET_MODEL_ID, device=device)
    # Décodage autorégressif = beaucoup de petites multiplications : 1 fil est presque aussi
    # rapide que 4 sur machine libre, et 15x plus rapide quand les cœurs sont partagés
    # (mesuré : 45 s contre > 10 min pour 110 s d'audio sous charge).
    import torch

    torch.set_num_threads(int(os.environ.get("P2S_DUET_THREADS", "1")))
    return _DUET


def _run_duet(perf_mid: Path, out_dir: Path, title: str, device: str) -> dict:
    model = _load_duet(device)
    work = out_dir / "duet"
    if work.exists():
        shutil.rmtree(work)
    report = model.transcribe(str(perf_mid), str(work), title=title)
    shutil.copyfile(work / "score.musicxml", out_dir / "score.musicxml")
    review = json.loads((work / "review.json").read_text(encoding="utf-8"))
    eng = (report or {}).get("engraving", {}) if isinstance(report, dict) else {}
    return {
        "backend": "duet",
        "model": DUET_MODEL_ID,
        "model_version": (report or {}).get("model_version") if isinstance(report, dict) else None,
        "engraving_version": eng.get("version"),
        "windows": len((report or {}).get("windows", [])) if isinstance(report, dict) else None,
        "review": review,
    }


# ------------------------------------------------------------------ Plan B (music21)
def _estimate_beat(onsets, weights):
    """Tempo global (s/temps) et phase par autocorrélation d'un train d'impulsions à 100 Hz."""
    import numpy as np

    fps = 100
    n = int(max(onsets) * fps) + 2
    env = np.zeros(n)
    for t, w in zip(onsets, weights):
        env[int(t * fps)] += w
    # lissage léger
    env = np.convolve(env, np.hanning(7), mode="same")
    env -= env.mean()
    ac = np.correlate(env, env, mode="full")[n - 1:]
    best, best_score = 0.6, -1e18
    for bpm in np.arange(40, 200, 0.5):
        lag = 60.0 * fps / bpm
        i = int(round(lag))
        if i >= len(ac):
            continue
        # préférence douce pour ~90 bpm (évite les erreurs d'octave de tempo)
        prior = np.exp(-0.5 * (np.log2(bpm / 90.0) / 0.9) ** 2)
        score = ac[i] * prior
        if score > best_score:
            best, best_score = 60.0 / bpm, score
    beat = best
    # phase : maximise le poids des attaques proches de la grille de temps
    ons, w = np.asarray(onsets), np.asarray(weights)
    best_phase, best_fit = 0.0, -1
    for ph in np.linspace(0, beat, 24, endpoint=False):
        d = np.abs(((ons - ph) / beat + 0.5) % 1.0 - 0.5)
        fit = float((w * np.exp(-(d / 0.08) ** 2)).sum())
        if fit > best_fit:
            best_phase, best_fit = ph, fit
    return beat, best_phase


def _run_music21(perf_mid: Path, out_dir: Path, title: str) -> dict:
    import numpy as np
    import pretty_midi
    from music21 import (chord, clef, key, layout, metadata, meter, note, stream,
                         tempo)

    pm = pretty_midi.PrettyMIDI(str(perf_mid))
    notes = sorted((n for i in pm.instruments if not i.is_drum for n in i.notes),
                   key=lambda n: (n.start, n.pitch))
    if not notes:
        raise ValueError("MIDI vide")
    beat, phase = _estimate_beat([n.start for n in notes], [n.velocity / 127 for n in notes])
    grid = 4  # double croche
    q = lambda t: max(0, round((t - phase) / beat * grid)) / grid  # noqa: E731

    parts = {"R": {}, "L": {}}
    for n in notes:
        hand = "R" if n.pitch >= 60 else "L"
        on = q(n.start)
        dur = max(1 / grid, q(n.end) - on)
        parts[hand].setdefault(on, []).append((n.pitch, dur))

    analysis_stream = stream.Stream()
    for n in notes:  # profil pondéré par la durée jouée (cap 2 s)
        analysis_stream.append(note.Note(n.pitch, quarterLength=min(8.0, max(0.25, round(
            (n.end - n.start) / beat * 4) / 4))))
    k = analysis_stream.analyze("key")

    score = stream.Score()
    score.metadata = metadata.Metadata(title=title)
    score.metadata.composer = "Transcription automatique (Transkun + repli music21)"
    total = max(max(parts["R"] or [0]), max(parts["L"] or [0])) + 4
    for hand, cl in (("R", clef.TrebleClef()), ("L", clef.BassClef())):
        p = stream.Part()
        p.id = hand
        p.insert(0, cl)
        p.insert(0, meter.TimeSignature("4/4"))
        p.insert(0, key.KeySignature(k.sharps))
        if hand == "R":
            p.insert(0, tempo.MetronomeMark(number=round(60 / beat)))
        onsets = sorted(parts[hand])
        for idx, on in enumerate(onsets):
            nxt = onsets[idx + 1] if idx + 1 < len(onsets) else total
            group = parts[hand][on]
            dur = min(min(d for _, d in group), nxt - on)
            dur = max(dur, 1 / grid)
            pitches = sorted({pi for pi, _ in group})
            el = note.Note(pitches[0]) if len(pitches) == 1 else chord.Chord(pitches)
            for p_ in el.pitches:
                # music21 pose un bécarre explicite sur les notes créées depuis un entier MIDI :
                # on l'enlève pour que makeNotation décide selon l'armure.
                if p_.accidental is not None and p_.accidental.name == "natural":
                    p_.accidental = None
            el.quarterLength = dur
            p.insert(on, el)
        p.makeRests(fillGaps=True, inPlace=True, timeRangeFromBarDuration=False)
        score.insert(0, p)
    score.insert(0, layout.StaffGroup(list(score.parts), symbol="brace", barTogether=True))
    score = score.makeNotation()
    # orthographe des altérations selon l'armure estimée
    for el in score.recurse().getElementsByClass(["Note", "Chord"]):
        for p_ in (el.pitches if hasattr(el, "pitches") else [el.pitch]):
            if p_.accidental is None:
                continue
            if (k.sharps < 0 and p_.accidental.name == "sharp") or \
                    (k.sharps > 0 and p_.accidental.name == "flat"):
                p_.getEnharmonic(inPlace=True)
    score.write("musicxml", fp=str(out_dir / "score.musicxml"))
    return {
        "backend": "music21-fallback",
        "beat_seconds": round(beat, 4),
        "bpm": round(60 / beat, 1),
        "key": str(k),
        "review": {"items": []},
    }


# ----------------------------------------------------------- corrections de présentation
def polish_musicxml(path: Path, title: str, credit: str) -> list[str]:
    """Retouches légères, sans toucher aux notes :
    - titre de l'œuvre (DuET met le nom du fichier) ;
    - remplacement du crédit interne « score model + Transkun… » par une mention lisible ;
    - suppression du nom de partie « Piano » répété en marge (inutile pour un seul piano).
    """
    xml = path.read_text(encoding="utf-8")
    done = []
    t = escape(title)
    new, n = re.subn(r"<work-title>.*?</work-title>", f"<work-title>{t}</work-title>", xml, count=1)
    if n:
        xml, _ = new, done.append("title")
    new, n = re.subn(r'<creator type="arranger">.*?</creator>',
                     f'<creator type="arranger">{escape(credit)}</creator>', xml, count=1)
    if n:
        xml, _ = new, done.append("credit")
    new, n = re.subn(r"<part-name>Piano</part-name>",
                     '<part-name print-object="no">Piano</part-name>', xml)
    if n:
        xml, _ = new, done.append("hide-part-name")
    path.write_text(xml, encoding="utf-8")
    return done


# ---------------------------------------------------------------------------- entrée
def run(perf_mid: Path, out_dir: Path, title: str, backend: str = "auto",
        device: str = "cpu") -> dict:
    """Écrit out_dir/score.musicxml et out_dir/review.json. backend : auto | duet | music21."""
    info: dict = {}
    errors = []
    if backend in ("auto", "duet"):
        try:
            info = _run_duet(perf_mid, out_dir, title, device)
        except Exception as exc:  # noqa: BLE001
            errors.append({"backend": "duet", "error": f"{type(exc).__name__}: {exc}",
                           "traceback": traceback.format_exc(limit=5)})
            if backend == "duet":
                raise
    if not info:
        info = _run_music21(perf_mid, out_dir, title)
    review = info.pop("review", {}) or {}
    items = review.get("items", []) if isinstance(review, dict) else []
    # Contrat : review.json est une liste JSON (vide si le moteur ne signale rien).
    # Le fichier DuET complet (avec en-tête et compteurs) reste dans duet/review.json.
    (out_dir / "review.json").write_text(
        json.dumps(items, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    info["review_counts"] = review.get("counts", {}) if isinstance(review, dict) else {}
    credit = ("Transcription automatique : Transkun V2 + DuET" if info["backend"] == "duet"
              else "Transcription automatique : Transkun V2 + quantification music21 (repli)")
    info["polish"] = polish_musicxml(out_dir / "score.musicxml", title, credit)
    info["review_items"] = len(items)
    if errors:
        info["errors"] = errors
    return info
