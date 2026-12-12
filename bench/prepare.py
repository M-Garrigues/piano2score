"""Préparation des données des bancs A et B.

- Télécharge seulement les WAV nécessaires du zip MAESTRO v3 (108 Go) via HTTP Range (remotezip).
- Banc A : 60 premières secondes de 10 pièces du split test, MIDI de référence recadré.
- Banc B : extraits (≈30 s, coupés sur une barre de mesure grâce aux annotations ASAP)
  avec MIDI de jeu de référence, partition MusicXML de référence recadrée et métadonnées.

Idempotent : ne refait pas ce qui existe déjà.
"""
from __future__ import annotations

import copy
import json
import shutil
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pretty_midi
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (ASAP, BENCH_A_COMPOSERS, BENCH_A_N, BENCH_A_SECONDS, BENCH_B_MAX_SECONDS,
                    BENCH_B_PERFS, BENCH_B_TARGET_SECONDS, BENCH_DATA, MAESTRO, MAESTRO_URL,
                    save_json, slug)

AUDIO_CACHE = MAESTRO / "audio"


def maestro_meta() -> pd.DataFrame:
    return pd.read_csv(MAESTRO / "maestro-v3.0.0.csv")


def fetch_maestro_wav(rel: str) -> Path:
    """Extrait un WAV du zip distant MAESTRO (requêtes HTTP Range)."""
    out = AUDIO_CACHE / rel
    if out.exists():
        return out
    from remotezip import RemoteZip
    out.parent.mkdir(parents=True, exist_ok=True)
    print(f"  téléchargement (range) {rel}", flush=True)
    with RemoteZip(MAESTRO_URL + "maestro-v3.0.0.zip") as z:
        tmp = out.with_suffix(".part")
        with z.open("maestro-v3.0.0/" + rel) as src, open(tmp, "wb") as dst:
            shutil.copyfileobj(src, dst, 1 << 20)
        tmp.rename(out)
    return out


def maestro_midi(rel: str) -> pretty_midi.PrettyMIDI:
    with zipfile.ZipFile(MAESTRO / "maestro-v3.0.0-midi.zip") as z:
        name = "maestro-v3.0.0/" + rel
        out = MAESTRO / "midi" / rel
        if not out.exists():
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(z.read(name))
    return pretty_midi.PrettyMIDI(str(out))


def crop_audio(src: Path, dst: Path, t0: float, t1: float) -> float:
    info = sf.info(str(src))
    sr = info.samplerate
    a, b = int(round(t0 * sr)), int(round(min(t1, info.duration) * sr))
    x, _ = sf.read(str(src), start=a, stop=b, dtype="int16", always_2d=True)
    dst.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(dst), x, sr, subtype="PCM_16")
    return (b - a) / sr


def crop_midi(pm: pretty_midi.PrettyMIDI, t0: float, t1: float) -> pretty_midi.PrettyMIDI:
    """Garde les notes dont l'attaque est dans [t0, t1[, décale de -t0, tronque à t1."""
    out = pretty_midi.PrettyMIDI(resolution=pm.resolution, initial_tempo=120.0)
    for inst in pm.instruments:
        ni = pretty_midi.Instrument(program=inst.program, is_drum=inst.is_drum, name=inst.name)
        for n in inst.notes:
            if t0 <= n.start < t1:
                ni.notes.append(pretty_midi.Note(n.velocity, n.pitch, n.start - t0,
                                                 max(min(n.end, t1) - t0, n.start - t0 + 0.01)))
        # état de la pédale au début + événements dans la fenêtre
        for num in {c.number for c in inst.control_changes}:
            ccs = [c for c in inst.control_changes if c.number == num]
            before = [c for c in ccs if c.time < t0]
            if before:
                ni.control_changes.append(pretty_midi.ControlChange(num, before[-1].value, 0.0))
            ni.control_changes += [pretty_midi.ControlChange(c.number, c.value, c.time - t0)
                                   for c in ccs if t0 <= c.time < t1]
        ni.control_changes.sort(key=lambda c: c.time)
        out.instruments.append(ni)
    return out


# ---------------------------------------------------------------- banc A
def prepare_a() -> list[dict]:
    m = maestro_meta()
    t = m[(m.split == "test") & (m.duration >= BENCH_A_SECONDS + 10)].sort_values("audio_filename")
    items = []
    for comp in BENCH_A_COMPOSERS[:BENCH_A_N]:
        row = t[t.canonical_composer == comp].iloc[0]
        iid = f"A{len(items) + 1:02d}_" + comp.split()[-1]
        d = BENCH_DATA / "A" / iid
        meta = {"id": iid, "composer": comp, "title": row.canonical_title,
                "audio_filename": row.audio_filename, "midi_filename": row.midi_filename,
                "start": 0.0, "end": BENCH_A_SECONDS, "audio": str(d / "audio.wav"),
                "ref_midi": str(d / "ref.mid")}
        if not (d / "meta.json").exists():
            print(f"[A] {iid} : {comp} — {row.canonical_title}", flush=True)
            wav = fetch_maestro_wav(row.audio_filename)
            meta["duration"] = crop_audio(wav, d / "audio.wav", 0.0, BENCH_A_SECONDS)
            crop_midi(maestro_midi(row.midi_filename), 0.0, BENCH_A_SECONDS).write(str(d / "ref.mid"))
            save_json(d / "meta.json", meta)
        items.append(json.loads((d / "meta.json").read_text()))
    return items


# ---------------------------------------------------------------- banc B
def excerpt_score(xml_path: Path, n_measures: int, out: Path) -> dict:
    """Recadre la partition de référence sur ses n_measures premières mesures (par indice)."""
    import music21 as m21
    s = m21.converter.parse(str(xml_path))
    ex = s.measures(0, n_measures, indicesNotNumbers=True)  # fin exclusive en mode indices
    ex.write("musicxml", fp=str(out))
    p0 = s.parts[0].getElementsByClass("Measure")
    first = p0[0]
    fl = s.parts[0].flatten()
    ts = (fl.getElementsByClass("TimeSignature") or [None])[0]
    ks = (fl.getElementsByClass("KeySignature") or [None])[0]
    pickup = bool(ts and first.duration.quarterLength < ts.barDuration.quarterLength - 1e-6)
    return {"n_measures": n_measures, "first_measure_number": p0[0].number,
            "last_measure_number": p0[n_measures - 1].number,
            "time_signature": ts.ratioString if ts else None,
            "key_sharps": ks.sharps if ks else None, "pickup": pickup,
            "n_parts": len(s.parts), "n_measures_total": len(p0)}


def prepare_b() -> list[dict]:
    m = maestro_meta().set_index("audio_filename")
    meta_asap = pd.read_csv(ASAP / "metadata.csv").set_index("midi_performance")
    ann = json.loads((ASAP / "asap_annotations.json").read_text())
    items = []
    for perf in BENCH_B_PERFS:
        iid = "B" + f"{len(items) + 1:02d}_" + slug(perf).split("__")[0] + "_" + \
              "_".join(slug(perf).split("__")[1:-1])
        d = BENCH_DATA / "B" / iid
        if (d / "meta.json").exists():
            items.append(json.loads((d / "meta.json").read_text()))
            continue
        row = meta_asap.loc[perf]
        audio_rel = row.maestro_audio_performance.replace("{maestro}/", "")
        start = 0.0 if pd.isna(row.start) else float(row.start)
        a = ann[perf]
        dbs = a["performance_downbeats"]
        smap = a["downbeats_score_map"]
        # pickup : la carte commence à 1 => la mesure 0 est une anacrouse
        offset = smap[0]
        # nombre de premiers temps K tel que la fin (premier temps K) <= max, au plus près de la cible
        best_k = None
        for k in range(1, len(dbs)):
            if list(smap[:k + 1]) != list(range(offset, offset + k + 1)):
                break  # reprise ou saut : on s'arrête avant
            if dbs[k] > BENCH_B_MAX_SECONDS:
                break
            if best_k is None or abs(dbs[k] - BENCH_B_TARGET_SECONDS) < abs(dbs[best_k] - BENCH_B_TARGET_SECONDS):
                best_k = k
        t_end = float(dbs[best_k]) - 0.03
        n_meas = offset + best_k
        print(f"[B] {iid} : {n_meas} mesures, {t_end:.1f} s", flush=True)
        wav = fetch_maestro_wav(audio_rel)
        d.mkdir(parents=True, exist_ok=True)
        pm = pretty_midi.PrettyMIDI(str(ASAP / perf))
        # Le MIDI ASAP est le MIDI MAESTRO décalé : t_asap = t_maestro - shift. On estime `shift`
        # (souvent = start, parfois start - 0,5 s) en recalant les 30 premières attaques.
        mm = maestro_midi(m.loc[audio_rel].midi_filename)
        on_m = np.array(sorted(n.start for i in mm.instruments for n in i.notes))
        on_a = np.array(sorted(n.start for i in pm.instruments for n in i.notes))[:30]
        best = (-1, start)
        for c in on_m[(on_m >= start - 3) & (on_m <= start + 3)]:
            sh = c - on_a[0]
            hits = sum(np.min(np.abs(on_m - (x + sh))) < 0.005 for x in on_a)
            if hits > best[0]:
                best = (hits, sh)
        shift = float(best[1])
        shift_err = float(np.median([np.min(np.abs(on_m - (x + shift))) for x in on_a]))
        dur = crop_audio(wav, d / "audio.wav", shift, shift + t_end)
        crop_midi(pm, 0.0, t_end).write(str(d / "ref_perf.mid"))
        sinfo = excerpt_score(ASAP / row.xml_score, n_meas, d / "ref_score.musicxml")
        meta = {"id": iid, "asap_perf": perf, "composer": row.composer, "title": row.title,
                "audio_filename": audio_rel, "maestro_start": start, "maestro_shift": shift, "t_end": t_end,
                "duration": dur, "downbeats": dbs[:best_k + 1], "align_check_s": shift_err,
                "audio": str(d / "audio.wav"), "ref_perf_midi": str(d / "ref_perf.mid"),
                "ref_score": str(d / "ref_score.musicxml"), **sinfo,
                "ref_key_annot": a["perf_key_signatures"], "ref_ts_annot": a["perf_time_signatures"]}
        save_json(d / "meta.json", meta)
        items.append(meta)
    return items


def main():
    a = prepare_a()
    b = prepare_b()
    save_json(BENCH_DATA / "manifest.json", {"A": a, "B": b})
    print(f"OK : {len(a)} extraits A, {len(b)} extraits B")


if __name__ == "__main__":
    main()
