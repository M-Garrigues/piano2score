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
import shutil
import traceback
from pathlib import Path

import numpy as np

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


def _load_score_npz(work: Path):
    import numpy as np
    from duet.score import Score

    z = np.load(work / "score.npz", allow_pickle=False)
    sc = Score(z["notes"], z["bar_starts"], z["bar_lengths"], [str(m) for m in z["meters"]],
               z["voices"], z["keys"])
    sc.note_order = z["note_order"]
    return sc


def _keys_ctx(disabled, keylog, global_analysis=False, glog=None):
    """Règles d'armure v2 (+ armure globale si l'analyse globale est demandée)."""
    import contextlib

    from . import keys

    stack = contextlib.ExitStack()
    stack.enter_context(keys.patched_keyfit(disabled, keylog))
    if global_analysis:
        from . import globalan

        stack.enter_context(globalan.patched_global_key(True, glog))
    return stack


def _meter_pass(model, perf_mid: Path, work: Path, title: str, cfg: dict | None,
                disabled, beat_info: dict | None, keylog: dict | None = None,
                global_analysis: bool = False, glog: dict | None = None
                ) -> tuple[Path, dict, list]:
    """Règle `meter` : contrôle par Beat This!, second passage DuET étiré, regroupement.

    Renvoie (dossier DuET retenu, infos, points `meter` pour review.json)."""
    from duet.midi import read_performance_midi

    from . import keys, meter

    data = read_performance_midi(perf_mid)
    a = meter.analyse(work, data["ref_onset"], beat_info)
    info: dict = {"first_pass": dict(a)}
    actions: list[str] = []
    final, final_mid, f_used = work, perf_mid, 1.0
    f = meter.stretch_factor(a)
    if f:
        sdir = work / "stretch"
        smid = work / "performance.stretched.mid"
        meter.stretch_midi(perf_mid, smid, f)
        sbeats = {**beat_info, "beats": [x * f for x in beat_info["beats"]],
                  "downbeats": [x * f for x in beat_info["downbeats"]]}
        with _keys_ctx(disabled, keylog, global_analysis, glog):
            rep2 = model.transcribe(str(smid), str(sdir), title=title,
                                    engraving_config=cfg or None)
        sdata = read_performance_midi(smid)
        a2 = meter.analyse(sdir, sdata["ref_onset"], sbeats, scale=f)
        info["stretch"] = {"factor": f, "analysis": a2}
        if meter.better(a2, a):
            a2["ratio_before"] = a.get("ratio")
            a = a2
            final, final_mid, f_used = sdir, smid, f
            actions.append(f"stretch x{f:g}")
            info["stretch"]["accepted"] = True
            info["engraving"] = (rep2 or {}).get("engraving")
        else:
            info["stretch"]["accepted"] = False
    plan = meter.regroup_plan(a)
    if plan:
        import pandas as pd
        from duet.engraving import write_readable_musicxml

        q_of = meter.time_to_quarter(final, read_performance_midi(final_mid)["ref_onset"])[0]
        dbq = q_of(np.asarray(beat_info["downbeats"]) * f_used)
        sc = meter.regroup_score(_load_score_npz(final), plan, dbq)
        (final / "score.musicxml").replace(final / "score.before-regroup.musicxml")
        with _keys_ctx(disabled, keylog, global_analysis, glog):
            info["engraving"] = write_readable_musicxml(sc, read_performance_midi(final_mid),
                                    pd.read_csv(final / "frames.csv"), final / "score.musicxml",
                                    title=title, cfg=cfg or None)
        actions.append(plan)
        info["regroup"] = plan
    if f_used != 1.0:
        info["tempo_marks_rescaled"] = meter.rescale_tempo_xml(final / "score.musicxml", f_used)
        summ = (info.get("engraving") or {}).get("summary") or {}
        if isinstance(summ.get("tempo"), (int, float)):
            summ["tempo"] = round(summ["tempo"] * f_used)
    info["final"] = a
    info["actions"] = actions
    info["f_used"] = f_used
    info["final_mid"] = str(final_mid)
    return final, info, meter.review_items(a, actions)


def _global_meter_pass(model, perf_mid: Path, work: Path, final: Path, f_used: float,
                       regroup: str | None, title: str, cfg: dict | None, disabled,
                       beat_info: dict, keylog: dict, glog: dict, engraving: dict | None
                       ) -> tuple[Path, float, dict, list]:
    """Analyse globale de la mesure (option `global_analysis`, voir globalan.py).

    final / f_used / regroup : résultat courant (premier passage ou règle `meter` v2).
    Renvoie (dossier retenu, facteur d'étirement retenu, infos, points review)."""
    import time

    import pandas as pd
    from duet.engraving import write_readable_musicxml
    from duet.midi import read_performance_midi

    from . import globalan as ga
    from . import meter

    t0 = time.perf_counter()
    data = read_performance_midi(perf_mid)
    H = ga.hypotheses(beat_info, ga.notes_of(data))
    info: dict = {"hypotheses": {k: {kk: vv for kk, vv in h.items() if kk != "downbeats"}
                                 for k, h in H.get("hyps", {}).items()},
                  **{k: H.get(k) for k in ("reliable", "beat_regularity", "n_beats", "beat_seconds")}}
    if not H.get("hyps"):
        info["decision"] = {"action": None, "reason": "pas d'hypothèse"}
        info["seconds"] = round(time.perf_counter() - t0, 3)
        return final, f_used, info, []
    args = (H["_beats"], H["_dbs"], H["_sal"], H["span"], H["tol"])
    fdata = read_performance_midi(Path(info.setdefault("final_mid", str(
        perf_mid if f_used == 1.0 else final.parent / "performance.stretched.mid"))))
    z = ga.np.load(final / "score.npz", allow_pickle=False)
    bars = ga.engraved_bars(z, engraving)
    if bars is None and regroup:
        sc = meter.regroup_score(_load_score_npz(final), regroup)
        bars = (sc.bar_starts, sc.meters)
    X, mets, z = ga.duet_bars_seconds(final, fdata["ref_onset"], f_used, bars=bars)
    cur = ga.bar_scores(X, *args)
    cur_meter = ga.Counter(mets).most_common(1)[0][0]
    dec = {"action": None}
    # 1. changements de mesure composés prédits par DuET, unifiés par sa gravure
    u = ga.unified_bars(z) if not regroup else None
    if u is not None:
        Xr, _, _ = ga.duet_bars_seconds(final, fdata["ref_onset"], f_used)
        raw = ga.bar_scores(Xr, *args)
        info["duet_changes"] = {"raw": raw, "unified": cur,
                                "meters": dict(ga.Counter(str(m) for m in z["meters"]))}
        if H.get("reliable") and raw["F"] - cur["F"] >= ga.MIN_F_GAIN \
                and raw["C"] - cur["C"] >= -ga.KEEP_MAX_C_LOSS:
            with _keys_ctx(disabled, keylog, True, glog), ga.keep_compound_changes(True):
                fmid = Path(info["final_mid"])
                eng = write_readable_musicxml(_load_score_npz(final), read_performance_midi(fmid),
                                              pd.read_csv(final / "frames.csv"),
                                              final / "score.musicxml", title=title,
                                              cfg=cfg or None)
            if f_used != 1.0:
                meter.rescale_tempo_xml(final / "score.musicxml", f_used)
            engraving = eng
            info["engraving"] = eng
            dec["kept_changes"] = dict(ga.Counter(str(m) for m in z["meters"]))
            dec["changes_gain"] = {"F": round(raw["F"] - cur["F"], 3),
                                   "C": round(raw["C"] - cur["C"], 3)}
            cur = raw
    d2 = ga.decide(H, cur, cur_meter)
    d2.update({k: v for k, v in dec.items() if v is not None})
    dec = d2
    applied = None
    # 2. hypothèse globale contre les barres actuelles : relance contrainte de DuET
    if dec.get("action") == "redecode":
        q_of = meter.time_to_quarter(work, data["ref_onset"])[0]
        hq = ga.np.diff(q_of(ga.np.asarray(dec["downbeats"])))
        hq = hq[hq > 0]
        n, d = dec["meters"][0]
        L = 4.0 * n / d
        f = float(ga.np.clip(L / float(ga.np.median(hq)), *meter.STRETCH_RANGE)) if len(hq) else 1.0
        f = round(f, 4)
        gdir = work / "global"
        gmid = work / "performance.global.mid"
        if f != 1.0:
            meter.stretch_midi(perf_mid, gmid, f)
        else:
            import shutil as _sh

            _sh.copyfile(perf_mid, gmid)
        clog: dict = {}
        with _keys_ctx(disabled, keylog, True, glog), \
                ga.keep_compound_changes(len({tuple(m) for m in dec["meters"]}) > 1), \
                ga.constrained_decoding(model, ga.meter_at_fn(dec, f), ga.bar_at_fn(dec, f), clog):
            rep = model.transcribe(str(gmid), str(gdir), title=title, engraving_config=cfg or None)
        geng = (rep or {}).get("engraving")
        old_share, new_share = ga.grid_share(engraving), ga.grid_share(geng)
        gd = read_performance_midi(gmid)
        zg = ga.np.load(gdir / "score.npz", allow_pickle=False)
        Xg, _, _ = ga.duet_bars_seconds(gdir, gd["ref_onset"], f, bars=ga.engraved_bars(zg, geng))
        new = ga.bar_scores(Xg, *args)
        dec["redecode"] = {"factor": f, "constrained": clog, "grid_share_before": old_share,
                           "grid_share_after": new_share, "bars": new,
                           "summary": {k: ((geng or {}).get("summary") or {}).get(k)
                                       for k in ("bars", "meters", "pickup_beats", "tempo")}}
        ok = new_share is not None and (old_share is None or new_share >= old_share - ga.MAX_GRID_LOSS)
        ok = ok and new["F"] >= cur["F"]
        dec["redecode"]["accepted"] = bool(ok)
        if ok:
            final, f_used = gdir, f
            info["engraving"] = geng
            info["final_mid"] = str(gmid)
            applied = (f"DuET relancé : chiffrage imposé {', '.join(f'{a}/{b}' for a, b in dec['meters'])}, "
                       f"mesures ancrées sur les barres de l'analyse globale, MIDI étiré x{f:g}")
            meter.rescale_tempo_xml(final / "score.musicxml", f)
    info["decision"] = {k: v for k, v in dec.items() if k not in ("downbeats",)}
    info["seconds"] = round(time.perf_counter() - t0, 3)
    return final, f_used, info, ga.review_items(dec, applied)


def _run_duet(perf_mid: Path, work: Path, dest_xml: Path, title: str, device: str,
              engraving_config: dict | None = None, disabled=frozenset(),
              beat_info: dict | None = None, global_analysis: bool = False) -> dict:
    model = _load_duet(device)
    if work.exists():
        shutil.rmtree(work)
    keylog: dict = {}
    glog: dict = {}
    with _keys_ctx(disabled, keylog, global_analysis, glog):
        report = model.transcribe(str(perf_mid), str(work), title=title,
                                  engraving_config=engraving_config or None)
    final, meter_info, meter_review = work, None, []
    global_info, global_review = None, []
    if "meter" not in disabled and beat_info is not None:
        try:
            final, meter_info, meter_review = _meter_pass(model, perf_mid, work, title,
                                                          engraving_config, disabled, beat_info,
                                                          keylog, global_analysis, glog)
        except Exception as exc:  # noqa: BLE001 — le premier passage DuET reste valable
            meter_info = {"error": f"{type(exc).__name__}: {exc}",
                          "traceback": traceback.format_exc(limit=5)}
    if global_analysis and beat_info is not None:
        mi = meter_info or {}
        try:
            f_used = mi.get("f_used", 1.0) if "error" not in mi else 1.0
            if "error" in mi:
                final = work
            eng0 = mi.get("engraving") or (report or {}).get("engraving")
            final, f_used, global_info, global_review = _global_meter_pass(
                model, perf_mid, work, final, f_used, mi.get("regroup"), title, engraving_config,
                disabled, beat_info, keylog, glog, eng0)
            if global_info.get("engraving"):
                if meter_info is None:
                    meter_info = {}
                meter_info["engraving"] = global_info.pop("engraving")
                summ = (meter_info["engraving"] or {}).get("summary") or {}
                if f_used != 1.0 and isinstance(summ.get("tempo"), (int, float)):
                    summ["tempo"] = round(summ["tempo"] * f_used)
        except Exception as exc:  # noqa: BLE001 — le résultat précédent reste valable
            global_info = {"error": f"{type(exc).__name__}: {exc}",
                           "traceback": traceback.format_exc(limit=5)}
        meter_review = global_review + meter_review
    shutil.copyfile(final / "score.musicxml", dest_xml)
    review = json.loads((final / "review.json").read_text(encoding="utf-8"))
    if meter_review:
        if isinstance(review, dict):
            review.setdefault("items", [])[:0] = meter_review
            counts = review.setdefault("counts", {})
            counts["meter"] = counts.get("meter", 0) + len(meter_review)
        else:
            review = {"items": meter_review, "counts": {"meter": len(meter_review)}}
    report = report if isinstance(report, dict) else {}
    eng = report.get("engraving", {})
    if meter_info and meter_info.get("engraving"):
        eng = meter_info.pop("engraving")
    calls = keylog.get("calls", [])
    return {
        "backend": "duet",
        "model": DUET_MODEL_ID,
        "model_version": report.get("model_version"),
        "engraving_version": eng.get("version"),
        "engraving_summary": {k: eng.get("summary", {}).get(k)
                              for k in ("bars", "meters", "keys", "tempo", "pickup_beats")},
        "windows": len(report.get("windows", [])),
        "keys": {k: v for k, v in (calls[-1] if calls else {}).items()
                 if k in ("modulation", "enharmonic")} or None,
        "meter": meter_info,
        **({"global_analysis": {"meter": global_info, "keys": glog.get("calls", [])[-1:] or None}}
           if global_analysis else {}),
        "duet_dir": str(final),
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


def _run_music21(perf_mid: Path, dest_xml: Path, title: str) -> dict:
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
    score.write("musicxml", fp=str(dest_xml))
    return {
        "backend": "music21-fallback",
        "beat_seconds": round(beat, 4),
        "bpm": round(60 / beat, 1),
        "key": str(k),
        "review": {"items": []},
    }


# ---------------------------------------------------------------------------- entrée
def transcribe_score(perf_mid: Path, dest_xml: Path, work_dir: Path, title: str,
                     backend: str = "auto", device: str = "cpu",
                     engraving_config: dict | None = None, disabled=frozenset(),
                     beat_info: dict | None = None,
                     global_analysis: bool = False) -> tuple[dict, list]:
    """MIDI de jeu -> dest_xml (MusicXML brut du moteur). Renvoie (infos, points à relire).

    backend : auto (DuET puis repli music21) | duet | music21.
    disabled : règles désactivées (ici : meter, modulation, enharmonic ; voir polish.RULES).
    beat_info : temps Beat This! (beats.track) pour la règle `meter`, temps du MIDI donné.
    global_analysis : mesure et armure décidées sur le morceau entier (globalan.py) ;
        désactivé par défaut.
    """
    info: dict = {}
    errors = []
    if backend in ("auto", "duet"):
        try:
            info = _run_duet(perf_mid, work_dir, dest_xml, title, device, engraving_config,
                             disabled, beat_info, global_analysis)
        except Exception as exc:  # noqa: BLE001
            errors.append({"backend": "duet", "error": f"{type(exc).__name__}: {exc}",
                           "traceback": traceback.format_exc(limit=5)})
            if backend == "duet":
                raise
    if not info:
        info = _run_music21(perf_mid, dest_xml, title)
    review = info.pop("review", {}) or {}
    items = review.get("items", []) if isinstance(review, dict) else []
    info["review_counts"] = review.get("counts", {}) if isinstance(review, dict) else {}
    info["review_items"] = len(items)
    if errors:
        info["errors"] = errors
    return info, items
