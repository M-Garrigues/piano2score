"""Chapitrage : lecture des chapitres, recalage des coupes, découpage du MIDI de jeu.

Format du fichier `--chapters` (une ligne par chapitre, lignes vides et « # » ignorées) :

    0:00 Leaving Earth (ME3) - Clint Mansell
    1:24 Reflections (ME2) - Jack Wall
    1:02:03 Titre sans compositeur

Le compositeur est ce qui suit le dernier « - » (tiret entouré d'espaces), s'il y en a un.
Les mêmes lignes dans une description YouTube sont reconnues (`parse_text`).

Recalage : chaque instant annoncé (sauf le premier) est déplacé, dans une fenêtre de ±2 s, vers
l'attaque qui suit le plus long creux d'attaques avec le moins de notes encore tenues. La coupe
se place juste avant cette attaque ; les notes tenues à travers la coupe restent entières dans le
chapitre précédent (aucune note n'est coupée). Une coupe douteuse (creux < 0,25 s ou plus de
2 notes tenues sans creux d'au moins 1 s) est signalée dans review.json.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from pathlib import Path

_LINE = re.compile(r"^\s*[\[(]?((?:\d+:)?\d{1,2}:\d{2})[\])]?\s*[-–—:|]?\s*(.+?)\s*$")


@dataclass
class Chapter:
    start: float              # instant annoncé (s)
    title: str
    composer: str | None = None
    cut: float | None = None  # instant de coupe recalé (s)
    end: float | None = None
    snap: dict | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def _seconds(ts: str) -> float:
    parts = [int(p) for p in ts.split(":")]
    s = 0
    for p in parts:
        s = s * 60 + p
    return float(s)


def fmt_time(t: float) -> str:
    t = int(round(t))
    return f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


def parse_text(text: str) -> list[Chapter]:
    out = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = _LINE.match(line)
        if not m:
            continue
        rest = m.group(2)
        composer = None
        if " - " in rest:
            rest, composer = rest.rsplit(" - ", 1)
        out.append(Chapter(start=_seconds(m.group(1)), title=rest.strip(),
                           composer=(composer or "").strip() or None))
    out.sort(key=lambda c: c.start)
    # un chapitrage YouTube commence à 0:00 et compte au moins 2 entrées
    return out if len(out) >= 2 else []


def parse_file(path: str | Path) -> list[Chapter]:
    chs = parse_text(Path(path).read_text(encoding="utf-8"))
    if not chs:
        raise ValueError(f"Aucun chapitre lisible dans {path} (format : « m:ss Titre - Compositeur »)")
    return chs


def from_ytdlp(info: dict | None) -> list[Chapter]:
    """Chapitres fournis par yt-dlp (`chapters`), sinon lus dans la description."""
    if not info:
        return []
    chs = info.get("chapters") or []
    if chs:
        out = []
        for c in chs:
            title, composer = c.get("title", ""), None
            if " - " in title:
                title, composer = title.rsplit(" - ", 1)
            out.append(Chapter(start=float(c.get("start_time", 0)), title=title.strip(),
                               composer=composer))
        return out if len(out) >= 2 else []
    return parse_text(info.get("description") or "")


# ------------------------------------------------------------------------- recalage
def _notes(pm):
    return sorted((n for i in pm.instruments if not i.is_drum for n in i.notes),
                  key=lambda n: (n.start, n.pitch))


def snap_cuts(chapters: list[Chapter], pm, window: float = 2.0) -> list[dict]:
    """Fixe Chapter.cut / Chapter.end ; renvoie les éléments de relecture pour les coupes douteuses."""
    notes = _notes(pm)
    onsets = sorted({round(n.start, 4) for n in notes})
    end_time = pm.get_end_time()
    review = []
    for i, ch in enumerate(chapters):
        if i == 0:
            ch.cut = 0.0
            ch.snap = {"announced": ch.start, "cut": 0.0}
            continue
        t = ch.start
        cands = [o for o in onsets if t - window <= o <= t + window]
        best = None
        for o in cands:
            j = onsets.index(o)
            gap = o - onsets[j - 1] if j > 0 else o
            cut = max(o - 0.05, onsets[j - 1] + 1e-3 if j > 0 else 0.0)
            held = sum(1 for n in notes if n.start < cut < n.end - 0.05)
            score = min(gap, 3.0) - 0.35 * held - 0.25 * abs(o - t)
            if best is None or score > best[0]:
                best = (score, cut, gap, held, o)
        if best is None:
            ch.cut = t
            ch.snap = {"announced": t, "cut": t, "gap": None, "held": None, "shift": 0.0}
            review.append({"id": f"chapter-cut:{i + 1}", "kind": "chapter-cut", "priority": "medium",
                           "chapter": i + 1, "question": f"Aucune attaque à ±{window:.0f} s de "
                           f"{fmt_time(t)} : coupe laissée à l'instant annoncé."})
            continue
        _, cut, gap, held, o = best
        ch.cut = round(cut, 3)
        ch.snap = {"announced": t, "cut": ch.cut, "first_onset": o, "gap": round(gap, 3),
                   "held": held, "shift": round(ch.cut - t, 3)}
        if gap < 0.25 or (held > 2 and gap < 1.0):
            review.append({
                "id": f"chapter-cut:{i + 1}", "kind": "chapter-cut", "priority": "high",
                "chapter": i + 1, "bars": "1",
                "question": (f"Début de « {ch.title} » recalé de {fmt_time(t)} à {ch.cut:.2f} s "
                             f"mais le passage est continu (creux de {gap:.2f} s, {held} note(s) "
                             "tenue(s)) : vérifier la frontière entre les deux morceaux."),
            })
    for i, ch in enumerate(chapters):
        ch.end = chapters[i + 1].cut if i + 1 < len(chapters) else end_time
    return review


def split_midi(pm, chapters: list[Chapter], out_dir: Path, names: list[str]) -> list[Path]:
    """Écrit un MIDI de jeu par chapitre (temps ramenés à 0), pédale comprise."""
    import pretty_midi

    out_dir.mkdir(parents=True, exist_ok=True)
    notes = _notes(pm)
    ccs = sorted((c for i in pm.instruments for c in i.control_changes), key=lambda c: c.time)
    paths = []
    for ch, name in zip(chapters, names):
        a, b = ch.cut, ch.end
        sub = pretty_midi.PrettyMIDI(resolution=pm.resolution, initial_tempo=120.0)
        inst = pretty_midi.Instrument(program=0, name="Piano")
        for n in notes:
            if a <= n.start < b:
                inst.notes.append(pretty_midi.Note(n.velocity, n.pitch, n.start - a, n.end - a))
        # état des contrôleurs (pédale) au moment de la coupe, puis événements du chapitre
        state = {}
        for c in ccs:
            if c.time < a:
                state[c.number] = c.value
        for num, val in state.items():
            inst.control_changes.append(pretty_midi.ControlChange(num, val, 0.0))
        for c in ccs:
            if a <= c.time < b:
                inst.control_changes.append(pretty_midi.ControlChange(c.number, c.value, c.time - a))
        sub.instruments.append(inst)
        p = out_dir / f"{name}.performance.mid"
        sub.write(str(p))
        paths.append(p)
    return paths


def slug(text: str, maxlen: int = 40) -> str:
    import unicodedata

    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    t = re.sub(r"[^A-Za-z0-9]+", "-", t).strip("-").lower()
    return t[:maxlen].strip("-") or "chapitre"
