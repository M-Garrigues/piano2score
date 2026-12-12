"""Orchestration : ingest -> transcribe -> score -> engrave, avec mesure des temps."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from . import STAGES

MIDI_SUFFIXES = {".mid", ".midi"}


def _is_midi(path: str | None) -> bool:
    return bool(path) and Path(path).suffix.lower() in MIDI_SUFFIXES and Path(path).is_file()


def _pretty_title(title: str) -> str:
    """« chopin_op28_4_ilic » -> « chopin op28 4 ilic » (le nom de fichier sert de titre)."""
    t = (title or "Transcription").replace("_", " ").strip()
    return t[:120] or "Transcription"


def run(source: str, out_dir: str, stage: str = "pdf", midi: str | None = None,
        backend: str = "auto", device: str = "cpu") -> dict:
    """Exécute la chaîne et renvoie un résumé (chemins produits, temps, infos par étape).

    source  : URL (YouTube…) ou fichier local audio/vidéo. Un fichier .mid est traité comme --midi.
    out_dir : dossier de sortie (créé si besoin ; les fichiers existants sont remplacés).
    stage   : "midi", "score" ou "pdf" (arrêt après l'étape indiquée).
    midi    : MIDI de jeu existant ; saute l'ingestion et la transcription audio -> MIDI.
    backend : moteur MIDI -> partition : "auto" (DuET puis repli), "duet", "music21".
    """
    if stage not in STAGES:
        raise ValueError(f"stage doit être l'un de {STAGES}, pas {stage!r}")
    if midi is None and _is_midi(source):
        midi = source
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    # None = étape non exécutée (sautée par --midi ou arrêtée par --stage)
    timings: dict[str, float | None] = {"ingest": None, "transcribe": None, "score": None,
                                        "engrave": None}
    result: dict = {"source": source, "out_dir": str(out.resolve()), "stage": stage,
                    "files": {}, "steps": {}}
    t_total = time.perf_counter()
    perf_mid = out / "performance.mid"
    audio_duration = None

    def _finish():
        timings["total"] = round(time.perf_counter() - t_total, 3)
        timings["audio_duration"] = audio_duration
        if audio_duration and timings["total"]:
            timings["rtf_total"] = round(timings["total"] / audio_duration, 3)
        (out / "timings.json").write_text(json.dumps(timings, indent=2) + "\n", encoding="utf-8")
        result["timings"] = timings
        result["files"]["timings"] = str(out / "timings.json")
        (out / "run.json").write_text(json.dumps(result, indent=2, ensure_ascii=False,
                                                 default=str) + "\n", encoding="utf-8")
        return result

    title = Path(source).stem if source and not source.startswith("http") else "Transcription"

    # 1-2. audio -> MIDI de jeu
    if midi:
        if Path(midi).resolve() != perf_mid.resolve():
            shutil.copyfile(midi, perf_mid)
        result["steps"]["transcribe"] = {"skipped": True, "midi": str(Path(midi).resolve())}
        title = Path(source).stem if source and not _is_midi(source) and not source.startswith("http") \
            else Path(midi).stem
        if title in ("performance", "perf"):
            title = Path(midi).resolve().parent.name or title
    else:
        from . import ingest, transcribe

        t = time.perf_counter()
        meta = ingest.run(source, out)
        timings["ingest"] = round(time.perf_counter() - t, 3)
        audio_duration = meta.get("audio_duration_s")
        title = meta.get("title") or title
        result["steps"]["ingest"] = meta
        result["files"]["audio"] = str(out / "audio.wav")

        t = time.perf_counter()
        result["steps"]["transcribe"] = transcribe.run(out / "audio.wav", perf_mid, device=device)
        timings["transcribe"] = round(time.perf_counter() - t, 3)
    result["files"]["performance_midi"] = str(perf_mid)
    if audio_duration is None:
        try:
            import pretty_midi

            audio_duration = round(float(pretty_midi.PrettyMIDI(str(perf_mid)).get_end_time()), 3)
            result["audio_duration_from"] = "midi_end_time"
        except Exception:  # noqa: BLE001
            pass
    title = _pretty_title(title)
    result["title"] = title
    if stage == "midi":
        return _finish()

    # 3. MIDI -> MusicXML
    from . import score

    t = time.perf_counter()
    result["steps"]["score"] = score.run(perf_mid, out, title, backend=backend, device=device)
    timings["score"] = round(time.perf_counter() - t, 3)
    result["files"]["musicxml"] = str(out / "score.musicxml")
    result["files"]["review"] = str(out / "review.json")
    if stage == "score":
        return _finish()

    # 4. MusicXML -> PDF
    from . import engrave

    t = time.perf_counter()
    result["steps"]["engrave"] = engrave.run(out / "score.musicxml", out)
    timings["engrave"] = round(time.perf_counter() - t, 3)
    result["files"]["pdf"] = str(out / "score.pdf")
    result["files"]["preview_png"] = str(out / "score-page1.png")
    return _finish()
