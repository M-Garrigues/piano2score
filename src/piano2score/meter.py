"""Contrôle du niveau métrique de DuET par les temps de Beat This! (règle `meter`).

Défaut mesuré (banc B) : DuET choisit parfois le mauvais niveau de pulsation — la croche jouée
écrite en noire (Bach BWV 858 : 14 mesures au lieu de 7 ; Rachmaninov op. 23/6 : 19 au lieu
de 9 ; Beethoven op. 14/2 en 4/4 au lieu de 2/4) — sans rien signaler dans review.json.

Méthode (DuET n'accepte pas de temps externes : son modèle prédit lui-même mesure et position
de chaque note ; on agit donc autour de lui) :

1. **Niveau de pulsation.** On convertit chaque intervalle entre deux temps Beat This! en
   noires de la partition DuET (correspondance temps joué → position écrite, par les notes).
   Rapport r = noires par temps Beat This! / unité de temps du chiffrage DuET (noire en n/4,
   noire pointée en 6/8…). r ≈ 1 : accord. r ≈ 2 : DuET écrit chaque temps en blanche
   (valeurs doublées) ; r ≈ 0,5 : l'inverse.
2. **Correction par ré-étirement.** Si l'écart dépasse `TOL` et que les temps audio sont
   réguliers, on relance DuET sur le MIDI de jeu étiré dans le temps d'un facteur f = 1/r :
   le temps audio dure alors ce que DuET prenait pour une noire, et DuET réécrit tout (mesures,
   chiffrage, valeurs) de façon cohérente. Les tempos écrits sont remis à l'échelle (× f).
   On ne garde ce second passage que s'il est plus en accord avec Beat This! que le premier.
3. **Regroupement des mesures** (2/4 ↔ 4/4) quand Beat This! compte deux fois moins (ou deux
   fois plus) de temps par mesure que DuET, avec une règle de tempo : 2/4 si la noire est plus
   rapide que `DUPLE_SPLIT_BPM`, 4/4 sinon (ambiguïté réelle, signalée dans review.json).
4. **Signalements `meter`** dans review.json : désaccord persistant (3 contre 4 temps,
   pulsation), regroupement appliqué, durée de mesure inhabituelle, temps peu fiables.

Sans audio (entrée MIDI seule), Beat This! tourne sur un rendu synthétique du MIDI ; mesuré
moins fiable (banc B), il ne sert qu'aux signalements, jamais aux corrections.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

TOL = 1.35                 # écart de pulsation toléré (facteur) avant correction
STRETCH_RANGE = (0.4, 2.6)  # facteurs d'étirement admis
DUPLE_SPLIT_BPM = 84.0     # noire plus rapide : 2/4 ; plus lente : 4/4
BAR_SECONDS_OK = (0.6, 4.5)  # durée de mesure jouée jugée habituelle


# --------------------------------------------------------------------------- utilitaires
def beat_unit(meter: str) -> float:
    """Durée (en noires) du temps du chiffrage : noire en n/4, noire pointée en 6/8…"""
    n, d = (int(x) for x in meter.split("/"))
    if d == 8 and n in (6, 9, 12):
        return 1.5
    if d == 16 and n in (6, 9, 12):
        return 0.75
    return 4.0 / d


def dominant(values):
    return Counter(values).most_common(1)[0][0] if len(values) else None


def time_to_quarter(work: Path, perf_onsets: np.ndarray):
    """Correspondance monotone temps joué (s) -> position écrite (noires) d'après DuET."""
    rec = json.loads((work / "notes.json").read_text())
    z = np.load(work / "score.npz", allow_pickle=False)
    q = z["notes"][:, 1]
    ids = np.array([r["input_id"] for r in rec])
    t = perf_onsets[ids]
    order = np.argsort(t, kind="stable")
    t, q = t[order], q[order]
    # une position par groupe d'attaques (médiane), puis monotonie
    tt, qq = [], []
    i = 0
    while i < len(t):
        j = i
        while j + 1 < len(t) and t[j + 1] - t[i] < 0.03:
            j += 1
        tt.append(float(np.mean(t[i:j + 1])))
        qq.append(float(np.median(q[i:j + 1])))
        i = j + 1
    tt, qq = np.array(tt), np.array(qq)
    # supprime les retours en arrière (notes de passage mal placées) : enveloppe monotone
    keep = qq >= np.maximum.accumulate(qq) - 1e-9
    tt, qq = tt[keep], qq[keep]
    return lambda x: np.interp(x, tt, qq), (float(tt[0]), float(tt[-1])), z


def regularity(times) -> float:
    """Part des intervalles à ±15 % de l'intervalle médian."""
    d = np.diff(np.asarray(times))
    if len(d) < 3:
        return 0.0
    med = np.median(d)
    return float(np.mean(np.abs(d / med - 1) < 0.15))


def analyse(work: Path, perf_onsets: np.ndarray, beat_info: dict | None, scale: float = 1.0) -> dict:
    """Compare la partition DuET (dossier `work`) aux temps Beat This!

    scale : facteur d'étirement du MIDI donné à DuET ; les durées rendues sont ramenées au jeu
    réel (divisées par scale)."""
    q_of, (t0, t1), z = time_to_quarter(work, perf_onsets)
    meters = [str(m) for m in z["meters"]]
    meter = dominant(meters)
    lengths = z["bar_lengths"]
    L = float(dominant(np.round(lengths, 3).tolist()))
    n, d = (int(x) for x in meter.split("/"))
    if abs(n * 4 / d - L) > 0.01 and abs(L * d / 4 - round(L * d / 4)) < 0.01:
        meter = f"{round(L * d / 4)}/{d}"      # chiffrage brut incohérent avec la durée des mesures
    unit = beat_unit(meter)
    span_q = q_of(t1) - q_of(t0)
    spq = (t1 - t0) / span_q / scale if span_q > 0 else None
    res = {"duet_meter": meter, "duet_bars": int(len(lengths)), "duet_bar_quarters": L,
           "duet_meters": dict(Counter(meters)), "seconds_per_quarter": round(spq, 4) if spq else None,
           "bar_seconds": round(L * spq, 3) if spq else None}
    if not beat_info:
        return res
    b = np.array([x for x in beat_info["beats"] if t0 - 0.5 <= x <= t1 + 0.5])
    db = np.array([x for x in beat_info["downbeats"] if t0 - 0.5 <= x <= t1 + 0.5])
    res.update(source=beat_info.get("source"), n_beats=int(len(b)), n_downbeats=int(len(db)),
               beat_regularity=round(regularity(b), 3), downbeat_regularity=round(regularity(db), 3))
    if len(b) >= 8:
        qb = np.diff(q_of(b))
        qb = qb[qb > 0]
        if len(qb):
            qpb = float(np.median(qb))
            res["quarters_per_beat"] = round(qpb, 3)
            res["ratio"] = round(qpb / unit, 3)
            res["beat_seconds"] = round(float(np.median(np.diff(b))) / scale, 4)
    if len(db) >= 4:
        qd = np.diff(q_of(db))
        qd = qd[qd > 0]
        if len(qd):
            res["bt_bar_quarters"] = round(float(np.median(qd)), 3)
            res["bar_ratio"] = round(float(np.median(qd)) / L, 3)
            # temps par mesure selon Beat This!
            bpb = [int(((b >= db[i] - 0.05) & (b < db[i + 1] - 0.05)).sum()) for i in range(len(db) - 1)]
            c = Counter(bpb)
            res["bt_beats_per_bar"] = dominant(bpb)
            res["bt_beats_per_bar_share"] = round(c[dominant(bpb)] / len(bpb), 3)
    return res


def reliable(a: dict) -> bool:
    return (a.get("source") == "audio" and a.get("n_beats", 0) >= 8
            and a.get("beat_regularity", 0) >= 0.6)


def stretch_factor(a: dict) -> float | None:
    """Facteur d'étirement à essayer (None : pas de correction de pulsation)."""
    r = a.get("ratio")
    if r is None or not reliable(a):
        return None
    if abs(math.log(r)) <= math.log(TOL):
        return None
    f = 1.0 / r
    if not STRETCH_RANGE[0] <= f <= STRETCH_RANGE[1]:
        return None
    return round(f, 4)


def better(new: dict, old: dict) -> bool:
    rn, ro = new.get("ratio"), old.get("ratio")
    if rn is None or ro is None:
        return False
    return abs(math.log(rn)) < abs(math.log(ro)) and abs(math.log(rn)) <= math.log(TOL)


def stretch_midi(src: Path, dst: Path, f: float) -> None:
    import pretty_midi

    pm = pretty_midi.PrettyMIDI(str(src))
    for inst in pm.instruments:
        for n in inst.notes:
            n.start *= f
            n.end *= f
        for c in inst.control_changes:
            c.time *= f
    pm.write(str(dst))


def rescale_tempo_xml(path: Path, f: float) -> int:
    """Tempos écrits (métronome, <sound tempo>) ramenés au jeu réel : × f."""
    import xml.etree.ElementTree as ET

    tree = ET.parse(path)
    n = 0
    for snd in tree.getroot().iter("sound"):
        if snd.get("tempo"):
            snd.set("tempo", f"{float(snd.get('tempo')) * f:.2f}".rstrip("0").rstrip("."))
            n += 1
    for pm in tree.getroot().iter("per-minute"):
        try:
            pm.text = str(max(1, round(float(pm.text) * f)))
            n += 1
        except (TypeError, ValueError):
            pass
    body = ET.tostring(tree.getroot(), encoding="unicode")
    head = path.read_text(encoding="utf-8").split("<score-partwise", 1)[0]
    path.write_text(head + body + "\n", encoding="utf-8")
    return n


# ------------------------------------------------------------------------ regroupement
def regroup_plan(a: dict) -> str | None:
    """'split' (4/4 -> 2/4), 'merge' (2/4 -> 4/4) ou None."""
    br, meter = a.get("bar_ratio"), a.get("duet_meter")
    if br is None or not reliable(a) or a.get("downbeat_regularity", 0) < 0.4:
        return None
    # pulsation d'accord (sinon les premiers temps de Beat This! ne sont pas comparables)
    r = a.get("ratio")
    if r is None or abs(math.log(r)) > math.log(TOL):
        return None
    spq = a.get("seconds_per_quarter")
    if not spq:
        return None
    bpm = 60.0 / spq
    bpb = a.get("bt_beats_per_bar")
    if meter == "4/4" and bpb == 2 and abs(math.log(br / 0.5)) < math.log(1.1) \
            and bpm >= DUPLE_SPLIT_BPM:
        return "split"
    if meter == "2/4" and bpb == 4 and abs(math.log(br / 2.0)) < math.log(1.1) \
            and bpm < DUPLE_SPLIT_BPM:
        return "merge"
    return None


def regroup_score(score, how: str, downbeats_q=None):
    """Nouvelles barres de mesure (sans toucher aux notes) : split 4/4 -> 2/4, merge 2/4 -> 4/4."""
    starts, lengths = list(score.bar_starts), list(score.bar_lengths)
    meters, keys = list(score.meters), list(score.keys)
    ns, nl, nm, nk = [], [], [], []
    if how == "split":
        for s, L, m, k in zip(starts, lengths, meters, keys):
            if m != "4/4" or L <= 2:
                ns.append(s); nl.append(L); nm.append("2/4" if m == "4/4" else m); nk.append(k)
                continue
            # découpe depuis la fin : une levée de 3 temps devient 1 + 2
            pieces = []
            rest = L
            while rest > 2 + 1e-6:
                pieces.insert(0, 2.0)
                rest -= 2.0
            pieces.insert(0, rest)
            x = s
            for p in pieces:
                ns.append(x); nl.append(p); nm.append("2/4"); nk.append(k)
                x += p
    else:  # merge
        phase = 0
        if downbeats_q is not None and len(downbeats_q):
            hits = []
            for ph in (0, 1):
                bars = [starts[i] for i in range(ph, len(starts), 2)]
                hits.append(sum(min(abs(np.array(bars) - d)) < 0.5 for d in downbeats_q))
            phase = int(np.argmax(hits))
        i = 0
        if phase == 1:
            ns.append(starts[0]); nl.append(lengths[0]); nm.append("4/4"); nk.append(keys[0])
            i = 1
        while i < len(starts):
            if i + 1 < len(starts) and meters[i] == meters[i + 1] == "2/4":
                ns.append(starts[i]); nl.append(lengths[i] + lengths[i + 1]); nm.append("4/4")
                nk.append(keys[i])
                i += 2
            else:
                ns.append(starts[i]); nl.append(lengths[i])
                nm.append("4/4" if meters[i] == "2/4" else meters[i]); nk.append(keys[i])
                i += 1
    score.bar_starts = np.array(ns, dtype=float)
    score.bar_lengths = np.array(nl, dtype=float)
    score.meters = nm
    score.keys = np.array(nk)
    return score


# ------------------------------------------------------------------------- review.json
def review_items(a: dict, actions: list[str]) -> list[dict]:
    """Points `meter` pour review.json."""
    items = []

    def add(prio, question, evidence, auto, options=None):
        n = sum(1 for it in items if it["kind"] == "meter")
        items.append({"id": f"meter:{n + 1}", "kind": "meter", "priority": prio, "bars": "1-",
                      "question": question, "evidence": evidence, "auto": auto,
                      "options": options or [{"label": "garder", "edit": None}]})

    meter = a.get("duet_meter")
    src = a.get("source")
    weak = "" if src == "audio" else " (temps estimés sur un rendu synthétique du MIDI : peu fiables)"
    for act in actions:
        if act.startswith("stretch"):
            rb = a.get("ratio_before", 1)
            add("high", "Niveau de pulsation corrigé : DuET écrivait chaque temps entendu en "
                f"{'valeurs deux fois trop longues' if rb > 1 else 'valeurs trop courtes'} ; la "
                "partition a été refaite sur le MIDI étiré pour que le temps entendu devienne le "
                "temps du chiffrage. Mesures et valeurs à vérifier.",
                f"Beat This! : un temps entendu valait {rb} temps du chiffrage DuET avant "
                f"correction, {a.get('ratio')} après",
                f"MIDI étiré × {act.split('x', 1)[1]} avant DuET, tempos écrits remis à l'échelle")
        elif act in ("split", "merge"):
            add("medium", "2/4 ou 4/4 ? Les premiers temps entendus tombent "
                + ("toutes les deux noires : mesures coupées en deux (2/4)." if act == "split"
                   else "toutes les quatre noires : mesures regroupées par deux (4/4)."),
                f"Beat This! : {a.get('bt_beats_per_bar')} temps par mesure "
                f"({100 * a.get('bt_beats_per_bar_share', 0):.0f} % des mesures), noire à "
                f"{60 / a['seconds_per_quarter']:.0f}",
                f"chiffrage {'2/4' if act == 'split' else '4/4'}")
    r = a.get("ratio")
    if r is not None and abs(math.log(r)) > math.log(TOL) and not any(x.startswith("stretch") for x in actions):
        add("high" if reliable(a) else "low",
            f"Pulsation incertaine : un temps entendu vaut {r:.2f} temps du chiffrage {meter}. "
            "Valeurs doublées ou divisées par deux ?" + weak,
            f"Beat This! : temps médian {a.get('beat_seconds')} s ; DuET : noire = "
            f"{a.get('seconds_per_quarter')} s", "aucune correction")
    br = a.get("bar_ratio")
    if br is not None and abs(math.log(br)) > math.log(1.2) and (a.get("bt_beats_per_bar") or 0) >= 2 \
            and not any(x in ("split", "merge") for x in actions):
        duple = meter in ("2/4", "4/4", "2/2") and min(abs(math.log(br / 2)), abs(math.log(br / 0.5))) < math.log(1.2)
        if a.get("downbeat_regularity", 0) >= 0.5 or src == "audio":
            add(("medium" if duple else "high")
                if reliable(a) and a.get("bt_beats_per_bar_share", 0) >= 0.6 else "low",
                f"Chiffrage incertain : DuET écrit {meter} ({a.get('duet_bar_quarters'):g} noires par "
                f"mesure), les premiers temps entendus donnent {a.get('bt_bar_quarters'):g} noires "
                f"par mesure ({a.get('bt_beats_per_bar')} temps)." + weak,
                f"Beat This! : {a.get('bt_beats_per_bar')} temps par mesure dans "
                f"{100 * a.get('bt_beats_per_bar_share', 0):.0f} % des mesures",
                "chiffrage de DuET gardé")
    bs = a.get("bar_seconds")
    if bs and not BAR_SECONDS_OK[0] <= bs <= BAR_SECONDS_OK[1]:
        add("medium", f"Mesure inhabituellement {'courte' if bs < BAR_SECONDS_OK[0] else 'longue'} "
            f"({bs:.2f} s jouées par mesure de {meter}) : mesures doublées ou fusionnées ?",
            f"durée médiane d'une mesure : {bs:.2f} s", "aucune correction")
    return items
