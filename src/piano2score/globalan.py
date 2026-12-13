"""Analyse globale de la mesure et de l'armure (option `--global-analysis`, désactivée par défaut).

DuET décide mesure et armure dans des fenêtres de 32 s ; les règles v2 (`meter.py`, `keys.py`)
regardent l'extrait entier mais seulement à travers la sortie de DuET. Ici on décide à l'échelle
du morceau (ou du chapitre) à partir de preuves indépendantes de DuET, puis on agit sur DuET.

Mesure
------
1. **Preuves sur tout le morceau** : temps et premiers temps de Beat This! (audio entier) ; pour
   chaque temps entendu, une saillance tirée du MIDI de jeu (attaques fortes, note grave, notes
   longues, changement harmonique), centrée-réduite sur la pièce.
2. **Hypothèses** : regroupement des temps par N = 2, 3 ou 4 (et une hypothèse « par sections »
   qui autorise un changement entre 2 et 3, ex. 6/8 → 9/8), chacune mise en mesure par un
   Viterbi sur tous les temps du morceau (temps manquant ou en trop tolérés, avec pénalité).
   Chaque suite de barres (hypothèse, ou barres de DuET ramenées en secondes) reçoit deux notes
   indépendantes : F = accord avec les premiers temps de Beat This!, C = contraste d'accent
   (saillance moyenne sur les barres moins ailleurs).
3. **Décision** : on ne contredit DuET que si l'hypothèse gagnante le bat **sur les deux notes**
   (marges `MIN_F_GAIN`, `MIN_C_GAIN`) et que les temps sont fiables. Le chiffrage visé garde
   l'unité de temps de DuET (simple : N/4 ; composé : 3N/8).
4. **Action** : DuET est relancé avec un **décodage contraint** : chiffrage et longueur de mesure
   imposés à chaque note, numéro de mesure ancré sur les barres de l'hypothèse (tolérance autour
   de chaque barre), MIDI étiré pour que la mesure entendue dure une mesure écrite. Le résultat
   n'est gardé que s'il reste propre (attaques sur la grille au moins aussi bien qu'avant, à
   `MAX_GRID_LOSS` près). Cas particulier : quand DuET a prédit de vrais changements entre mesures
   composées (6/8 → 9/8) que sa gravure « lisible » unifie, on garde ses changements si les preuves
   globales les soutiennent (Liszt S145/2).

Armure
------
Armure de référence de la pièce : profils de Krumhansl-Kessler et de Temperley (Kostka-Payne)
corrélés à l'histogramme des hauteurs de toute la pièce (durées), débuts et fins pondérés.
Puis, sur les armures retenues par DuET et les règles v2 : orthographe enharmonique la plus proche
de la référence ; une région en mineur homonyme d'une pièce en majeur garde l'armure du majeur
(Schubert D899/4) ; une région dont les notes ne justifient pas mieux son armure que celle de la
référence reprend la référence. DuET réorthographie ensuite les notes dans l'armure retenue.
"""

from __future__ import annotations

import contextlib
import math
from collections import Counter

import numpy as np

# --------------------------------------------------------------------------- réglages
NS = (2, 3, 4)            # temps entendus par mesure essayés
W_DB, W_ACC = 1.0, 0.5    # poids des premiers temps Beat This! et de la saillance (Viterbi)
SKIP_PEN = 3.0            # temps entendu en trop (ignoré) ou manquant
W_TEMPO = 3.0             # écart de durée par temps entre deux mesures voisines (|log|)
CHANGE_PEN = 4.0          # changement de regroupement (hypothèse par sections)
MIN_SECTION_BARS = 4      # section minimale d'une hypothèse par sections
MIN_F_GAIN = 0.15         # marges pour contredire DuET : accord avec les premiers temps (F1),
MIN_C_GAIN = 0.0          # contraste d'accent (écarts-types) : au moins pas pire
MIN_TOTAL_GAIN = 0.50     # et somme des deux
KEEP_MAX_C_LOSS = 0.40    # changements composés de DuET gardés : perte de contraste tolérée
MIN_BEATS = 16
MIN_REGULARITY = 0.45
MAX_GRID_LOSS = 0.10      # perte tolérée de la part d'attaques sur la grille après relance
ANCHOR_TOL = 0.15         # tolérance (fraction de mesure) autour d'une barre ancrée


# ======================================================================= preuves
def notes_of(data) -> dict:
    """Attaques, fins, hauteurs, vélocités du MIDI de jeu lu par DuET (read_performance_midi)."""
    return {"on": np.asarray(data["ref_onset"], float), "off": np.asarray(data["ref_offset"], float),
            "pitch": np.asarray(data["ref_pitch"], int), "vel": np.asarray(data["ref_vel"], float)}


def salience(beats: np.ndarray, notes: dict) -> tuple[np.ndarray, dict]:
    """Saillance de chaque temps entendu (z-score de 4 indices, sommés)."""
    on, off, pit, vel = notes["on"], notes["off"], notes["pitch"], notes["vel"]
    n = len(beats)
    F = np.zeros((n, 4))
    if n < 2 or not len(on):
        return np.zeros(n), {}
    per = float(np.median(np.diff(beats)))
    tol = min(0.07, 0.2 * per)
    bass_ref = float(np.percentile(pit, 20))
    dur = np.minimum(off - on, 2.0)
    order = np.argsort(on)
    on_s = on[order]
    chroma = np.zeros((n, 12))
    for j in range(n):
        a, b = np.searchsorted(on_s, beats[j] - tol), np.searchsorted(on_s, beats[j] + tol)
        sel = order[a:b]
        if len(sel):
            F[j, 0] = math.log1p(vel[sel].sum() / 64.0)
            F[j, 1] = float(np.clip((bass_ref - pit[sel].min()) / 12.0 + 0.5, 0, 2))
            F[j, 2] = math.log1p(dur[sel].sum())
        hi = beats[j + 1] if j + 1 < n else beats[j] + per
        s2 = (on < hi) & (off > beats[j])
        if s2.any():
            w = np.minimum(off[s2], hi) - np.maximum(on[s2], beats[j])
            np.add.at(chroma[j], pit[s2] % 12, np.maximum(w, 0))
    for j in range(1, n):
        a, b = chroma[j - 1], chroma[j]
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        if na > 0 and nb > 0:
            F[j, 3] = 1.0 - float(a @ b) / (na * nb)
    Z = (F - F.mean(0)) / (F.std(0) + 1e-9)
    return Z.sum(1) / 2.0, {"components": ["velocity", "bass", "long_notes", "harmony_change"]}


def downbeat_flags(beats: np.ndarray, downbeats: np.ndarray, tol: float) -> np.ndarray:
    if not len(downbeats):
        return np.zeros(len(beats))
    idx = np.searchsorted(downbeats, beats)
    d = np.full(len(beats), np.inf)
    for k in (idx - 1, idx):
        ok = (k >= 0) & (k < len(downbeats))
        d[ok] = np.minimum(d[ok], np.abs(downbeats[k[ok]] - beats[ok]))
    return (d <= tol).astype(float)


# ======================================================================= Viterbi des barres
def track_bars(beats, flags, sal, Ns=NS, allow_change=False):
    """Mise en mesure des temps entendus, programmation dynamique sur toute la pièce.

    On choisit une suite de temps « premiers de mesure ». Une mesure de N temps en contient N
    (N ± 1 toléré, pénalité SKIP_PEN : temps manquant ou en trop de Beat This!) ; sa durée par
    temps doit rester proche de celle de la mesure précédente (W_TEMPO × |log du rapport|) ;
    un changement de N coûte CHANGE_PEN. Gain d'un premier temps : premier temps Beat This!
    (+W_DB, sinon −W_DB) et saillance (W_ACC × s) ; un premier temps Beat This! à l'intérieur
    d'une mesure coûte 0,5 W_DB. Renvoie (indices des premiers temps, N de chaque mesure, score).
    """
    n = len(beats)
    if n < 4:
        return np.array([], int), [], 0.0
    emit = W_DB * (2 * flags - 1) + W_ACC * sal
    cum = np.concatenate([[0.0], np.cumsum(flags)])
    maxN = max(Ns)
    # état : (j, i, N) = mesure [i, j) de N temps se terminant au premier temps j ; i = None : début
    best: dict = {}
    back: dict = {}
    ends: dict = {}
    for j in range(0, min(n, maxN + 1)):
        for N in Ns:
            best[(j, None, N)] = emit[j] - 0.5 * W_DB * cum[j]
            ends.setdefault(j, []).append((j, None, N))
    for j in range(1, n):
        for N in Ns:
            for c in (N - 1, N, N + 1):
                i = j - c
                if c < 1 or i < 0:
                    continue
                inner = -0.5 * W_DB * (cum[j] - cum[i + 1])
                per = (beats[j] - beats[i]) / N
                cand_best, cand_arg = -np.inf, None
                for key in ends.get(i, ()):
                    _, h, N0 = key
                    v = best[key] - SKIP_PEN * abs(c - N)
                    if N0 != N:
                        v -= CHANGE_PEN
                    if h is not None:
                        per0 = (beats[i] - beats[h]) / N0
                        v -= W_TEMPO * abs(math.log(per / per0))
                    if v > cand_best:
                        cand_best, cand_arg = v, key
                if cand_arg is None:
                    continue
                val = cand_best + inner + emit[j]
                key = (j, i, N)
                if key not in best:
                    ends.setdefault(j, []).append(key)
                if val > best.get(key, -np.inf):
                    best[key] = val
                    back[key] = cand_arg
    # fin : dernière mesure ouverte (temps restants non comptés)
    last = [k for k in best if k[0] >= n - maxN - 1] or list(best)
    end = max(last, key=lambda k: best[k] - 0.5 * W_DB * (cum[n] - cum[k[0] + 1]))
    score = best[end]
    seq = []
    k = end
    while k is not None:
        seq.append(k)
        k = back.get(k)
    seq.reverse()
    dbi = [k[0] for k in seq]
    Nb = [k[2] for k in seq]
    return np.array(dbi, int), Nb, float(score)


# ======================================================================= notes d'une suite de barres
def bar_scores(bar_times, beats, downbeats, sal, span, tol) -> dict:
    """F (accord avec les premiers temps Beat This!) et C (contraste d'accent) d'une suite de
    barres données en secondes, sur l'intervalle joué `span`."""
    t0, t1 = span
    X = np.asarray([x for x in bar_times if t0 - tol <= x <= t1 + tol])
    D = np.asarray([x for x in downbeats if t0 - tol <= x <= t1 + tol])
    res = {"n_bars": int(len(X))}
    if len(X) and len(D):
        hitx = np.array([np.min(np.abs(D - x)) <= tol for x in X])
        hitd = np.array([np.min(np.abs(X - d)) <= tol for d in D])
        p, r = hitx.mean(), hitd.mean()
        res["F"] = round(float(2 * p * r / (p + r)) if p + r else 0.0, 3)
    else:
        res["F"] = 0.0
    if len(X) and len(beats) > 4:
        j = np.searchsorted(beats, X)
        near = []
        for x, k in zip(X, j):
            c = [i for i in (k - 1, k) if 0 <= i < len(beats)]
            i = min(c, key=lambda i: abs(beats[i] - x))
            if abs(beats[i] - x) <= tol:
                near.append(i)
        inside = (beats >= t0 - tol) & (beats <= t1 + tol)
        m = np.zeros(len(beats), bool)
        m[near] = True
        if m.sum() and (inside & ~m).sum():
            res["C"] = round(float(sal[m & inside].mean() - sal[inside & ~m].mean()), 3)
        else:
            res["C"] = 0.0
        if len(X) > 2:
            d = np.diff(X)
            res["bar_regularity"] = round(float(np.mean(np.abs(d / np.median(d) - 1) < 0.15)), 3)
    else:
        res["C"] = 0.0
    return res


def regularity(times, half: int = 4) -> float:
    """Part des intervalles à ±20 % de la médiane locale (±`half` intervalles) : le rubato
    d'ensemble n'est pas compté comme irrégularité."""
    d = np.diff(np.asarray(times))
    if len(d) < 3:
        return 0.0
    loc = np.array([np.median(d[max(0, i - half):i + half + 1]) for i in range(len(d))])
    return float(np.mean(np.abs(d / loc - 1) < 0.2))


def hypotheses(beat_info: dict, notes: dict) -> dict:
    """Hypothèses de mesure sur toute la pièce (Beat This! + saillance du MIDI)."""
    beats = np.asarray(beat_info.get("beats", []), float)
    dbs = np.asarray(beat_info.get("downbeats", []), float)
    out = {"source": beat_info.get("source"), "n_beats": int(len(beats)),
           "beat_regularity": round(regularity(beats), 3), "hyps": {}}
    if len(beats) < MIN_BEATS or not len(notes["on"]):
        out["reliable"] = False
        return out
    per = float(np.median(np.diff(beats)))
    tol = max(0.07, 0.15 * per)
    sal, _ = salience(beats, notes)
    flags = downbeat_flags(beats, dbs, tol)
    span = (float(notes["on"].min()), float(notes["on"].max()))
    out.update(beat_seconds=round(per, 4), tol=round(tol, 3), span=span)
    for name, Ns, ch in [(f"N{N}", (N,), False) for N in NS] + [("sections", (2, 3), True)]:
        dbi, Nb, sc = track_bars(beats, flags, sal, Ns, ch)
        if not len(dbi):
            continue
        X = beats[dbi]
        h = {"N": Nb, "downbeats": [round(float(x), 4) for x in X], "viterbi": round(sc, 2),
             **bar_scores(X, beats, dbs, sal, span, tol)}
        if ch:
            secs = sections(Nb)
            h["sections"] = secs
            if len(secs) < 2 or min(s[2] for s in secs) < MIN_SECTION_BARS:
                continue            # pas de vraie section : même chose que N2 / N3
        out["hyps"][name] = h
    out["reliable"] = bool(beat_info.get("source") == "audio"
                           and out["beat_regularity"] >= MIN_REGULARITY)
    out["_sal"] = sal
    out["_beats"] = beats
    out["_dbs"] = dbs
    return out


def sections(Nb) -> list[list[int]]:
    """[(N, première mesure, nb de mesures)] d'une suite de regroupements."""
    out = []
    for i, N in enumerate(Nb):
        if out and out[-1][0] == N:
            out[-1][2] += 1
        else:
            out.append([N, i, 1])
    return out


def public(h: dict) -> dict:
    return {k: v for k, v in h.items() if not k.startswith("_")}


# ======================================================================= barres de DuET en secondes
def duet_bars_seconds(work, perf_onsets, scale: float = 1.0, bars=None):
    """Temps joués (s, MIDI non étiré) des barres de la partition DuET du dossier `work`.

    bars : (starts, meters) à utiliser à la place de ceux de score.npz (ex. mesures unifiées)."""
    from . import meter

    q_of, (t0, t1), z = meter.time_to_quarter(work, perf_onsets)
    tt = np.linspace(t0, t1, 20000)
    qq = q_of(tt)
    starts = np.asarray(z["bar_starts"], float) if bars is None else np.asarray(bars[0], float)
    meters = [str(m) for m in z["meters"]] if bars is None else list(bars[1])
    times = []
    for b in starts:
        if b < qq[0] - 1e-6 or b > qq[-1] + 1e-6:
            continue
        k = int(np.searchsorted(qq, b))
        times.append(float(tt[min(k, len(tt) - 1)]) / scale)
    return np.asarray(times), meters, z


def engraved_bars(z, engraving: dict | None) -> tuple | None:
    """Barres réellement écrites par la gravure lisible de DuET, en noires du modèle.

    Avec un seul chiffrage, la gravure refait des mesures régulières depuis 0 (la levée est la
    partie vide de la 1re mesure), décalées d'une demi-mesure si elle a appliqué ce décalage ;
    avec des changements de mesure, elle garde les barres du modèle (score.npz)."""
    from duet.readable.meter import parse

    summ = (engraving or {}).get("summary") or {}
    mets = summ.get("meters") or {}
    if len(mets) != 1:
        return None
    m = next(iter(mets))
    try:
        L = float(parse(m).bar_q)
    except (ValueError, NotImplementedError):
        return None
    off = float((summ.get("half_bar_shift") or {}).get("offset_beats") or 0.0)
    end = float(np.max(z["notes"][:, 1])) + L + off
    st = np.arange(0.0, end, L) - off
    return st, [m] * len(st)


def unified_bars(z) -> tuple | None:
    """Barres qu'écrira la gravure « lisible » de DuET quand toutes les sections sont composées
    (elle unifie alors au chiffrage le plus fréquent, sans garder les changements)."""
    from duet.readable.meter import parse

    meters = [str(m) for m in z["meters"]]
    if len(set(meters)) < 2:
        return None
    if not all(parse(m).compound for m in meters):
        return None
    main = parse(Counter(meters).most_common(1)[0][0])
    L = float(main.bar_q)
    end = float(z["bar_starts"][-1] + z["bar_lengths"][-1])
    st = np.arange(0.0, end, L)
    return st, [str(main)] * len(st)


# ======================================================================= décision
def target_meter(duet_meter: str, N: int) -> tuple[int, int]:
    n, d = (int(x) for x in duet_meter.split("/"))
    compound = d == 8 and n % 3 == 0 and n >= 6
    if compound:
        return 3 * N, 8
    return N, (d if d in (2, 4, 8) else 4)


def decide(H: dict, current: dict, duet_meter: str) -> dict:
    """Compare la meilleure hypothèse globale aux barres actuelles (F, C). Renvoie la décision."""
    dec = {"action": None, "current": current}
    hyps = H.get("hyps", {})
    if not hyps:
        dec["reason"] = "pas d'hypothèse (trop peu de temps)"
        return dec
    # l'hypothèse « par sections » ne sert qu'à soutenir des changements prédits par DuET
    # (keep_compound_changes) : jamais à imposer un changement que DuET n'a pas vu
    total = {k: h["F"] + h["C"] for k, h in hyps.items() if k != "sections"}
    best = max(total, key=total.get)
    order = sorted(total, key=total.get, reverse=True)
    h = hyps[best]
    dec.update(best=best, scores={k: {"F": hyps[k]["F"], "C": hyps[k]["C"]} for k in hyps},
               margin_vs_second=round(total[best] - total[order[1]], 3) if len(order) > 1 else None)
    dF = h["F"] - current.get("F", 0)
    dC = h["C"] - current.get("C", 0)
    dec["gain"] = {"F": round(dF, 3), "C": round(dC, 3)}
    if not H.get("reliable"):
        dec["reason"] = "temps Beat This! peu fiables"
        return dec
    n, d = (int(x) for x in duet_meter.split("/"))
    cur_beats = n // 3 if (d == 8 and n % 3 == 0 and n >= 6) else n
    if best != "N3" or cur_beats not in (2, 4):
        # Seul le passage binaire -> ternaire (3/4 lu en 4/4, 9/8 lu en 6/8) est corrigé : sur les
        # œuvres propres, les regroupements par 2 de Beat This! sont trop souvent faux (piste
        # 2/4 <-> 4/4 laissée à la règle `meter` v2), et un ternaire écrit n'est jamais remplacé.
        dec["reason"] = (f"hypothèse {best} contre {duet_meter} : seule la correction binaire -> "
                         "ternaire est autorisée")
        return dec
    if dF >= MIN_F_GAIN and dC >= MIN_C_GAIN and dF + dC >= MIN_TOTAL_GAIN:
        Nb = h["N"]
        dec["action"] = "redecode"
        dec["sections"] = h.get("sections") or [[Nb[0], 0, len(Nb)]]
        dec["meters"] = [list(target_meter(duet_meter, s[0])) for s in dec["sections"]]
        dec["downbeats"] = h["downbeats"]
    else:
        dec["reason"] = "barres actuelles non contredites par les deux preuves"
    return dec


def meter_at_fn(dec: dict, scale: float = 1.0):
    """t (s, MIDI éventuellement étiré) -> (num, den) imposé."""
    db = np.asarray(dec["downbeats"]) * scale
    bounds, mets = [], []
    for (N, b0, nb), m in zip(dec["sections"], dec["meters"]):
        bounds.append(db[b0] if b0 < len(db) else np.inf)
        mets.append(tuple(m))
    bounds[0] = -np.inf

    def f(t):
        k = int(np.searchsorted(np.asarray(bounds), t, side="right")) - 1
        return mets[max(k, 0)]
    return f


def bar_at_fn(dec: dict, scale: float = 1.0, tol: float = ANCHOR_TOL):
    """t -> ensemble des numéros de mesure admis (ancrage sur les barres de l'hypothèse).

    Une note appartient à la mesure qui la contient ; juste avant une barre (dans `tol` × la
    durée de la mesure, au plus 0,12 s : anticipation, accord arpégé), elle peut aussi
    appartenir à la suivante. Mesure 0 : levée s'il y a des notes avant la première barre."""
    db = np.asarray(dec["downbeats"]) * scale
    if len(db) < 2:
        return None
    lens = np.diff(db)
    lens = np.append(lens, lens[-1])
    state = {"pickup": None}

    def f(t, first_onset):
        if state["pickup"] is None:
            state["pickup"] = bool(first_onset < db[0] - min(0.12 * scale, tol * lens[0]))
        off = 1 if state["pickup"] else 0
        k = int(np.searchsorted(db, t, side="right")) - 1       # -1 : avant la 1re barre
        allowed = {k}
        if k + 1 < len(db) and db[k + 1] - t < min(0.12 * scale, tol * lens[max(k, 0)]):
            allowed.add(k + 1)
        if k == len(db) - 1 and t - db[k] > (1 + tol) * lens[k]:
            allowed.add(k + 1)                                  # après la dernière barre connue
        return {a + off for a in allowed if a + off >= 0}
    return f


# ======================================================================= décodage contraint de DuET
@contextlib.contextmanager
def constrained_decoding(duet, meter_at, bar_at=None, log: dict | None = None):
    """Impose à DuET le chiffrage (et la longueur de mesure) de chaque note selon son temps
    d'attaque, et ancre son numéro de mesure (bar_at). Réversible."""
    import torch
    import duet.pipeline as dp

    model = duet.model
    codec = model.codec
    lengths = np.asarray(codec.tick_values["bar_length"])
    st = {"queue": [], "k": 0, "first": None, "forced_bar": 0, "n": 0}
    obw = dp.build_window
    ocon = model.constrain

    def bw(data, start):
        batch, ids, left = obw(data, start)
        on = np.asarray(data["ref_onset"])
        if st["first"] is None:
            st["first"] = float(on.min())
        o = on[ids]
        st["queue"] = list(o[o >= start])
        st["k"] = 0
        return batch, ids, left

    def con(logits, anchor):
        if st["k"] >= len(st["queue"]):
            return ocon(logits, anchor)
        t = float(st["queue"][st["k"]])
        st["k"] += 1
        st["n"] += 1
        n, d = meter_at(t)
        L = round(480 * 4 * n / d)
        new = [x.clone() for x in logits]
        dev = new[0].device

        def only(j, ok):
            m = torch.full_like(new[j][0, -1], -torch.inf)
            m[torch.as_tensor(ok, device=dev)] = 0
            new[j][0, -1] = new[j][0, -1] + m

        okn = np.zeros(codec.sizes[6], bool)
        okn[n - 1] = True
        only(6, okn)
        okd = np.zeros(codec.sizes[7], bool)
        okd[codec.denominators.index(d)] = True
        only(7, okd)
        s0 = new[0][0, -1].float()
        rel = np.arange(codec.sizes[0]) - codec.bar_offset + anchor
        okb = rel >= 0
        if bar_at is not None:
            allowed = bar_at(t, st["first"])
            cand = okb & np.isin(rel, sorted(allowed))
            if cand.any():
                okb = cand
                st["forced_bar"] += 1
        only(0, okb)
        bar = int(rel[int(torch.argmax(new[0][0, -1].float()))])
        okl = (lengths == L) if bar > 0 else ((lengths > 0) & (lengths <= L))
        only(5, okl)
        return ocon(new, anchor)

    dp.build_window = bw
    model.constrain = con
    try:
        yield st
    finally:
        dp.build_window = obw
        try:
            del model.constrain
        except AttributeError:
            model.constrain = ocon
        if log is not None:
            log.update(constrained_notes=st["n"], anchored_notes=st["forced_bar"])


@contextlib.contextmanager
def keep_compound_changes(enabled: bool):
    """La gravure lisible de DuET garde les changements de mesure entre chiffrages composés
    (6/8 → 9/8) au lieu de tout unifier au plus fréquent."""
    if not enabled:
        yield
        return
    import duet.readable.pipeline as rp
    from duet.readable import meter as rm

    orig = rp.analyse_meter

    def analyse(score, onsets, log):
        meters = [str(m) for m in score.get("meters", ["4/4"])]
        if len(set(meters)) > 1 and all(rm.parse(m).compound for m in meters):
            q = score["notes"][:, 1].astype(float).copy()
            qd = score["notes"][:, 2].astype(float).copy()
            counts = Counter(meters)
            main = rm.parse(counts.most_common(1)[0][0])
            lengths = score.get("bar_lengths", [float(rm.parse(m).bar_q) for m in meters])
            bars = [(float(b), *(int(v) for v in str(m).split("/")), float(L))
                    for b, m, L in zip(score["bar_starts"].astype(float), meters, lengths)]
            log(f"WARNING meter: compound meter changes kept (global analysis) {dict(counts)}")
            return main, q, qd, (lambda p: p), bars
        return orig(score, onsets, log)

    rp.analyse_meter = analyse
    try:
        yield
    finally:
        rp.analyse_meter = orig


def grid_share(engraving: dict | None) -> float | None:
    s = ((engraving or {}).get("summary") or {}).get("onsets_within_0_06_beat")
    try:
        a, b = (int(x) for x in str(s).split("/"))
        return a / b if b else None
    except ValueError:
        return None


def review_items(dec: dict, applied: str | None) -> list[dict]:
    """Points `meter` (analyse globale) pour review.json, avec la marge de décision."""
    items = []
    cur = dec.get("current", {})
    best = dec.get("best")
    hs = dec.get("scores", {})
    ev = (f"pièce entière : barres actuelles F={cur.get('F')} C={cur.get('C')} ; "
          + ", ".join(f"{k} F={v['F']} C={v['C']}" for k, v in hs.items()))
    if applied:
        mets = " puis ".join(f"{a}/{b}" for a, b in dec.get("meters", []))
        items.append({"id": "meter:global-1", "kind": "meter", "priority": "high", "bars": "1-",
                      "question": f"Mesure décidée sur tout le morceau : {mets} (regroupement "
                                  f"{best}), DuET relancé avec ce chiffrage imposé. À vérifier.",
                      "evidence": ev + f" ; marge F +{dec['gain']['F']}, C +{dec['gain']['C']}",
                      "auto": applied, "margin": dec.get("gain"),
                      "options": [{"label": "garder", "edit": None}]})
    elif dec.get("kept_changes"):
        items.append({"id": "meter:global-1", "kind": "meter", "priority": "medium", "bars": "1-",
                      "question": "Changements de mesure entre chiffrages composés gardés "
                                  f"({dec['kept_changes']}) : la pièce entière les soutient.",
                      "evidence": ev, "auto": "changements de DuET conservés",
                      "margin": dec.get("changes_gain"),
                      "options": [{"label": "garder", "edit": None}]})
    elif best and dec.get("gain") and dec["gain"]["F"] > 0.1 and dec["gain"]["C"] > 0.1:
        items.append({"id": "meter:global-1", "kind": "meter", "priority": "low", "bars": "1-",
                      "question": f"Mesure possible autre que celle écrite (regroupement {best}), "
                                  "marge insuffisante pour corriger.",
                      "evidence": ev, "auto": "aucune correction", "margin": dec.get("gain"),
                      "options": [{"label": "garder", "edit": None}]})
    return items


# ======================================================================= armure globale
# Profils tonaux (do = 0). Krumhansl-Kessler (1982) et Temperley (Kostka-Payne, 2007).
KK_MAJ = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
KK_MIN = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
KP_MAJ = [0.748, 0.060, 0.488, 0.082, 0.670, 0.460, 0.096, 0.715, 0.104, 0.366, 0.057, 0.400]
KP_MIN = [0.712, 0.084, 0.474, 0.618, 0.049, 0.460, 0.105, 0.747, 0.404, 0.067, 0.133, 0.330]
EDGE_SHARE = 0.1          # part de la pièce comptée comme « début » et « fin »
EDGE_WEIGHT = 2.0
PARALLEL_MAX_SHARE = 0.5  # une région en mineur homonyme plus longue garde sa propre armure
KEY_MIN_CORR_GAIN = 0.05  # gain de corrélation exigé d'une région pour garder une autre armure


def _corr(h, prof, tonic):
    p = np.roll(np.asarray(prof, float), tonic)
    h = np.asarray(h, float)
    if h.std() == 0:
        return 0.0
    return float(np.corrcoef(h, p)[0, 1])


def key_scores(hist) -> dict:
    """(tonique, 'major'|'minor') -> corrélation moyenne des deux profils."""
    out = {}
    for t in range(12):
        out[(t, "major")] = 0.5 * (_corr(hist, KK_MAJ, t) + _corr(hist, KP_MAJ, t))
        out[(t, "minor")] = 0.5 * (_corr(hist, KK_MIN, t) + _corr(hist, KP_MIN, t))
    return out


def signature(tonic: int, mode: str) -> int:
    """Armure (quintes) la plus usuelle de la tonalité : ≤ 6 altérations ; ±6 : fa♯ majeur,
    mi♭ mineur."""
    maj = tonic if mode == "major" else (tonic + 3) % 12
    k = (7 * maj) % 12          # quintes modulo 12, dans 0..11
    if k > 6:
        k -= 12
    if abs(k) == 6:
        k = 6 if mode == "major" else -6
    return k


def hist_of(bar_pitches, lo=0, hi=None, edges=False):
    hi = len(bar_pitches) - 1 if hi is None else hi
    h = np.zeros(12)
    n = hi - lo + 1
    e = max(1, int(round(EDGE_SHARE * n)))
    for m in range(lo, hi + 1):
        w = EDGE_WEIGHT if edges and (m - lo < e or hi - m < e) else 1.0
        for p, v in bar_pitches[m]:
            h[p % 12] += w * v
    return h


def global_key(bar_pitches, keys=None) -> dict:
    """Armure de référence de la pièce. Avec `keys` (armures par mesure déjà retenues), la
    référence est l'armure qui couvre le plus de mesures (débuts et fins comptés double), et
    les profils ne décident que du mode (majeur, ou mineur relatif) : sur le banc, les profils
    seuls se trompent plus souvent d'armure que DuET (BWV 862, op. 53, op. 14/2)."""
    if keys is not None and len(keys):
        n = len(keys)
        e = max(1, int(round(EDGE_SHARE * n)))
        w = Counter()
        for m, k in enumerate(keys):
            w[int(k)] += EDGE_WEIGHT if (m < e or n - 1 - m < e) else 1.0
        kref = w.most_common(1)[0][0]
        sc = key_scores(hist_of(bar_pitches, edges=True))
        T = (7 * kref) % 12
        maj, mnr = sc[(T, "major")], sc[((T + 9) % 12, "minor")]
        mode = "major" if maj >= mnr else "minor"
        tonic = T if mode == "major" else (T + 9) % 12
        return {"tonic": tonic, "mode": mode, "fifths": kref, "corr": round(max(maj, mnr), 3),
                "margin": round(abs(maj - mnr), 3), "from": "armures majoritaires + mode par profils"}
    sc = key_scores(hist_of(bar_pitches, edges=True))
    # dernière basse : souvent la tonique
    last = next((ps for ps in reversed(bar_pitches) if ps), [])
    order = sorted(sc, key=sc.get, reverse=True)
    best = order[0]
    if last:
        bass = min(p for p, _ in last) % 12
        top = [k for k in order[:3] if sc[order[0]] - sc[k] < 0.03]
        for k in top:
            if k[0] == bass:
                best = k
                break
    return {"tonic": best[0], "mode": best[1], "fifths": signature(*best),
            "corr": round(sc[best], 3), "margin": round(sc[order[0]] - sc[order[1]], 3)}


def _region_best(hist, k):
    """Meilleure corrélation d'une région parmi les deux tonalités d'armure k."""
    T = (7 * k) % 12
    sc = key_scores(hist)
    return max(sc[(T, "major")], sc[((T + 9) % 12, "minor")])


PARALLEL_TOL = 0.05     # le mineur homonyme peut être à 0,05 de corrélation du meilleur ton


def apply_global_key(keys, bar_pitches, ref: dict, log: list | None = None):
    """Armures par mesure cohérentes avec la référence globale (voir le docstring du module)."""
    from .keys import regions

    keys = list(keys)
    kref = ref["fifths"]
    n = len(keys)
    for lo, hi, k in regions(keys):
        if k == kref:
            continue
        new, why = k, None
        h = hist_of(bar_pitches, lo, hi)
        sc = key_scores(h)
        tb = max(sc, key=sc.get)
        # 1. mineur homonyme d'une pièce en majeur : armure du majeur
        pm = sc.get((ref["tonic"], "minor"), -1.0)
        if ref["mode"] == "major" and pm >= sc[tb] - PARALLEL_TOL \
                and (hi - lo + 1) <= PARALLEL_MAX_SHARE * n:
            new, why = kref, "parallel-minor"
        else:
            # 2. orthographe enharmonique la plus proche de la référence
            twin = k - 12 if k > 0 else k + 12
            if -7 <= twin <= 7 and abs(twin - kref) < abs(k - kref) and abs(twin) <= 6:
                new, why = twin, "enharmonic-ref"
            # 3. région que ses notes n'expliquent pas mieux que la référence (hors simple
            #    orthographe enharmonique : mêmes notes, même corrélation)
            if (new - kref) % 12 != 0 and \
                    _region_best(h, new) < _region_best(h, kref) + KEY_MIN_CORR_GAIN:
                new, why = kref, "not-justified"
        if new != k:
            keys[lo:hi + 1] = [new] * (hi - lo + 1)
            if log is not None:
                log.append({"bars": [lo, hi], "from": k, "to": new, "why": why})
    return keys


@contextlib.contextmanager
def patched_global_key(enabled: bool, log: dict | None = None):
    """Ajoute la règle d'armure globale après celles de keys.patched_keyfit (à imbriquer dedans)."""
    if not enabled:
        yield
        return
    from duet.readable import keyfit

    from . import keys as v2

    inner = keyfit.propose
    raw = getattr(inner, "p2s_orig", None)
    active = getattr(inner, "p2s_active", set())

    def propose(bar_pitches, model_keys, *args, **kwargs):
        if raw is None:              # règles v2 désactivées : choix de DuET
            keys, C = inner(bar_pitches, model_keys, *args, **kwargs)
            ref = global_key(bar_pitches, keys)
        else:
            # référence provisoire prise sur le choix brut de DuET ; les règles v2 ne retirent
            # jamais une région durable (≥ 16 mesures) dans cette armure (sur une pièce entière,
            # `modulation` seule remplaçait la♭ majeur par sol♯ mineur dans tout Schubert D899/4) ;
            # puis référence finale sur les armures obtenues. Pas de protection si cette armure
            # est voisine (une quinte) de celle d'ouverture : c'est le cas d'un passage à la
            # dominante que la v2 retire à dessein (op. 14/2 : ré majeur majoritaire dans DuET)
            keys, C = raw(bar_pitches, model_keys, *args, **kwargs)
            ref = global_key(bar_pitches, keys)
            prot = None if abs(ref["fifths"] - keys[0]) == 1 else ref["fifths"]
            v2log: dict = {"duet": list(keys)}
            if "modulation" in active:
                v2log["modulation"] = []
                keys = v2.stabilize(keys, bar_pitches, log=v2log["modulation"],
                                    protect=prot)
            if "enharmonic" in active:
                v2log["enharmonic"] = []
                keys = v2.enharmonic(keys, bar_pitches, log=v2log["enharmonic"])
            v2log["reference_duet"] = ref["fifths"]
            v2log["protected"] = prot
            ref = global_key(bar_pitches, keys)      # référence finale, après les règles v2
        rec = {"reference": ref, "before": list(keys), "changes": []}
        if raw is not None:
            rec["v2_rules"] = {k: v for k, v in v2log.items() if k != "duet"}
        keys = apply_global_key(keys, bar_pitches, ref, rec["changes"])
        rec["final"] = list(keys)
        if log is not None:
            log.setdefault("calls", []).append(rec)
        return keys, C

    keyfit.propose = propose
    try:
        yield
    finally:
        keyfit.propose = inner
