"""Rendu audio minimal d'un MIDI avec un instrument SFZ échantillonné (banc C).

Sert à produire un « autre piano » avec vérité exacte : le MIDI de référence est joué par des
échantillons d'un vrai piano (par défaut le piano droit Kawai « Upright Piano KW » de FreePats,
CC0), puis comparé à la transcription. Gère le sous-ensemble SFZ utilisé par ces banques :
<global>/<group>/<region>, lokey/hikey/lovel/hivel, pitch_keycenter, sample, loop_start/loop_end
(loop_continuous), ampeg_release, volume. Pédale de sustain (CC64) appliquée aux durées ; une
note refrappée coupe la précédente de même hauteur. Pas de résonance par sympathie ni de bruit
de mécanique : c'est un piano échantillonné, pas une modélisation physique (limite documentée).
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 44100


def parse_sfz(path: Path) -> list[dict]:
    txt = re.sub(r"//[^\n]*", "", Path(path).read_text(errors="replace"))
    regions, glob, group, cur = [], {}, {}, None
    for tok in re.split(r"(<\w+>)", txt):
        tok = tok.strip()
        if not tok:
            continue
        if tok.startswith("<"):
            if cur is not None:
                regions.append(cur)
            cur = None
            if tok == "<global>":
                glob, group = {}, {}
                target = glob
            elif tok in ("<group>", "<master>"):
                group = {}
                target = group
            elif tok == "<region>":
                cur = {**glob, **group}
                target = cur
            else:
                target = {}
            continue
        # « clé=valeur » ; la valeur de sample peut contenir des espaces
        for m in re.finditer(r"(\w+)=(.*?)(?=\s+\w+=|$)", tok, flags=re.S):
            target[m.group(1)] = m.group(2).strip()
    if cur is not None:
        regions.append(cur)
    out = []
    for r in regions:
        if "sample" not in r:
            continue
        key = r.get("key")
        out.append({
            "lokey": int(r.get("lokey", key or 0)), "hikey": int(r.get("hikey", key or 127)),
            "lovel": int(r.get("lovel", 1)), "hivel": int(r.get("hivel", 127)),
            "center": int(r.get("pitch_keycenter", key or 60)),
            "sample": str((Path(path).parent / r["sample"].replace("\\", "/")).resolve()),
            "loop_start": int(r["loop_start"]) if "loop_start" in r else None,
            "loop_end": int(r["loop_end"]) if "loop_end" in r else None,
            "release": float(r.get("ampeg_release", 0.3)),
            "volume_db": float(r.get("volume", 0.0)),
            "tune_c": float(r.get("tune", 0.0)),
        })
    return out


@lru_cache(maxsize=256)
def _load(sample: str) -> np.ndarray:
    x, sr = sf.read(sample, dtype="float32", always_2d=True)
    x = x.mean(axis=1)
    if sr != SR:
        import soxr
        x = soxr.resample(x, sr, SR).astype(np.float32)
    return x


def _pick(regions, pitch, vel):
    cands = [r for r in regions if r["lokey"] <= pitch <= r["hikey"] and r["lovel"] <= vel <= r["hivel"]]
    if not cands:  # hors tessiture : région la plus proche
        cands = sorted(regions, key=lambda r: min(abs(pitch - r["lokey"]), abs(pitch - r["hikey"])))[:1]
    return cands[0]


def sounding_notes(midi_path) -> list[tuple[float, float, int, int]]:
    """(début, fin sonore, hauteur, vélocité), pédale de sustain appliquée."""
    import pretty_midi
    pm = pretty_midi.PrettyMIDI(str(midi_path))
    out = []
    for inst in pm.instruments:
        if inst.is_drum:
            continue
        notes = sorted(inst.notes, key=lambda n: n.start)
        ped = sorted((c.time, c.value >= 64) for c in inst.control_changes if c.number == 64)
        downs, cur = [], None
        for t, on in ped:
            if on and cur is None:
                cur = t
            elif not on and cur is not None:
                downs.append((cur, t)); cur = None
        if cur is not None:
            downs.append((cur, max([n.end for n in notes] + [cur]) + 0.5))
        ends = []
        for n in notes:
            e = n.end
            for a, b in downs:
                if a <= n.end < b:
                    e = max(e, b); break
            ends.append(e)
        last = {}
        for i, n in enumerate(notes):
            j = last.get(n.pitch)
            if j is not None and ends[j] > n.start:
                ends[j] = max(n.start, notes[j].start + 0.02)
            last[n.pitch] = i
        out += [(n.start, e, n.pitch, n.velocity) for n, e in zip(notes, ends)]
    return out


def render(midi_path, sfz_path, duration: float | None = None, gain_curve: float = 2.0) -> np.ndarray:
    """Rendu mono 44,1 kHz, crête normalisée à −1 dBFS."""
    regions = parse_sfz(Path(sfz_path))
    notes = sounding_notes(midi_path)
    end = max([e for _, e, _, _ in notes] + [0.0]) + 1.5
    total = int(SR * (duration if duration else end))
    y = np.zeros(total + SR, dtype=np.float64)
    for (s, e, p, v) in notes:
        r = _pick(regions, p, v)
        smp = _load(r["sample"])
        ratio = 2.0 ** ((p - r["center"]) / 12.0 + r["tune_c"] / 1200.0)
        rel = r["release"]
        n_out = int(SR * (e - s + rel))
        if n_out <= 0:
            continue
        pos = np.arange(n_out, dtype=np.float64) * ratio
        if pos[-1] >= len(smp) - 1:
            ls, le = r["loop_start"], r["loop_end"]
            if ls is not None and le is not None and le > ls + 100:
                over = pos >= ls
                pos[over] = ls + np.mod(pos[over] - ls, le - ls)
            else:
                pos = np.minimum(pos, len(smp) - 2)
        seg = np.interp(pos, np.arange(len(smp)), smp)
        env = np.ones(n_out)
        k0 = int(SR * (e - s))
        if k0 < n_out:
            t = np.arange(n_out - k0) / SR
            env[k0:] = np.exp(-t * 6.9 / max(rel, 1e-3))  # −60 dB au bout de « release »
        g = (max(v, 1) / 127.0) ** gain_curve * 10 ** (r["volume_db"] / 20)
        i0 = int(SR * s)
        i1 = min(i0 + n_out, len(y))
        y[i0:i1] += g * (seg * env)[: i1 - i0]
    y = y[:total]
    peak = float(np.max(np.abs(y))) or 1.0
    return (y / peak * 10 ** (-1 / 20)).astype(np.float32)


if __name__ == "__main__":
    import sys
    a = sys.argv[1:]
    sf.write(a[2], render(a[0], a[1]), SR)
