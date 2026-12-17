"""Règles de gravure appliquées après DuET (et avant Verovio).

Deux niveaux :
1. **Réglages du moteur de gravure DuET** (`duet_engraving_config`) : seuils d'octave (8va/8vb),
   hystérésis des changements de clé, sections de tempo, densité des nuances, préférence pour
   l'écriture binaire simple plutôt que les triolets ambigus. Ces règles agissent pendant la
   mise en notation, donc sans toucher aux hauteurs ni aux attaques retenues.
2. **Retouches du MusicXML** (`polish_musicxml`) : métadonnées (titre, sous-titre, compositeur,
   arrangeur, crédits), arrondi des tempos à des valeurs de métronome usuelles et suppression des
   marques redondantes, suppression des nuances répétées, sauts de système réguliers selon la
   densité, marques de pédale retirées de l'affichage, nom de partie masqué.

Chaque règle est désactivable (`disabled={"tempo", ...}` ; CLI `--disable-rules tempo,breaks`).
"""

from __future__ import annotations

import re
import statistics
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

RULES = ("metadata", "ottava", "clefs", "tempo", "dynamics", "rhythm", "pedal", "breaks",
         # mesure et armure (score.py, meter.py, keys.py) : contrôle du niveau métrique par
         # Beat This!, modulations passagères sans changement d'armure, armure enharmonique lisible
         "meter", "modulation", "enharmonic",
         # orthographe des notes par PSE réimplémenté (spelling.py), armure de DuET gardée
         "spelling")

# Valeurs DuET par défaut entre parenthèses.
DUET_PRESETS: dict[str, dict] = {
    # 8va main droite dès que la mélodie atteint sol 6 (4 lignes supplémentaires) au moins deux
    # fois (défaut : la♯ 6, 5 lignes) ; 8vb main gauche dès 3 attaques sous sol 2 dont 2 au
    # moins au sol 1 (défaut : 6 attaques dont 4).
    "ottava": {"ottava_rh": (72, 91), "ottava_lh": (76, 91), "ottava_bassa": (43, 31, 3, 2)},
    # Changement de clé main gauche un peu plus coûteux (hystérésis) : (6.0)
    "clefs": {"clef_switch_penalty": 8.0},
    # Nouvelle marque métronomique seulement si le tempo change de 15 % pendant 8 mesures
    # (défaut : 8 % pendant 4 mesures) ; rit. seulement pour un ralenti marqué et durable.
    "tempo": {"tempo_section_bars": 8, "tempo_change": 0.15, "rit_ratio": 0.85,
              "rit_min_bars": 3},
    # Une nuance au plus par bloc de 16 mesures (défaut 8).
    "dynamics": {"dynamics_block_bars": 16},
    # Triolets / sextolets seulement s'ils expliquent nettement mieux le jeu (défaut 0.02).
    "rhythm": {"duple_bias": 0.04},
}

# Réglage d'armure « validé » des auteurs de DuET (actif par défaut depuis le 18/12/2026 après le banc E ; --no-key-authors).
DUET_KEY_AUTHORS = {"key_switch": 20.0, "key_model_cost": 0.025}

MAELZEL = (40, 42, 44, 46, 48, 50, 52, 54, 56, 58, 60, 63, 66, 69, 72, 76, 80, 84, 88, 92,
           96, 100, 104, 108, 112, 116, 120, 126, 132, 138, 144, 152, 160, 168, 176, 184,
           192, 200, 208)

FOOTER_TEXT = "Transcription automatique piano2score"
LANGS = ("fr", "en")
# Textes imprimés sur la partition, par langue (`lang`, défaut fr ; le service web transmet celle du site).
TEXTS = {
    "fr": {"footer": FOOTER_TEXT, "title": "Transcription pour piano", "performer": "Interprétation : {}",
           "toc": "Sommaire", "source": "Source : {}"},
    "en": {"footer": "Automatic transcription by piano2score", "title": "Piano transcription",
           "performer": "Performed by {}", "toc": "Contents", "source": "Source: {}"},
}


def text(lang: str, key: str) -> str:
    return TEXTS.get(lang, TEXTS["fr"])[key]


@dataclass
class Metadata:
    title: str = "Transcription pour piano"
    subtitle: str | None = None
    composer: str | None = None
    arranger: str | None = None          # affiché « Arr. … »
    performer: str | None = None         # affiché « Interprétation : … » (si pas d'arrangeur)
    source_url: str | None = None
    lang: str = "fr"                     # langue des textes imprimés (TEXTS)
    extra: dict = field(default_factory=dict)

    def left_credit(self) -> str | None:
        if self.arranger:
            return f"Arr. {self.arranger}"
        if self.performer:
            return text(self.lang, "performer").format(self.performer)
        return None


def duet_engraving_config(disabled: set[str] | frozenset = frozenset()) -> dict:
    cfg: dict = {}
    for rule, values in DUET_PRESETS.items():
        if rule not in disabled:
            cfg.update({k: (list(v) if isinstance(v, tuple) else v) for k, v in values.items()})
    return cfg


def round_tempo(bpm: float) -> int:
    return min(MAELZEL, key=lambda v: abs(v - bpm))


# --------------------------------------------------------------------------- utilitaires XML
def _load(path: Path) -> ET.ElementTree:
    return ET.parse(str(path))


def _save(tree: ET.ElementTree, path: Path) -> None:
    body = ET.tostring(tree.getroot(), encoding="unicode")
    path.write_text(
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
        '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" '
        '"http://www.musicxml.org/dtds/partwise.dtd">\n' + body + "\n", encoding="utf-8")


def _sub(parent: ET.Element, tag: str, text: str | None = None, **attrs) -> ET.Element:
    el = ET.SubElement(parent, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()})
    if text is not None:
        el.text = text
    return el


# ----------------------------------------------------------------------------- règles
def apply_metadata(root: ET.Element, meta: Metadata) -> None:
    for tag in ("work", "movement-number", "movement-title", "identification", "credit"):
        for el in root.findall(tag):
            root.remove(el)
    head: list[ET.Element] = []
    work = ET.Element("work")
    _sub(work, "work-title", meta.title)
    head.append(work)
    if meta.subtitle:
        mt = ET.Element("movement-title")
        mt.text = meta.subtitle
        head.append(mt)
    ident = ET.Element("identification")
    if meta.composer:
        _sub(ident, "creator", meta.composer, type="composer")
    if meta.arranger:
        _sub(ident, "creator", meta.arranger, type="arranger")
    if meta.performer:
        _sub(ident, "creator", meta.performer, type="performer")
    enc = _sub(ident, "encoding")
    _sub(enc, "software", "piano2score (Transkun V2 + DuET, Verovio)")
    if meta.source_url:
        misc = _sub(ident, "miscellaneous")
        _sub(misc, "miscellaneous-field", meta.source_url, name="source")
    head.append(ident)

    def credit(kind: str, text: str, justify: str, valign: str, size: int) -> ET.Element:
        c = ET.Element("credit", page="1")
        _sub(c, "credit-type", kind)
        _sub(c, "credit-words", text, justify=justify, valign=valign, font_size=size)
        return c

    head.append(credit("title", meta.title, "center", "top", 22))
    if meta.subtitle:
        head.append(credit("subtitle", meta.subtitle, "center", "top", 13))
    if meta.composer:
        head.append(credit("composer", meta.composer, "right", "bottom", 11))
    left = meta.left_credit()
    if left:
        head.append(credit("arranger", left, "left", "bottom", 10))
    # insertion avant <defaults>/<part-list>
    idx = 0
    for i, el in enumerate(list(root)):
        if el.tag in ("defaults", "part-list"):
            idx = i
            break
    for k, el in enumerate(head):
        root.insert(idx + k, el)
    for pn in root.iter("part-name"):
        pn.set("print-object", "no")


def _iter_directions(root):
    for part in root.findall("part"):
        for mi, meas in enumerate(part.findall("measure")):
            for el in list(meas):
                if el.tag == "direction":
                    yield mi, meas, el


def apply_tempo(root: ET.Element) -> dict:
    """Arrondit les marques métronomiques et retire celles qui répètent la précédente."""
    last = None
    kept = removed = 0
    for _, meas, d in _iter_directions(root):
        for dt in d.findall("direction-type"):
            met = dt.find("metronome")
            if met is None or met.find("per-minute") is None:
                continue
            pm = met.find("per-minute")
            try:
                bpm = round_tempo(float(pm.text))
            except (TypeError, ValueError):
                continue
            if bpm == last:
                d.remove(dt)
                removed += 1
            else:
                pm.text = str(bpm)
                last = bpm
                kept += 1
        if d.find("direction-type") is None:
            # garder l'information de lecture (sound tempo) sans marque visible
            snd = d.find("sound")
            pos = list(meas).index(d)
            meas.remove(d)
            if snd is not None:
                meas.insert(pos, snd)
    return {"tempo_marks": kept, "tempo_marks_removed": removed}


def apply_dynamics(root: ET.Element) -> dict:
    """Supprime une nuance identique à la précédente (redondante pour le lecteur)."""
    last = None
    removed = 0
    for _, meas, d in _iter_directions(root):
        for dt in d.findall("direction-type"):
            dyn = dt.find("dynamics")
            if dyn is None or not len(dyn):
                continue
            val = dyn[0].tag
            if val == last:
                d.remove(dt)
                removed += 1
            last = val
        if d.find("direction-type") is None:
            meas.remove(d)
    return {"dynamics_removed": removed}


def apply_pedal(root: ET.Element) -> dict:
    """Retire les marques de pédale de l'affichage (la pédale reste dans les MIDI).

    DuET écrit la pédale jouée (une « change » presque à chaque demi-mesure) ; Verovio ne
    sait pas dessiner ces changements (seul le 1er crochet apparaît, les autres sont ignorés
    avec un avertissement) et, même bien dessinée, cette pédale mesurée encombre la page.
    """
    removed = 0
    for _, meas, d in list(_iter_directions(root)):
        for dt in d.findall("direction-type"):
            if dt.find("pedal") is not None:
                d.remove(dt)
                removed += 1
        if d.find("direction-type") is None:
            snd = d.find("sound")
            pos = list(meas).index(d)
            meas.remove(d)
            if snd is not None and snd.attrib.keys() - {"damper-pedal", "sostenuto-pedal", "soft-pedal"}:
                meas.insert(pos, snd)
    return {"pedal_marks_removed": removed}


def measure_weights(root: ET.Element) -> list[int]:
    """Densité par mesure : nombre d'instants d'attaque distincts (deux portées confondues)."""
    weights = []
    part = root.find("part")
    divisions = 1
    for meas in part.findall("measure"):
        t = Fraction(0)
        onsets, last = set(), Fraction(0)
        acc = 0
        for el in meas:
            if el.tag == "attributes" and el.findtext("divisions"):
                divisions = int(el.findtext("divisions"))
            elif el.tag == "backup":
                t -= Fraction(int(el.findtext("duration")), divisions)
            elif el.tag == "forward":
                t += Fraction(int(el.findtext("duration")), divisions)
            elif el.tag == "note":
                if el.find("grace") is not None:
                    acc += 1
                    continue
                dur = Fraction(int(el.findtext("duration") or 0), divisions)
                if el.find("chord") is not None:
                    continue
                if el.find("rest") is None:
                    onsets.add(t)
                    acc += el.findtext("type") in ("16th", "32nd", "64th")
                t += dur
                last = dur
        weights.append(len(onsets) + acc // 2 + 2)
    return weights


def system_plan(weights: list[int], budget: int = 50, min_m: int = 2, max_m: int = 6) -> list[int]:
    """Indices des mesures qui commencent un système.

    Nombre de mesures par système fixe pour la pièce (choisi d'après la densité médiane),
    réduit localement si un système dépasse nettement le budget de densité.
    """
    if not weights:
        return []
    med = statistics.median(weights)
    n = max(min_m, min(max_m, round(budget / max(med, 1))))
    starts, i = [], 0
    while i < len(weights):
        starts.append(i)
        k = n
        while k > min_m and sum(weights[i:i + k]) > 1.45 * budget:
            k -= 1
        i += k
    # éviter un dernier système d'une seule mesure : le fusionner avec le précédent
    if len(starts) >= 2 and len(weights) - starts[-1] == 1 and \
            sum(weights[starts[-2]:]) <= 1.6 * budget:
        starts.pop()
    return starts


def apply_breaks(root: ET.Element) -> dict:
    weights = measure_weights(root)
    starts = system_plan(weights)
    for part in root.findall("part"):
        measures = part.findall("measure")
        for m in measures:
            for pr in m.findall("print"):
                m.remove(pr)
        for i in starts[1:]:
            pr = ET.Element("print", {"new-system": "yes"})
            measures[i].insert(0, pr)
    per = [b - a for a, b in zip(starts, starts[1:] + [len(weights)])]
    return {"systems": len(starts), "measures_per_system": per[:1] and max(set(per), key=per.count),
            "median_density": statistics.median(weights) if weights else 0}


def polish_musicxml(path: Path, meta: Metadata, disabled: set[str] | frozenset = frozenset()) -> dict:
    """Applique les retouches XML ; renvoie un résumé par règle."""
    tree = _load(path)
    root = tree.getroot()
    report: dict = {}
    if "metadata" not in disabled:
        apply_metadata(root, meta)
        report["metadata"] = True
    if "tempo" not in disabled:
        report["tempo"] = apply_tempo(root)
    if "dynamics" not in disabled:
        report["dynamics"] = apply_dynamics(root)
    if "pedal" not in disabled:
        report["pedal"] = apply_pedal(root)
    if "breaks" not in disabled:
        report["breaks"] = apply_breaks(root)
    _save(tree, path)
    return report


# ----------------------------------------------------------------------- titres
_HASH = re.compile(r"^[0-9a-f]{6,}$", re.I)
_NOISE = {"videoplayback", "audio", "video", "output", "download", "file", "track", "untitled"}


def clean_filename_title(stem: str) -> str | None:
    """« 5c1da539-videoplayback » -> None ; « chopin_op28_4 » -> « Chopin op28 4 »."""
    words = [w for w in re.split(r"[\s_\-.]+", stem) if w]
    words = [w for w in words
             if not (_HASH.match(w) and any(c.isdigit() for c in w)) and w.lower() not in _NOISE]
    if not words:
        return None
    t = " ".join(words)
    return t[0].upper() + t[1:]


# ----------------------------------------------------------------- partition combinée
def merge_chapters(xml_paths: list[Path], titles: list[str], dest: Path, meta: Metadata) -> None:
    """Concatène les MusicXML des chapitres en un seul (export MuseScore / banc d'essai).

    Chaque chapitre commence sur une nouvelle page, avec son titre en tête (texte en gras) ;
    ses propres armure, chiffrage, clés et tempo sont déjà dans sa 1re mesure.
    Les mesures sont renumérotées de façon continue.
    """
    base = _load(xml_paths[0])
    root = base.getroot()
    apply_metadata(root, meta)
    part = root.find("part")
    for m in list(part):
        part.remove(m)
    number = 0
    for ci, (p, title) in enumerate(zip(xml_paths, titles)):
        src_part = _load(p).getroot().find("part")
        for mi, meas in enumerate(src_part.findall("measure")):
            if meas.get("implicit") == "yes" and mi == 0:
                meas.set("number", "0" if ci == 0 else f"{number}a")
            else:
                number += 1
                meas.set("number", str(number))
                meas.attrib.pop("implicit", None)
            if mi == 0:
                for pr in meas.findall("print"):
                    meas.remove(pr)
                if ci > 0:
                    meas.insert(0, ET.Element("print", {"new-page": "yes"}))
                d = ET.Element("direction", {"placement": "above"})
                dt = _sub(d, "direction-type")
                _sub(dt, "words", f"{ci + 1}. {title}", font_weight="bold", font_size="14")
                _sub(d, "staff", "1")
                idx = 1 if ci > 0 else 0
                # après <print> et <attributes>
                kids = list(meas)
                while idx < len(kids) and kids[idx].tag in ("print", "attributes"):
                    idx += 1
                meas.insert(idx, d)
            part.append(meas)
    _save(base, dest)
