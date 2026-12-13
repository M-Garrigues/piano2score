"""Règles d'armure appliquées au choix d'armure de DuET (`duet.readable.keyfit.propose`).

DuET choisit une armure par mesure (Viterbi sur les notes hors gamme, cf. keyfit.py). Deux
défauts mesurés par le banc B :

* `modulation` — une modulation passagère reçoit sa propre armure (Bach BWV 862 m. 9–18 en
  mi♭ au lieu de rester à 4 bémols ; Schumann m. 14–17 à 3 bémols). Règle : une nouvelle
  armure n'est gardée que si la région dure au moins `MIN_BARS` mesures **et** économise
  nettement des altérations accidentelles (au moins `MIN_GAIN_PER_BAR` altérations affichées
  par mesure de moins que l'armure voisine, et plus que le coût des deux changements
  d'armure). Sinon la région reprend l'armure voisine (les altérations sont écrites).
* `enharmonic` — orthographe enharmonique de l'armure (Bach BWV 858 en fa♯ majeur écrit en
  sol♭ majeur). Règle : jamais 7 altérations quand l'équivalent enharmonique en a 5 ;
  entre ±6 (fa♯ majeur / sol♭ majeur, ré♯ mineur / mi♭ mineur), on choisit d'après le mode
  le nom de tonique dont la tonalité parallèle existe (fa♯ majeur, mi♭ mineur) ; mode
  incertain : choix de DuET gardé. L'orthographe des notes suit, puisque DuET épelle ensuite
  chaque note dans l'armure retenue (spellfit). Limite : la♭ mineur écrit avec l'armure de
  la♭ majeur (4 bémols, Schubert D899/4) n'est pas un équivalent enharmonique de sol♯ mineur
  (5 dièses) mais un choix d'éditeur fondé sur toute la pièce ; la règle ne le reproduit pas.

Les deux règles se désactivent par `--disable-rules modulation,enharmonic`.
"""

from __future__ import annotations

import contextlib
from collections import Counter

MIN_BARS = 8              # durée minimale (mesures) d'une nouvelle armure
MIN_GAIN_PER_BAR = 2.5    # altérations affichées économisées par mesure, au minimum

SCALE = (0, 2, 4, 5, 7, 9, 11)


def scale_pcs(k: int) -> set[int]:
    tonic = (7 * k) % 12
    return {(tonic + d) % 12 for d in SCALE}


def displayed_accidentals(bar_pitches, k: int) -> float:
    """Altérations affichées dans une mesure avec l'armure k (une par hauteur hors gamme et
    par mesure ; une note de la gamme ramenée après une altération en coûte une aussi)."""
    sc = scale_pcs(k)
    out = {p for p, _ in bar_pitches if p % 12 not in sc}
    # une même hauteur (octave comprise) n'est altérée qu'une fois par mesure ; le retour à la
    # note de la gamme sur la même ligne demande un bécarre : ~1 de plus si la ligne revient
    back = {p for p, _ in bar_pitches if p % 12 in sc and any(abs(p - q) == 1 for q in out)}
    return len(out) + 0.5 * len(back)


def regions(keys):
    out, a = [], 0
    for m in range(1, len(keys) + 1):
        if m == len(keys) or keys[m] != keys[a]:
            out.append([a, m - 1, keys[a]])
            a = m
    return out


def stabilize(keys, bar_pitches, min_bars=MIN_BARS, min_gain=MIN_GAIN_PER_BAR, log=None,
              protect=None, protect_min=16):
    """Retire les armures de modulations passagères (voir le docstring du module).

    De gauche à droite, chaque nouvelle armure doit se justifier face à l'armure en cours :
    au moins `min_bars` mesures (le double pour une tonalité voisine, à une quinte : une
    modulation à la dominante ou à la sous-dominante ne change presque jamais l'armure dans
    une édition) et un gain d'altérations affichées d'au moins `min_gain` par mesure et
    supérieur au coût des deux changements. L'armure d'ouverture, elle, est remplacée par la
    suivante si elle ne se justifie pas face à elle (ouverture chromatique, Polonaise op. 53).
    protect : armure de référence de la pièce (analyse globale) ; une région durable (au moins
    `protect_min` mesures) dans cette armure n'est jamais remplacée.
    """
    keys = list(keys)
    if len(set(keys)) < 2:
        return keys

    def cost(lo, hi, k):
        return sum(displayed_accidentals(bar_pitches[m], k) for m in range(lo, hi + 1))

    def justified(lo, hi, k1, k0):
        n = hi - lo + 1
        need = min_bars * (2 if abs(k1 - k0) == 1 else 1)
        gain = cost(lo, hi, k0) - cost(lo, hi, k1)
        return n >= need and gain >= max(min_gain * n, 2 * (1 + abs(k1 - k0))), gain

    regs = regions(keys)
    for i in range(1, len(regs)):
        lo, hi, k1 = regs[i]
        k0 = keys[lo - 1]
        if k1 == k0 or (k1 == protect and hi - lo + 1 >= protect_min):
            continue
        ok, gain = justified(lo, hi, k1, k0)
        if not ok:
            keys[lo:hi + 1] = [k0] * (hi - lo + 1)
            if log is not None:
                log.append({"bars": [lo, hi], "from": k1, "to": k0, "n_bars": hi - lo + 1,
                            "gain": round(gain, 1)})
    regs = regions(keys)
    if len(regs) >= 2:
        lo, hi, k1 = regs[0]
        k0 = regs[1][2]
        ok, gain = justified(lo, hi, k1, k0)
        ok = ok or (k1 == protect and hi - lo + 1 >= protect_min)
        if not ok:
            keys[lo:hi + 1] = [k0] * (hi - lo + 1)
            if log is not None:
                log.append({"bars": [lo, hi], "from": k1, "to": k0, "n_bars": hi - lo + 1,
                            "gain": round(gain, 1), "opening": True})
    return keys


def _mode(bar_pitches_region, k: int) -> str | None:
    """'major', 'minor' ou None : sensible du mineur relatif et basses sur les toniques."""
    T = (7 * k) % 12
    t_min = (T + 9) % 12
    lead_min = (T + 8) % 12      # sensible du mineur relatif (hors gamme de l'armure)
    w = Counter()
    bass = Counter()
    for ps in bar_pitches_region:
        for p, v in ps:
            w[p % 12] += v
        if ps:
            bass[min(p for p, _ in ps) % 12] += 1
    total = sum(w.values()) or 1
    score = 0.0
    score += 3.0 * w[lead_min] / total                     # sensible du mineur
    score += (bass[t_min] - bass[T]) / max(1, sum(bass.values()))
    score += (w[t_min] - w[T]) / total
    if score > 0.08:
        return "minor"
    if score < -0.08:
        return "major"
    return None


def enharmonic(keys, bar_pitches, log=None):
    """Orthographe enharmonique lisible pour chaque région d'armure."""
    keys = list(keys)
    for lo, hi, k in regions(keys):
        twin = k - 12 if k > 0 else k + 12
        if not -7 <= twin <= 7 or twin == k:
            continue
        new = k
        if abs(k) == 7:
            new = twin                                   # 7 altérations -> 5 de l'autre côté
        elif abs(k) == 6:
            mode = _mode(bar_pitches[lo:hi + 1], k)
            if mode == "major":
                new = 6                                  # fa♯ majeur (fa♯ mineur existe)
            elif mode == "minor":
                new = -6                                 # mi♭ mineur (mi♭ majeur existe)
        if new != k:
            keys[lo:hi + 1] = [new] * (hi - lo + 1)
            if log is not None:
                log.append({"bars": [lo, hi], "from": k, "to": new})
    return keys


@contextlib.contextmanager
def patched_keyfit(disabled=frozenset(), log: dict | None = None):
    """Applique `modulation` et `enharmonic` au choix d'armure de DuET (keyfit.propose)."""
    active = {"modulation", "enharmonic"} - set(disabled)
    if not active:
        yield
        return
    from duet.readable import keyfit

    orig = keyfit.propose

    def propose(bar_pitches, model_keys, *args, **kwargs):
        keys, C = orig(bar_pitches, model_keys, *args, **kwargs)
        rec = {"duet": list(keys)}
        if "modulation" in active:
            rec["modulation"] = []
            keys = stabilize(keys, bar_pitches, log=rec["modulation"])
        if "enharmonic" in active:
            rec["enharmonic"] = []
            keys = enharmonic(keys, bar_pitches, log=rec["enharmonic"])
        rec["final"] = list(keys)
        if log is not None:
            log.setdefault("calls", []).append(rec)
        return keys, C

    propose.p2s_orig = orig          # analyse globale : accès au choix brut de DuET
    propose.p2s_active = active
    keyfit.propose = propose
    try:
        yield
    finally:
        keyfit.propose = orig
