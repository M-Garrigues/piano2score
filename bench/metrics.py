"""Métriques du banc d'essai.

- notes : mir_eval (onset, onset+offset, onset+offset+vélocité), pédale appliquée aux durées.
- partition : OMR-NED (musicdiff), MV2H (Java, via conversion MusicXML -> format texte MV2H),
  règles de présentation automatisables.
"""
from __future__ import annotations

import math
import re
import subprocess
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

import numpy as np

from common import MV2H_DIR


# ====================================================================== notes
def midi_notes(path, apply_pedal: bool = True):
    """Renvoie (intervals[s], pitches[Hz], velocities) ; durées prolongées par la pédale (CC64)."""
    import pretty_midi
    pm = pretty_midi.PrettyMIDI(str(path))
    iv, p, v = [], [], []
    for inst in pm.instruments:
        if inst.is_drum:
            continue
        notes = sorted(inst.notes, key=lambda n: n.start)
        ends = [n.end for n in notes]
        if apply_pedal:
            ped = sorted((c.time, c.value >= 64) for c in inst.control_changes if c.number == 64)
            # intervalles pédale enfoncée
            downs, cur = [], None
            for t, on in ped:
                if on and cur is None:
                    cur = t
                elif not on and cur is not None:
                    downs.append((cur, t)); cur = None
            if cur is not None:
                downs.append((cur, max([n.end for n in notes] + [cur]) + 1e-3))
            for i, n in enumerate(notes):
                for a, b in downs:
                    if a <= n.end < b:
                        ends[i] = max(ends[i], b)
                        break
            # une note re-frappée coupe la précédente de même hauteur
            last = {}
            for i, n in enumerate(notes):
                j = last.get(n.pitch)
                if j is not None and ends[j] > n.start:
                    ends[j] = max(n.start, notes[j].start + 1e-3)
                last[n.pitch] = i
        for n, e in zip(notes, ends):
            iv.append((n.start, max(e, n.start + 1e-3))); p.append(n.pitch); v.append(n.velocity)
    if not iv:
        return np.zeros((0, 2)), np.zeros(0), np.zeros(0)
    import mir_eval
    return np.array(iv), mir_eval.util.midi_to_hz(np.array(p, dtype=float)), np.array(v, dtype=float)


def note_metrics(ref_mid, est_mid, apply_pedal: bool = True) -> dict:
    import mir_eval
    ri, rp, rv = midi_notes(ref_mid, apply_pedal)
    ei, ep, ev = midi_notes(est_mid, apply_pedal)
    out = {"n_ref": int(len(rp)), "n_est": int(len(ep))}
    if len(ep) == 0 or len(rp) == 0:
        return {**out, "onset_f1": 0.0, "onset_p": 0.0, "onset_r": 0.0,
                "onoff_f1": 0.0, "onoffvel_f1": 0.0}
    p, r, f, _ = mir_eval.transcription.precision_recall_f1_overlap(ri, rp, ei, ep, offset_ratio=None)
    out.update(onset_p=p, onset_r=r, onset_f1=f)
    p, r, f, _ = mir_eval.transcription.precision_recall_f1_overlap(ri, rp, ei, ep)
    out.update(onoff_p=p, onoff_r=r, onoff_f1=f)
    p, r, f, _ = mir_eval.transcription_velocity.precision_recall_f1_overlap(ri, rp, rv, ei, ep, ev)
    out.update(onoffvel_f1=f)
    p, r, f, _ = mir_eval.transcription_velocity.precision_recall_f1_overlap(
        ri, rp, rv, ei, ep, ev, offset_ratio=None)
    out.update(onsetvel_f1=f)
    return out


# ====================================================================== OMR-NED
def omr_ned(est_xml, ref_xml) -> dict:
    import musicdiff
    from musicdiff import DetailLevel
    try:
        m = musicdiff._diff_omr_ned_metrics(Path(est_xml), Path(ref_xml), DetailLevel.Default)
    except Exception as e:  # noqa: BLE001
        return {"omr_ned": None, "omr_ned_error": repr(e)[:200]}
    if m is None:
        return {"omr_ned": None}
    res = {"omr_ned": float(m.omr_ned), "omr_ed": int(m.omr_edit_distance),
           "omr_syms_ref": int(m.gt_numsyms), "omr_syms_est": int(m.pred_numsyms)}
    # détail par catégorie (notes, altérations, liaisons, armures...)
    res["omr_detail"] = {k: int(v) for k, v in (m.edit_distances_dict or {}).items() if v}
    # variante « notes seulement » (sans décorations ni signatures) : plus comparable entre systèmes
    try:
        m2 = musicdiff._diff_omr_ned_metrics(Path(est_xml), Path(ref_xml), DetailLevel.NotesAndRests)
        res["omr_ned_notes"] = float(m2.omr_ned) if m2 else None
    except Exception:  # noqa: BLE001
        res["omr_ned_notes"] = None
    return res


# ====================================================================== MV2H
MS_PER_QUARTER = 500  # tempo fictif identique pour référence et estimation


def _load(xml):
    import music21 as m21
    s = m21.converter.parse(str(xml), forceSource=True)
    if isinstance(s, m21.stream.Opus):
        s = s.scores[0]
    return s


def score_to_mv2h(xml, out_txt: Path) -> None:
    """Convertit une partition MusicXML au format texte MV2H (temps fictif de 120 noires/min)."""
    import music21 as m21
    s = _load(xml)
    s = s.stripTies(inPlace=False)
    lines = []
    voice_ids: dict = {}
    end_q = 0.0
    for pi, part in enumerate(s.parts):
        flat = part.flatten()
        for n in flat.notes:
            if n.duration.isGrace:
                continue
            vc = n.getContextByClass(m21.stream.Voice)
            key = (pi, str(vc.id) if vc is not None else "1")
            vid = voice_ids.setdefault(key, len(voice_ids))
            on = float(flat.elementOffset(n))
            off = on + float(n.duration.quarterLength)
            end_q = max(end_q, off)
            pitches = n.pitches
            for p in pitches:
                a, b = round(on * MS_PER_QUARTER), round(off * MS_PER_QUARTER)
                lines.append(f"Note {p.midi} {a} {a} {max(b, a + 1)} {vid}")
    # hiérarchie métrique et tatums à partir des chiffrages de la 1re partie
    p0 = s.parts[0]
    tss = []
    for ts in p0.flatten().getElementsByClass(m21.meter.TimeSignature):
        tss.append((float(p0.flatten().elementOffset(ts)), ts))
    if not tss:
        tss = [(0.0, m21.meter.TimeSignature("4/4"))]
    tatums = set()
    first_meas = p0.getElementsByClass(m21.stream.Measure)
    pickup_q = 0.0
    if len(first_meas):
        fm = first_meas[0]
        bar = tss[0][1].barDuration.quarterLength
        if fm.duration.quarterLength < bar - 1e-6:
            pickup_q = float(fm.duration.quarterLength)
    for i, (t0, ts) in enumerate(tss):
        t1 = tss[i + 1][0] if i + 1 < len(tss) else end_q
        num, den = ts.numerator, ts.denominator
        if num % 3 == 0 and num > 3 and den >= 8:
            bpb, sbpb = num // 3, 3
        else:
            bpb, sbpb = num, 2
        sub_q = 4.0 / den / (2 if sbpb == 2 else 1)  # durée d'un sous-temps en noires
        tpsb = 4
        tat_q = sub_q / tpsb
        anac = 0
        if i == 0 and pickup_q > 0:
            anac = int(round(pickup_q / tat_q))
        lines.append(f"Hierarchy {bpb},{sbpb} {tpsb} a={anac} {round(t0 * MS_PER_QUARTER)}")
        q = t0
        while q < t1 - 1e-9:
            tatums.add(round(q * MS_PER_QUARTER))
            q += tat_q
    lines += [f"Tatum {t}" for t in sorted(tatums)]
    ks = p0.flatten().getElementsByClass(m21.key.KeySignature)
    if ks:
        k = ks[0]
        kk = k if isinstance(k, m21.key.Key) else k.asKey("major")
        lines.append(f"Key {kk.tonic.pitchClass} {'maj' if kk.mode == 'major' else 'min'}")
    else:
        lines.append("Key 0 maj")
    out_txt.write_text("\n".join(lines) + "\n")


def muster(est_xml, ref_xml) -> dict:
    """MUSTER (Nakamura et al. 2018 ; Hiramatsu et al. 2021), enveloppe Python de
    TimFelixBeyer/amtevaluation (`import muster`, installé dans .venv-bench depuis
    data/tools/amtevaluation). Taux d'erreur en % (plus bas = mieux) ; `muster_newmean` =
    moyenne hauteur, manquantes, en trop, attaques, fins et voix."""
    from muster import muster as _m
    try:
        r = _m(str(est_xml), str(ref_xml))
    except Exception as e:  # noqa: BLE001
        return {"muster_newmean": None, "muster_error": repr(e)[:200]}
    keep = {"MeanER": "muster_mean", "NewMeanER": "muster_newmean", "PitchER": "muster_pitch",
            "MissRate": "muster_miss", "ExtraRate": "muster_extra", "OnsetER": "muster_onset",
            "OffsetER": "muster_offset", "VoiceER": "muster_voice", "ScaleErr": "muster_scale",
            "HandER": "muster_hand"}
    return {v: (float(r[k]) if r.get(k) is not None else None) for k, v in keep.items()}


def mv2h(est_xml, ref_xml, timeout: int = 240) -> dict:
    with tempfile.TemporaryDirectory() as td:
        g, t = Path(td) / "gt.txt", Path(td) / "tr.txt"
        try:
            score_to_mv2h(ref_xml, g)
            score_to_mv2h(est_xml, t)
        except Exception as e:  # noqa: BLE001
            return {"mv2h": None, "mv2h_error": "conversion: " + repr(e)[:200]}
        try:
            r = subprocess.run(["java", "-Xmx3g", "-cp", str(MV2H_DIR / "bin"), "mv2h.Main",
                                "-g", str(g), "-t", str(t), "-a"],
                               capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"mv2h": None, "mv2h_error": "timeout"}
    res = {}
    for key, name in [("Multi-pitch", "mv2h_multipitch"), ("Voice", "mv2h_voice"),
                      ("Meter", "mv2h_meter"), ("Value", "mv2h_value"),
                      ("Harmony", "mv2h_harmony"), ("MV2H", "mv2h")]:
        m = re.findall(rf"^{key}: ([0-9.eE-]+)", r.stdout, re.M)
        res[name] = float(m[-1]) if m else None
    if res.get("mv2h") is None:
        res["mv2h_error"] = (r.stderr or r.stdout)[-300:]
    return res


# ====================================================================== orthographe
def _spelled_seq(xml) -> list[tuple[int, str, int]]:
    """Notes (MIDI, nom, altération) dans l'ordre (attaque, hauteur) ; prolongations liées exclues."""
    s = _load(xml)
    out = []
    for n in s.flatten().notes:
        if n.tie is not None and n.tie.type in ("stop", "continue"):
            continue
        for p in n.pitches:
            out.append((float(n.offset), int(p.midi), p.step, int(p.accidental.alter) if p.accidental else 0))
    out.sort(key=lambda x: (x[0], x[1]))
    return [x[1:] for x in out]


def spelling(est_xml, ref_xml) -> dict:
    """Taux d'orthographe des hauteurs : notes appariées à la référence par alignement des suites
    de hauteurs MIDI (ordre attaque puis hauteur ; difflib, insensible aux barres et au tempo),
    puis nom de note et altération identiques. `spell_acc_alt` : sur les notes altérées
    (référence ou sortie), le sous-ensemble où l'orthographe se joue."""
    import difflib
    try:
        e, r = _spelled_seq(est_xml), _spelled_seq(ref_xml)
    except Exception as ex:  # noqa: BLE001
        return {"spell_acc": None, "spell_error": repr(ex)[:200]}
    sm = difflib.SequenceMatcher(None, [x[0] for x in e], [x[0] for x in r], autojunk=False)
    n = ok = na = oka = 0
    for a, b, size in sm.get_matching_blocks():
        for i in range(size):
            pe, pr = e[a + i], r[b + i]
            good = pe[1:] == pr[1:]
            n += 1
            ok += good
            if pe[2] or pr[2]:
                na += 1
                oka += good
    return {"spell_acc": ok / n if n else None, "spell_n": n, "spell_err": n - ok,
            "spell_acc_alt": oka / na if na else None, "spell_n_alt": na,
            "spell_match_ref": n / max(len(r), 1)}


# ====================================================================== présentation
def _spelling_conflict(p, sharps: int) -> bool:
    """Altération « à contre-sens » de l'armure : bémol dans une tonalité à dièses (≥2) ou l'inverse."""
    acc = p.accidental.alter if p.accidental is not None else 0
    if sharps >= 2 and acc < 0:
        return True
    if sharps <= -2 and acc > 0:
        return True
    if abs(acc) >= 2:  # doubles altérations
        return True
    return False


def presentation(xml, ref_meta: dict | None = None) -> dict:
    """Règles de présentation automatisables sur une partition MusicXML."""
    import music21 as m21
    s = _load(xml)
    parts = list(s.parts)
    res: dict = {"n_parts": len(parts)}
    staves = parts  # music21 éclate une partie MusicXML à 2 portées en 2 PartStaff
    res["n_staves"] = len(staves)
    p0 = parts[0]
    meas = p0.getElementsByClass(m21.stream.Measure)
    res["n_measures"] = len(meas)
    tss = p0.flatten().getElementsByClass(m21.meter.TimeSignature)
    kss = p0.flatten().getElementsByClass(m21.key.KeySignature)
    # chiffrage et armure « dominants » (en nombre de mesures) : ignore une mesure initiale de remplissage
    cur_ts, cur_ks, cnt_ts, cnt_ks = None, 0, Counter(), Counter()
    for m in meas:
        if m.timeSignature is not None:
            cur_ts = m.timeSignature.ratioString
        if m.keySignature is not None:
            cur_ks = m.keySignature.sharps
        cnt_ts[cur_ts] += 1
        cnt_ks[cur_ks] += 1
    res["time_signature"] = cnt_ts.most_common(1)[0][0] if cnt_ts else None
    res["first_time_signature"] = tss[0].ratioString if tss else None
    res["n_time_sig_changes"] = max(0, len(tss) - 1)
    res["key_sharps"] = cnt_ks.most_common(1)[0][0] if cnt_ks else 0
    res["n_key_changes"] = max(0, len(kss) - 1)
    notes = [n for st in staves for n in st.flatten().notes if not n.duration.isGrace]
    nn = max(len(notes), 1)
    res["n_note_events"] = len(notes)
    res["n_rests"] = sum(len(st.flatten().getElementsByClass(m21.note.Rest)) for st in staves)
    res["rests_per_measure"] = res["n_rests"] / max(len(meas), 1)
    tup = sum(1 for n in notes if n.duration.tuplets)
    res["tuplet_ratio"] = tup / nn
    res["very_short_ratio"] = sum(1 for n in notes if n.duration.quarterLength <= 0.125 + 1e-9) / nn
    res["tie_ratio"] = sum(1 for n in notes if n.tie is not None and n.tie.type in ("start", "continue")) / nn
    pitches = [(p, st_i) for st_i, st in enumerate(staves) for n in st.flatten().notes
               if not n.duration.isGrace for p in n.pitches]
    npit = max(len(pitches), 1)
    sharps = res["key_sharps"]
    res["accidental_conflict_ratio"] = sum(1 for p, _ in pitches if _spelling_conflict(p, sharps)) / npit
    # notes hors de leur portée : main droite très grave ou main gauche très aiguë
    if len(staves) >= 2:
        bad = sum(1 for p, i in pitches if (i == 0 and p.midi < 48) or (i == len(staves) - 1 and p.midi > 72))
        res["staff_outlier_ratio"] = bad / npit
    else:
        res["staff_outlier_ratio"] = None
    # accords injouables (> 19 demi-tons dans une même portée et une même attaque)
    unplayable = 0
    for st in staves:
        by_on = {}
        fl = st.flatten()
        for n in fl.notes:
            by_on.setdefault(round(float(fl.elementOffset(n)), 4), []).extend(p.midi for p in n.pitches)
        unplayable += sum(1 for v in by_on.values() if len(v) > 1 and max(v) - min(v) > 19)
    res["unplayable_chords"] = unplayable
    # voix simultanées max par portée
    res["max_voices"] = max((len(m.voices) for st in staves for m in st.getElementsByClass(m21.stream.Measure)),
                            default=0)
    # mesures incomplètes ou trop pleines
    over = 0
    for st in staves:
        for m in st.getElementsByClass(m21.stream.Measure):
            ts = m.getContextByClass(m21.meter.TimeSignature)
            if ts is None:
                continue
            bar = ts.barDuration.quarterLength
            for v in (m.voices or [m]):
                d = v.highestTime
                if d > bar + 1e-6:
                    over += 1
    res["overfull_measures"] = over
    if ref_meta:
        res["ts_ok"] = res["time_signature"] == ref_meta.get("time_signature")
        try:
            a = Fraction(res["time_signature"]); b = Fraction(ref_meta.get("time_signature"))
            res["ts_bar_equiv"] = a == b
        except Exception:  # noqa: BLE001
            res["ts_bar_equiv"] = False
        res["key_ok"] = res["key_sharps"] == ref_meta.get("key_sharps")
        res["measure_ratio"] = res["n_measures"] / max(ref_meta.get("n_measures", 1), 1)
        res["two_staves"] = res["n_staves"] == 2
    return res


def presentation_score(pres: dict, ref_pres: dict) -> dict:
    """Liste de vérifications réussies/échouées (tolérances relatives à la référence)."""
    checks = {
        "chiffrage": bool(pres.get("ts_ok")),
        "armure": bool(pres.get("key_ok")),
        "nb_mesures_±10%": abs(pres.get("measure_ratio", 0) - 1) <= 0.10,
        "deux_portées": bool(pres.get("two_staves")),
        "n-olets≤réf+5pts": pres["tuplet_ratio"] <= ref_pres["tuplet_ratio"] + 0.05,
        "notes≤1/32≤réf+5pts": pres["very_short_ratio"] <= ref_pres["very_short_ratio"] + 0.05,
        "altérations_cohérentes": pres["accidental_conflict_ratio"] <= ref_pres["accidental_conflict_ratio"] + 0.03,
        "portée_plausible": (pres.get("staff_outlier_ratio") is not None and
                             pres["staff_outlier_ratio"] <= (ref_pres.get("staff_outlier_ratio") or 0) + 0.05),
        "accords_jouables": pres["unplayable_chords"] <= ref_pres["unplayable_chords"],
        "silences≤2×réf": pres["rests_per_measure"] <= 2 * ref_pres["rests_per_measure"] + 0.5,
    }
    return {"checks": checks, "checks_passed": sum(checks.values()), "checks_total": len(checks)}
