"""Ré-orthographe des notes et armure globale (règle `spelling`), d'après PSE.

Réimplémentation de l'algorithme publié par A. Bouquillard et F. Jacquemard,
*Engraving Oriented Joint Estimation of Pitch Spelling and Local and Global Keys*
(arXiv:2402.10247, 2024) et *Pitch Spelling Jazz Lead Sheets, Solo Transcriptions, Classical
Piano and Monophonic Scores* (arXiv:2606.20198, 2026). Le code des auteurs (gitlab.inria.fr/pse/pse)
n'est pas public (connexion exigée) et sa licence n'a pas pu être vérifiée : rien n'en est repris.

Principe (orienté gravure, sans apprentissage) : on choisit le nom des notes (fa♯ ou sol♭) en
minimisant le nombre d'altérations **écrites**, mesure par mesure, comme un graveur.
1. Table : pour chaque mesure et chacune des 30 tonalités (armure −7..+7, majeur ou mineur
   harmonique), meilleure orthographe des notes de la mesure par recherche en faisceau
   (plus court chemin) ; état = altérations en cours par portée, nom de note et octave ; coût
   lexicographique (altérations écrites, notes hors de la gamme orthographiée de la tonalité,
   doubles altérations et do♭/fa♭/mi♯/si♯ hors gamme, distance sur la ligne des quintes au centre
   de la tonalité).
2. Grille : tonalités candidates = coût total d'altérations à moins de `GLOBAL_TOL` du minimum ;
   tonalités locales par Viterbi (coût de la mesure + `MOD_COST` par quinte de modulation) ;
   tonalité globale = candidate la plus proche des tonalités locales (puis moins d'altérations
   écrites, puis armure la plus courte, puis convention fa♯ majeur / mi♭ mineur, cf. keys.py).
3. Seconde passe : chaque mesure est ré-épelée avec l'armure retenue, le coût « hors gamme » étant
   pris dans la tonalité locale.

Écarts assumés par rapport au papier (simplifications) : 30 tonalités (pas de modes), un seul
modèle de gamme (mineur harmonique), ligne des quintes comme dernier départage, tolérance des
candidates fixée a priori. Les hauteurs MIDI ne changent jamais : seuls step / alter / octave
(si♯, do♭), les <accidental> et les <key> du MusicXML sont réécrits ; liaisons, accords, voix,
portées et durées sont conservés. Une note liée reprend l'orthographe de la note qu'elle prolonge.

Articulation avec keys.py : par défaut (`keys=False`, règle `spelling`), l'armure de DuET (déjà
passée par `modulation` et `enharmonic`) est gardée et seules les notes sont ré-épelées dans cette
armure, le coût « hors gamme » venant des tonalités locales PSE. Avec `keys=True` (option
`--pse-key`), l'armure principale (majoritaire) de DuET est remplacée par l'armure globale PSE ; les
régions secondaires (modulations durables gardées par `modulation`) sont conservées. La règle
`enharmonic` s'applique à l'armure PSE : jamais 7 altérations (équivalent à 5 retenu).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

STEPS = "CDEFGAB"
STEP_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
STEP_FIFTH = {"F": -1, "C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5}
SHARP_ORDER = "FCGDAEB"
ACC_NAME = {-2: "flat-flat", -1: "flat", 0: "natural", 1: "sharp", 2: "double-sharp"}

BEAM = 24            # largeur du faisceau (états d'altérations par mesure)
GLOBAL_TOL = 0.05    # candidates globales : altérations écrites ≤ minimum × (1 + 5 %) (+1)
MOD_COST = 2.0       # coût d'une modulation locale, par quinte (Viterbi des tonalités locales)

# --------------------------------------------------------------------------- tonalités


def sig_alter(step: str, k: int) -> int:
    if k > 0:
        return 1 if step in SHARP_ORDER[:k] else 0
    if k < 0:
        return -1 if step in SHARP_ORDER[::-1][:-k] else 0
    return 0


class Tonality:
    """Armure k (−7..7) et mode ; gamme orthographiée (mineur harmonique pour le mineur)."""

    __slots__ = ("k", "minor", "scale", "center")

    def __init__(self, k: int, minor: bool):
        self.k, self.minor = k, minor
        sc = {(s, sig_alter(s, k)) for s in STEPS}
        if minor:
            # tonique du mineur relatif : 3 quintes au-dessus de la tonique majeure
            tonic_fifth = k + 3
            # sensible = 5 quintes au-dessus de la tonique (degré VII haussé)
            lead = tonic_fifth + 5
            step = _fifth_step(lead)
            sc.discard((step, sig_alter(step, k)))
            sc.add((step, sig_alter(step, k) + 1))
        self.scale = frozenset(sc)
        self.center = k + 2          # milieu des 7 quintes de l'armure (do majeur : ré)

    def __repr__(self):
        return f"{self.k:+d}{'m' if self.minor else 'M'}"


def _fifth_step(f: int) -> str:
    return "FCGDAEB"[(f + 1) % 7]


TONALITIES = [Tonality(k, mi) for k in range(-7, 8) for mi in (False, True)]


def fifths_pos(step: str, alter: int) -> int:
    return STEP_FIFTH[step] + 7 * alter


def key_distance(a: Tonality, b: Tonality) -> float:
    """Distance sur le cercle des quintes (enharmonie : +7 et −5 sont la même tonalité)."""
    d = abs(a.k - b.k) % 12
    return min(d, 12 - d) + (0.5 if a.minor != b.minor else 0.0)


def ton(k: int, minor: bool) -> Tonality:
    return TONALITIES[2 * (k + 7) + int(minor)]


def enharmonic_twin(t: Tonality) -> Tonality:
    """Convention d'édition (cf. keys.enharmonic) : jamais 7 altérations quand l'équivalent en a
    5. À 6 altérations, le coût PSE départage (fa♯ / sol♭ majeur) ; à égalité seulement, convention
    fa♯ majeur / mi♭ mineur (`conv` dans `analyse`)."""
    if abs(t.k) == 7:
        return ton(t.k - 12 if t.k > 0 else t.k + 12, t.minor)
    return t


def near_signature(t: Tonality, sig: int) -> Tonality:
    """Équivalent enharmonique de t le plus proche de l'armure sig (tonalité locale)."""
    ks = [k for k in (t.k - 12, t.k, t.k + 12) if -7 <= k <= 7]
    return ton(min(ks, key=lambda k: abs(k - sig)), t.minor)


def candidates(pc: int, ton: Tonality) -> list[tuple[str, int]]:
    """Noms possibles de la classe de hauteur pc ; doubles altérations seulement si dans la gamme."""
    out = []
    for s in STEPS:
        a = (pc - STEP_PC[s] + 6) % 12 - 6
        if abs(a) <= 1 or (abs(a) == 2 and (s, a) in ton.scale):
            out.append((s, a))
    return out


# --------------------------------------------------------------------------- recherche


def _note_cost(step, alter, ton, state_alt):
    acc = 1 if alter != state_alt else 0
    dist = 0 if (step, alter) in ton.scale else 1
    odd = 1 if dist and (abs(alter) == 2 or (step, alter) in (("C", -1), ("F", -1), ("E", 1), ("B", 1))) else 0
    lof = abs(fifths_pos(step, alter) - ton.center)
    return acc, dist, odd, lof


def spell_bar(notes, sig: int, ton: Tonality, beam: int = BEAM, fixed=None):
    """Meilleure orthographe d'une mesure.

    notes : liste ordonnée de (midi, staff) ; sig : armure (état initial des lignes) ;
    ton : tonalité de référence pour les coûts « hors gamme » et la ligne des quintes ;
    fixed : {indice: (step, alter)} (notes liées : orthographe imposée, sans coût).
    Renvoie (coût, [(step, alter), ...]).
    """
    fixed = fixed or {}
    # faisceau : état (tuple trié des lignes modifiées) -> (coût, choix)
    paths = {(): ((0, 0, 0, 0), ())}
    for i, (midi, staff) in enumerate(notes):
        pc = midi % 12
        opts = [fixed[i]] if i in fixed else candidates(pc, ton)
        new = {}
        for state, (cost, choice) in paths.items():
            sd = dict(state)
            for step, alter in opts:
                line = (staff, step, _octave(midi, step, alter))
                cur = sd.get(line, sig_alter(step, sig))
                if i in fixed:
                    c = (0, 0, 0, 0)
                else:
                    c = _note_cost(step, alter, ton, cur)
                nc = (cost[0] + c[0], cost[1] + c[1], cost[2] + c[2], cost[3] + c[3])
                if alter != cur:
                    sd2 = dict(sd)
                    sd2[line] = alter
                    ns = tuple(sorted(sd2.items()))
                else:
                    ns = state
                old = new.get(ns)
                if old is None or nc < old[0]:
                    new[ns] = (nc, choice + ((step, alter),))
        if len(new) > beam:
            new = dict(sorted(new.items(), key=lambda kv: kv[1][0])[:beam])
        paths = new
    cost, choice = min(paths.values(), key=lambda v: v[0])
    return cost, list(choice)


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def analyse(bars, beam: int = BEAM) -> dict:
    """bars : liste de mesures, chacune liste ordonnée de (midi, staff) (notes non liées).

    Renvoie {'table', 'global', 'local', 'candidates'} (indices dans TONALITIES)."""
    T = len(TONALITIES)
    table = [[spell_bar(b, t.k, t, beam)[0] for t in TONALITIES] if b else [(0, 0, 0, 0)] * T
             for b in bars]
    total = [(0, 0, 0, 0)] * T
    for row in table:
        total = [_add(total[j], row[j]) for j in range(T)]
    amin = min(c[0] for c in total)
    cands = [j for j in range(T) if total[j][0] <= amin * (1 + GLOBAL_TOL) + 1]
    # Viterbi des tonalités locales (coût = altérations écrites + notes hors gamme)
    local = _viterbi([[c[0] + c[1] for c in row] for row in table])

    def conv(j):
        t = TONALITIES[j]
        if abs(t.k) == 6:          # fa♯ majeur / mi♭ mineur (cf. keys.enharmonic)
            return 0 if (t.k > 0) != t.minor else 1
        return 0

    def score(j):
        g = TONALITIES[j]
        d = sum(key_distance(g, TONALITIES[l]) for l in local)
        return (d, total[j][0], total[j][1], abs(g.k), conv(j), total[j][2], total[j][3])
    glob = min(cands, key=score)
    return {"table": table, "global": glob, "local": local, "candidates": cands, "total": total}


def _viterbi(cost):
    if not cost:
        return []
    T = len(TONALITIES)
    D = [[MOD_COST * key_distance(TONALITIES[a], TONALITIES[b]) for b in range(T)] for a in range(T)]
    acc = list(cost[0])
    back = []
    for row in cost[1:]:
        nb, na = [], []
        for b in range(T):
            a = min(range(T), key=lambda a: acc[a] + D[a][b])
            nb.append(a)
            na.append(acc[a] + D[a][b] + row[b])
        back.append(nb)
        acc = na
    j = min(range(T), key=lambda j: acc[j])
    path = [j]
    for nb in reversed(back):
        j = nb[j]
        path.append(j)
    return path[::-1]


# --------------------------------------------------------------------------- MusicXML


def _notes_of_measure(meas):
    """Notes à hauteur d'une mesure, dans l'ordre d'attaque : [(clé de tri, élément)]."""
    out = []
    pos = 0
    last_on = 0
    for i, el in enumerate(meas):
        if el.tag == "backup":
            pos -= int(el.findtext("duration", "0"))
        elif el.tag == "forward":
            pos += int(el.findtext("duration", "0"))
        elif el.tag == "note":
            grace = el.find("grace") is not None
            dur = 0 if grace else int(el.findtext("duration", "0") or 0)
            on = last_on if el.find("chord") is not None else pos
            if el.find("chord") is None:
                last_on = on
                pos += dur
            p = el.find("pitch")
            if p is not None:
                out.append(((on, 0 if grace else 1, i), el))
    out.sort(key=lambda x: x[0])
    return out


def _midi(p) -> int:
    step = p.findtext("step")
    alter = int(float(p.findtext("alter", "0") or 0))
    return (int(p.findtext("octave")) + 1) * 12 + STEP_PC[step] + alter


def _staff(el) -> int:
    return int(el.findtext("staff", "1") or 1)


def _tie_stop(el) -> bool:
    return any(t.get("type") == "stop" for t in el.findall("tie"))


def _tie_start(el) -> bool:
    return any(t.get("type") == "start" for t in el.findall("tie"))


_AFTER_ACC = ("time-modification", "stem", "notehead", "notehead-text", "staff", "beam",
              "notations", "lyric", "play", "listen")


def _set_pitch(el, step, alter, octv):
    p = el.find("pitch")
    for c in list(p):
        p.remove(c)
    ET.SubElement(p, "step").text = step
    if alter:
        ET.SubElement(p, "alter").text = str(alter)
    ET.SubElement(p, "octave").text = str(octv)


def _set_accidental(el, alter: int | None):
    for a in el.findall("accidental"):
        el.remove(a)
    if alter is None:
        return
    acc = ET.Element("accidental")
    acc.text = ACC_NAME[alter]
    idx = len(el)
    for i, c in enumerate(el):
        if c.tag in _AFTER_ACC:
            idx = i
            break
    el.insert(idx, acc)


def _octave(midi, step, alter):
    return (midi - STEP_PC[step] - alter) // 12 - 1


def _measure_keys(measures_by_part):
    """Armure en vigueur à chaque mesure (première partie)."""
    out, cur = [], 0
    for m in measures_by_part[0]:
        for k in m.iter("key"):
            f = k.findtext("fifths")
            if f is not None:
                cur = int(f)
        out.append(cur)
    return out


def _rewrite_keys(measures_by_part, sigs):
    for meas_list in measures_by_part:
        for i, m in enumerate(meas_list):
            need = i == 0 or sigs[i] != sigs[i - 1]
            keys = [(a, k) for a in m.findall("attributes") for k in a.findall("key")]
            if keys:
                for a, k in keys[1:]:
                    a.remove(k)
                a, k = keys[0]
                if need:
                    for c in list(k):
                        k.remove(c)
                    ET.SubElement(k, "fifths").text = str(sigs[i])
                else:
                    a.remove(k)
            elif need:
                a = m.find("attributes")
                if a is None:
                    a = ET.Element("attributes")
                    idx = 0
                    for j, c in enumerate(m):
                        if c.tag == "print":
                            idx = j + 1
                    m.insert(idx, a)
                k = ET.Element("key")
                ET.SubElement(k, "fifths").text = str(sigs[i])
                idx = 1 if (len(a) and a[0].tag == "divisions") else 0
                a.insert(idx, k)
            for a in m.findall("attributes"):
                if len(a) == 0:
                    m.remove(a)


def respell_tree(root: ET.Element, keys: bool = True, beam: int = BEAM,
                 enharmonic: bool = True) -> dict:
    """Ré-orthographie un MusicXML (élément racine score-partwise) en place ; renvoie un résumé."""
    parts = root.findall("part")
    measures_by_part = [p.findall("measure") for p in parts]
    if not measures_by_part or not measures_by_part[0]:
        return {"skipped": "no measures"}
    nbar = max(len(ml) for ml in measures_by_part)
    # notes par mesure (toutes parties), ordre d'attaque
    bar_notes = []
    for i in range(nbar):
        ns = []
        for pi, ml in enumerate(measures_by_part):
            if i < len(ml):
                for key, el in _notes_of_measure(ml[i]):
                    ns.append((key, pi, el))
        ns.sort(key=lambda x: (x[0][0], x[0][1], _midi(x[2].find("pitch")), x[1], x[0][2]))
        bar_notes.append([(pi, el) for _, pi, el in ns])
    if not any(bar_notes):
        return {"skipped": "no notes"}
    old_names = {id(el): (el.find("pitch").findtext("step"), int(float(el.find("pitch").findtext("alter", "0") or 0)))
                 for b in bar_notes for _, el in b}
    midis = {id(el): _midi(el.find("pitch")) for b in bar_notes for _, el in b}
    stv = {id(el): (pi, _staff(el)) for b in bar_notes for pi, el in b}

    free = [[(midis[id(el)], stv[id(el)]) for _, el in b if not _tie_stop(el)] for b in bar_notes]
    an = analyse(free, beam)
    g = TONALITIES[an["global"]]
    if enharmonic:
        g = enharmonic_twin(g)
    duet_sigs = _measure_keys(measures_by_part)
    duet_sigs += [duet_sigs[-1]] * (nbar - len(duet_sigs))
    if keys:
        main = Counter(duet_sigs).most_common(1)[0][0]
        sigs = [g.k if s == main else s for s in duet_sigs]
    else:
        sigs = list(duet_sigs)

    # seconde passe, mesure par mesure (notes liées : orthographe de la note prolongée)
    pending: dict = {}           # (partie, portée, midi) -> (step, alter)
    changed = 0
    nacc_before = sum(1 for b in bar_notes for _, el in b if el.find("accidental") is not None)
    for i, b in enumerate(bar_notes):
        if not b:
            continue
        loc = near_signature(TONALITIES[an["local"][i]] if an["local"] else g, sigs[i])
        notes, fixed = [], {}
        for j, (pi, el) in enumerate(b):
            m = midis[id(el)]
            notes.append((m, stv[id(el)]))
            if _tie_stop(el) and (stv[id(el)] + (m,)) in pending:
                fixed[j] = pending[stv[id(el)] + (m,)]
        _, choice = spell_bar(notes, sigs[i], loc, beam, fixed)
        # écriture + altérations affichées (par portée, nom et octave)
        state: dict = {}
        for j, ((pi, el), (step, alter)) in enumerate(zip(b, choice)):
            m = midis[id(el)]
            octv = _octave(m, step, alter)
            if (step, alter) != old_names[id(el)]:
                changed += 1
            _set_pitch(el, step, alter, octv)
            line = stv[id(el)] + (step, octv)
            cur = state.get(line, sig_alter(step, sigs[i]))
            shown = alter != cur and j not in fixed
            _set_accidental(el, alter if shown else None)
            state[line] = alter
            if _tie_start(el):
                pending[stv[id(el)] + (m,)] = (step, alter)
            elif _tie_stop(el):
                pending.pop(stv[id(el)] + (m,), None)
    if keys:
        _rewrite_keys(measures_by_part, sigs)
    nacc_after = sum(1 for b in bar_notes for _, el in b if el.find("accidental") is not None)
    n = sum(len(b) for b in bar_notes)
    return {"global_key": repr(g), "duet_key": Counter(duet_sigs).most_common(1)[0][0],
            "key": Counter(sigs).most_common(1)[0][0], "keys_changed": sigs != duet_sigs,
            "notes": n, "respelled": changed, "accidentals": [nacc_before, nacc_after],
            "candidates": [repr(TONALITIES[j]) for j in an["candidates"]],
            "local_keys": _runs([repr(TONALITIES[j]) for j in an["local"]])}


def _runs(seq):
    out = []
    for i, x in enumerate(seq):
        if not out or out[-1][0] != x:
            out.append([x, i + 1, i + 1])
        else:
            out[-1][2] = i + 1
    return [f"{x} m.{a}-{b}" for x, a, b in out]


def respell_file(path: Path, dest: Path | None = None, keys: bool = True, beam: int = BEAM,
                 enharmonic: bool = True) -> dict:
    """Ré-orthographie le fichier MusicXML `path` (en place, ou vers `dest`)."""
    tree = ET.parse(path)
    info = respell_tree(tree.getroot(), keys=keys, beam=beam, enharmonic=enharmonic)
    from .polish import _save

    _save(tree, Path(dest or path))
    return info


def apply(path: Path, disabled=frozenset(), pse_key: bool = False) -> dict | None:
    """Étape de la chaîne (règle `spelling`) : ré-orthographie en place ; None si désactivée.
    pse_key : remplace aussi l'armure principale de DuET par l'armure globale PSE."""
    if "spelling" in disabled:
        return None
    try:
        info = respell_file(Path(path), keys=pse_key, enharmonic="enharmonic" not in disabled)
    except Exception as exc:  # noqa: BLE001 — la sortie de DuET reste valable
        return {"error": f"{type(exc).__name__}: {exc}"}
    info.pop("local_keys", None)
    info["mode"] = "notes+armure" if pse_key else "notes"
    return info
