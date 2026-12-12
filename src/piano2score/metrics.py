"""Indicateurs de lisibilité d'un MusicXML (pour comparer avant / après les règles de gravure).

Compte : mesures, notes, lignes supplémentaires (max et nb de notes à >= 4 lignes),
marques de tempo, nuances, liaisons de prolongation (dont celles internes à un temps),
n-olets, changements de clé, lignes d'octave, notes très brèves (<= triple croche).

Usage : python -m piano2score.metrics fichier.musicxml [autre.musicxml ...]
"""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path

_STEPS = "CDEFGAB"
# position diatonique (C0 = 0) des lignes extrêmes de chaque clé
_CLEF_RANGE = {
    ("G", 2): (2 + 7 * 4, 3 + 7 * 5),   # E4 .. F5
    ("F", 4): (4 + 7 * 2, 5 + 7 * 3),   # G2 .. A3
    ("C", 3): (3 + 7 * 3, 4 + 7 * 4),   # F3 .. G4
}


def _diatonic(pitch: ET.Element) -> int:
    return _STEPS.index(pitch.findtext("step")) + 7 * int(pitch.findtext("octave"))


def _ledgers(pos: int, clef: tuple[str, int]) -> int:
    lo, hi = _CLEF_RANGE.get(clef, _CLEF_RANGE[("G", 2)])
    if pos > hi:
        return (pos - hi) // 2
    if pos < lo:
        return (lo - pos) // 2
    return 0


def analyze(path: str | Path) -> dict:
    root = ET.parse(str(path)).getroot()
    m = dict(measures=0, notes=0, max_ledgers=0, notes_4plus_ledgers=0, tempo_marks=0,
             dynamics=0, ties=0, ties_within_beat=0, tuplets=0, clef_changes=0,
             ottava_lines=0, very_short_notes=0, words=0)
    for part in root.findall("part"):
        clef: dict[str, tuple[str, int]] = {"1": ("G", 2), "2": ("F", 4)}
        shift: dict[str, int] = {}            # staff -> décalage diatonique d'affichage
        shift_num: dict[str, str] = {}        # numéro de ligne d'octave -> staff
        divisions = 1
        beat = Fraction(1)                    # en noires
        first_clefs = True
        for meas in part.findall("measure"):
            m["measures"] += 1
            t = Fraction(0)
            last_dur = Fraction(0)
            for el in meas:
                tag = el.tag
                if tag == "attributes":
                    if el.findtext("divisions"):
                        divisions = int(el.findtext("divisions"))
                    tm = el.find("time")
                    if tm is not None and tm.findtext("beat-type"):
                        bt, bs = int(tm.findtext("beat-type")), int(tm.findtext("beats"))
                        beat = Fraction(3, 2) if (bt == 8 and bs % 3 == 0 and bs > 3) else Fraction(4, bt)
                    for c in el.findall("clef"):
                        st = c.get("number", "1")
                        new = (c.findtext("sign"), int(c.findtext("line") or 2))
                        if not first_clefs and new != clef.get(st):
                            m["clef_changes"] += 1
                        clef[st] = new
                    first_clefs = False
                elif tag == "direction":
                    st = el.findtext("staff") or "1"
                    for dt in el.findall("direction-type"):
                        if dt.find("metronome") is not None:
                            m["tempo_marks"] += 1
                        if dt.find("dynamics") is not None:
                            m["dynamics"] += 1
                        if dt.find("words") is not None:
                            m["words"] += 1
                        os_ = dt.find("octave-shift")
                        if os_ is not None:
                            num = os_.get("number", "1")
                            typ = os_.get("type")
                            if typ in ("up", "down"):
                                m["ottava_lines"] += 1
                                size = int(os_.get("size", "8"))
                                steps = 7 if size == 8 else 14
                                shift[st] = steps if typ == "up" else -steps
                                shift_num[num] = st
                            elif typ == "stop":
                                shift.pop(shift_num.pop(num, st), None)
                elif tag == "backup":
                    t -= Fraction(int(el.findtext("duration")), divisions)
                elif tag == "forward":
                    t += Fraction(int(el.findtext("duration")), divisions)
                elif tag == "note":
                    grace = el.find("grace") is not None
                    chord = el.find("chord") is not None
                    dur = Fraction(int(el.findtext("duration") or 0), divisions)
                    if chord:
                        start = t - last_dur
                    else:
                        start = t
                    if el.find("rest") is None and el.find("pitch") is not None:
                        m["notes"] += 1
                        st = el.findtext("staff") or "1"
                        pos = _diatonic(el.find("pitch")) + shift.get(st, 0)
                        lg = _ledgers(pos, clef.get(st, ("G", 2)))
                        m["max_ledgers"] = max(m["max_ledgers"], lg)
                        m["notes_4plus_ledgers"] += lg >= 4
                        if not grace and el.findtext("type") in ("32nd", "64th", "128th"):
                            m["very_short_notes"] += 1
                        for tie in el.findall("tie"):
                            if tie.get("type") == "start":
                                m["ties"] += 1
                                # liaison dont la note de départ ne finit pas sur un temps
                                # et ne franchit pas de temps : écriture inutilement morcelée
                                end = start + dur
                                if end % beat != 0 and (start // beat) == (end // beat):
                                    m["ties_within_beat"] += 1
                    for tp in el.findall("notations/tuplet"):
                        if tp.get("type") == "start":
                            m["tuplets"] += 1
                    if not chord and not grace:
                        t += dur
                        last_dur = dur
    return m


def main(argv=None) -> int:
    paths = (argv if argv is not None else sys.argv[1:])
    out = {p: analyze(p) for p in paths}
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
