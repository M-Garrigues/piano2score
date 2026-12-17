"""Exécution des systèmes comparés sur les extraits des bancs A et B.

Systèmes :
- p2s        : notre chaîne (.venv/bin/p2s), en sous-processus.
               * audio  -> performance.mid (banc A, --stage midi)
               * audio  -> score.musicxml (banc B, niveau ii, chaîne complète)
               * MIDI de référence -> score.musicxml (banc B, niveau i, --midi)
- rubato     : Rubato (AGPL) dans .venv-rubato, CPU ; modes midi et score.
- naive_m21  : base naïve « import MIDI quantifié » (music21, quantification à la double croche),
               sur le MIDI de référence (niveau i) ; équivalent de l'import MIDI d'un éditeur.

Chaque exécution écrit run.json (code retour, temps réel, pic de RSS) dans son dossier.
Idempotent : une exécution réussie n'est pas refaite (sauf --force).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import P2S, RUBATO_BIN, RUBATO_CKPT, RUNS, save_json  # noqa: E402
from timed import run_timed  # noqa: E402

RUBATO_THREADS = int(os.environ.get("BENCH_RUBATO_THREADS", "2"))
# Nombre de fils fixé pour des mesures reproductibles et comparables à Rubato (2 fils).
os.environ.setdefault("P2S_THREADS", "2")        # Transkun (audio -> MIDI)
os.environ.setdefault("P2S_DUET_THREADS", "2")   # DuET (MIDI -> partition)
P2S_TIMEOUT = float(os.environ.get("BENCH_P2S_TIMEOUT", "1800"))


RUN_FILE = "bench_run.json"  # p2s écrit déjà son propre run.json


def _done(d: Path, expect: str) -> bool:
    r = d / RUN_FILE
    if not r.exists() or not (d / expect).exists():
        return False
    return json.loads(r.read_text()).get("returncode") == 0


def p2s_available() -> tuple[bool, str]:
    if not P2S.exists():
        return False, f"{P2S} absent"
    try:
        r = subprocess.run([str(P2S), "--help"], capture_output=True, text=True, timeout=120)
    except Exception as e:  # noqa: BLE001
        return False, repr(e)
    return r.returncode == 0, (r.stdout + r.stderr)[-2000:]


def run_p2s(src: str, out: Path, stage: str | None = None, midi: str | None = None,
            expect: str = "score.musicxml", force: bool = False, extra: list[str] | None = None) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    if _done(out, expect) and not force:
        return json.loads((out / RUN_FILE).read_text())
    cmd = [str(P2S)] + ([src] if src else []) + ["-o", str(out)]
    if stage:
        cmd += ["--stage", stage]
    if midi:
        cmd += ["--midi", midi]
    cmd += list(extra or [])
    print("  $", " ".join(cmd), flush=True)
    r = run_timed(cmd, timeout=P2S_TIMEOUT, log_path=str(out / "log.txt"))
    r.update(cmd=cmd, ok=(out / expect).exists())
    save_json(out / RUN_FILE, r)
    return r


def run_rubato(audio: str, out: Path, mode: str, force: bool = False) -> dict:
    """mode = 'score' (-> score.musicxml) ou 'midi' (-> performance.mid)."""
    out.mkdir(parents=True, exist_ok=True)
    expect = "score.musicxml" if mode == "score" else "performance.mid"
    rj = out / f"run_{mode}.json"
    if rj.exists() and (out / expect).exists() and not force:
        return json.loads(rj.read_text())
    stem = Path(audio).stem
    cmd = [str(RUBATO_BIN / "rubato"), str(RUBATO_CKPT), audio, "--mode", mode, "--device", "cpu",
           "--threads", str(RUBATO_THREADS), "--out-dir", str(out)]
    print("  $", " ".join(cmd), flush=True)
    r = run_timed(cmd, timeout=3600, log_path=str(out / f"log_{mode}.txt"))
    txt = out / f"{stem}.{mode}.txt"
    t0 = time.perf_counter()
    conv = subprocess.run([str(RUBATO_BIN / "intermo-lite"), mode, str(txt), str(out / expect)],
                          capture_output=True, text=True)
    r.update(convert_s=time.perf_counter() - t0, convert_rc=conv.returncode,
             convert_err=conv.stderr[-500:], cmd=cmd, ok=(out / expect).exists())
    save_json(rj, r)
    return r


def run_naive_m21(midi: str, out: Path, force: bool = False) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    if _done(out, "score.musicxml") and not force:
        return json.loads((out / RUN_FILE).read_text())
    import music21 as m21
    t0 = time.perf_counter()
    try:
        s = m21.converter.parse(midi, quantizePost=True, quarterLengthDivisors=(4, 3))
        s.write("musicxml", fp=str(out / "score.musicxml"))
        rc = 0
    except Exception as e:  # noqa: BLE001
        rc = repr(e)[:300]
    r = {"returncode": rc, "wall_s": time.perf_counter() - t0, "ok": (out / "score.musicxml").exists()}
    save_json(out / RUN_FILE, r)
    return r


def run_all(manifest: dict, systems: list[str], force: bool = False) -> None:
    A, B = manifest["A"], manifest["B"]
    if "timing" in systems:
        run_timing(manifest, force)
    if "rubato" in systems:
        for it in B:
            print(f"[rubato] B {it['id']}", flush=True)
            run_rubato(it["audio"], RUNS / "rubato" / "B" / it["id"], "score", force)
            run_rubato(it["audio"], RUNS / "rubato" / "B" / it["id"], "midi", force)
        for it in A:
            print(f"[rubato] A {it['id']}", flush=True)
            run_rubato(it["audio"], RUNS / "rubato" / "A" / it["id"], "midi", force)
    if "naive_m21" in systems:
        for it in B:
            run_naive_m21(it["ref_perf_midi"], RUNS / "naive_m21" / "B_refmidi" / it["id"], force)
    if "p2s" in systems:
        ok, msg = p2s_available()
        if not ok:
            print("[p2s] indisponible :", msg[-300:], flush=True)
            return
        for it in B:
            print(f"[p2s] B audio {it['id']}", flush=True)
            run_p2s(it["audio"], RUNS / "p2s" / "B" / it["id"], expect="score.pdf", force=force)
            print(f"[p2s] B MIDI réf {it['id']}", flush=True)
            run_p2s(None, RUNS / "p2s" / "B_refmidi" / it["id"], stage="score",
                    midi=it["ref_perf_midi"], expect="score.musicxml", force=force)
        for it in A:
            print(f"[p2s] A {it['id']}", flush=True)
            run_p2s(it["audio"], RUNS / "p2s" / "A" / it["id"], stage="midi",
                    expect="performance.mid", force=force)


def timing_items(manifest) -> list[dict]:
    """Banc D « propre » : un extrait de 60 s et une pièce entière (~155 s), à lancer machine au calme."""
    a = next(it for it in manifest["A"] if it["id"].startswith("A05"))
    b = next(it for it in manifest["B"] if it["id"].startswith("B06"))
    from common import MAESTRO
    full = MAESTRO / "audio" / b["audio_filename"]
    return [{"id": "T1_extrait_60s", "audio": a["audio"], "duration": a["duration"]},
            {"id": "T2_piece_entiere_Chopin_op10_12", "audio": str(full), "duration": None}]


def run_timing(manifest, force: bool = False) -> None:
    import soundfile as sf
    for it in timing_items(manifest):
        dur = it["duration"] or sf.info(it["audio"]).duration
        print(f"[timing] {it['id']} ({dur:.0f} s)", flush=True)
        r1 = run_p2s(it["audio"], RUNS / "timing" / "p2s" / it["id"], expect="score.pdf", force=force)
        r2 = run_rubato(it["audio"], RUNS / "timing" / "rubato" / it["id"], "score", force)
        save_json(RUNS / "timing" / f"{it['id']}.json", {"audio_s": dur, "p2s": r1, "rubato_score": r2})
