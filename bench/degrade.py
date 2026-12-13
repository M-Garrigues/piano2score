"""Dégradations audio réalistes et reproductibles du banc C1.

Chaque condition est une liste d'opérations appliquées dans l'ordre à l'audio propre (mono 44,1 kHz).
Tout est déterministe : graines fixes (dérivées du nom de la condition et de l'extrait), codecs
ffmpeg (version consignée dans le manifeste), réponses impulsionnelles synthétiques générées par
graine. Les opérations qui changent l'échelle de temps (désaccord par variation de vitesse)
renvoient le facteur à appliquer au MIDI de référence (vérité exacte conservée).

Conditions (nom -> description) : voir CONDITIONS ; `describe()` les résume pour le rapport.
"""
from __future__ import annotations

import hashlib
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

SR = 44100

# ---------------------------------------------------------------------------- conditions
# type, niveau, opérations ; « upright » est un rendu du MIDI de référence (pas une transformation).
CONDITIONS: dict[str, dict] = {
    "clean":         {"type": "propre", "level": 0, "ops": []},
    "codec_yt128":   {"type": "codec", "level": 1,
                      "desc": "Opus 128 kb/s (48 kHz) puis AAC 128 kb/s : flux YouTube courant réencodé",
                      "ops": [("opus", 128), ("aac", 128)]},
    "codec_opus48":  {"type": "codec", "level": 2,
                      "desc": "Opus 48 kb/s : flux YouTube bas débit (itag 249)",
                      "ops": [("opus", 48)]},
    "codec_aac32":   {"type": "codec", "level": 3,
                      "desc": "AAC 32 kb/s (encodeur natif ffmpeg) : très bas débit, cas extrême",
                      "ops": [("aac", 32)]},
    "reverb_room":   {"type": "réverbération", "level": 1,
                      "desc": "salon : RT60 0,6 s, champ direct/réverbéré +4 dB (RI synthétique)",
                      "ops": [("reverb", 0.6, 4.0)]},
    "reverb_hall":   {"type": "réverbération", "level": 2,
                      "desc": "grande salle, micro lointain : RT60 2,2 s, direct/réverbéré −4 dB",
                      "ops": [("reverb", 2.2, -4.0)]},
    "phone_light":   {"type": "téléphone", "level": 1,
                      "desc": "micro de smartphone : passe-haut 120 Hz, passe-bas 8 kHz, compression 3:1, "
                              "bruit rose RSB 30 dB, saturation douce, AAC 96 kb/s",
                      "ops": [("phone", 120, 8000, 30.0, 3.0, 1.5), ("aac", 96)]},
    "phone_heavy":   {"type": "téléphone", "level": 2,
                      "desc": "appel / mémo vocal médiocre : bande 300–3400 Hz, compression 6:1, bruit rose "
                              "+ ronflette 50 Hz RSB 15 dB, saturation forte avec écrêtage, AAC 32 kb/s",
                      "ops": [("phone", 300, 3400, 15.0, 6.0, 4.0), ("aac", 32)]},
    "detune_m25":    {"type": "désaccord", "level": 1,
                      "desc": "piano accordé 25 cents trop bas (variation de vitesse, MIDI de référence recalé)",
                      "ops": [("detune", -25)]},
    "detune_p30":    {"type": "désaccord", "level": 2,
                      "desc": "piano accordé 30 cents trop haut (variation de vitesse, MIDI recalé)",
                      "ops": [("detune", 30)]},
    "upright":       {"type": "timbre", "level": 1,
                      "desc": "MIDI de référence joué par les échantillons d'un piano droit Kawai enregistré "
                              "dans un salon (FreePats Upright Piano KW, CC0) : autre instrument, autre pièce",
                      "ops": [("upright",)]},
    "combo_phone_yt": {"type": "combiné", "level": 3,
                       "desc": "vidéo de smartphone mise sur YouTube : salon (RT60 0,6 s) + désaccord +20 cents "
                               "+ micro de smartphone léger + Opus/AAC 128",
                       "ops": [("reverb", 0.6, 4.0), ("detune", 20), ("phone", 120, 8000, 30.0, 3.0, 1.5),
                               ("aac", 96), ("opus", 128), ("aac", 128)]},
}


def seed_for(*parts: str) -> int:
    return int(hashlib.sha256("|".join(parts).encode()).hexdigest()[:8], 16)


def describe() -> list[dict]:
    return [{"condition": k, "type": v["type"], "level": v["level"], "description": v.get("desc", "audio d'origine")}
            for k, v in CONDITIONS.items()]


def ffmpeg_version() -> str:
    try:
        out = subprocess.run(["ffmpeg", "-hide_banner", "-version"], capture_output=True, text=True).stdout
        return out.splitlines()[0]
    except Exception:  # noqa: BLE001
        return "?"


# ---------------------------------------------------------------------------- opérations
def _codec(x: np.ndarray, codec: str, kbps: int) -> np.ndarray:
    with tempfile.TemporaryDirectory() as td:
        src, enc, dec = Path(td) / "in.wav", Path(td) / ("enc.ogg" if codec == "opus" else "enc.m4a"), Path(td) / "out.wav"
        sf.write(src, x, SR, subtype="PCM_16")
        if codec == "opus":
            cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ar", "48000", "-c:a", "libopus",
                   "-b:a", f"{kbps}k", "-vbr", "on", "-compression_level", "10", str(enc)]
        else:
            cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-c:a", "aac", "-b:a", f"{kbps}k", str(enc)]
        subprocess.run(cmd, check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(enc), "-ac", "1", "-ar", str(SR),
                        "-c:a", "pcm_f32le", str(dec)], check=True)
        y, _ = sf.read(dec, dtype="float32")
    return _realign(x, y)


def _realign(ref: np.ndarray, y: np.ndarray, max_lag: int = 4096) -> np.ndarray:
    """Compense le délai éventuel du codec (corrélation d'enveloppes) et remet la longueur d'origine."""
    n = min(len(ref), len(y), SR * 20)
    a = np.abs(ref[:n]) - np.abs(ref[:n]).mean()
    b = np.abs(y[:n]) - np.abs(y[:n]).mean()
    c = signal.correlate(b, a, mode="full", method="fft")
    mid = n - 1
    lag = int(np.argmax(c[mid - max_lag: mid + max_lag + 1])) - max_lag
    if lag > 0:
        y = y[lag:]
    elif lag < 0:
        y = np.concatenate([np.zeros(-lag, dtype=y.dtype), y])
    if len(y) < len(ref):
        y = np.concatenate([y, np.zeros(len(ref) - len(y), dtype=y.dtype)])
    return y[: len(ref)]


def synthetic_ir(rt60: float, drr_db: float, seed: int) -> np.ndarray:
    """RI synthétique : impulsion directe + réflexions précoces éparses + queue de bruit gaussien à
    décroissance exponentielle, amortie plus vite dans les aigus (2 bandes, coupure 2 kHz)."""
    rng = np.random.default_rng(seed)
    n = int(SR * rt60 * 1.3) + 1
    t = np.arange(n) / SR
    tail_lo = rng.standard_normal(n) * np.exp(-6.9 * t / rt60)
    tail_hi = rng.standard_normal(n) * np.exp(-6.9 * t / (0.55 * rt60))
    b_lo, a_lo = signal.butter(2, 2000, "low", fs=SR)
    b_hi, a_hi = signal.butter(2, 2000, "high", fs=SR)
    tail = signal.lfilter(b_lo, a_lo, tail_lo) + 0.6 * signal.lfilter(b_hi, a_hi, tail_hi)
    predelay = int(0.012 * SR)
    tail[:predelay] = 0.0
    tail[predelay:predelay + 256] *= np.linspace(0, 1, 256)
    early = np.zeros(n)
    for _ in range(10):
        k = int(rng.uniform(0.004, 0.06) * SR)
        early[k] += rng.uniform(0.15, 0.5) * rng.choice([-1, 1])
    rev = tail + early
    # direct / réverbéré : énergie directe (1) / énergie réverbérée = 10^(drr/10)
    rev *= np.sqrt(1.0 / (10 ** (drr_db / 10)) / np.sum(rev ** 2))
    ir = rev
    ir[0] += 1.0
    return ir


def _reverb(x, rt60, drr_db, seed):
    ir = synthetic_ir(rt60, drr_db, seed)
    y = signal.fftconvolve(x, ir)[: len(x)]
    return y.astype(np.float32)


def _pink(n, rng):
    # bruit rose par filtrage 1/f (méthode de Voss-McCartney approchée par filtre IIR de Kellet)
    w = rng.standard_normal(n)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, w)


def _compress(x, ratio, thr_db=-24.0, att=0.01, rel=0.2):
    env = np.abs(x)
    # suiveur d'enveloppe à 2 constantes (vectorisé par lissage IIR, approximation de l'attaque)
    a_rel = np.exp(-1.0 / (rel * SR))
    smooth = signal.lfilter([1 - a_rel], [1, -a_rel], env)
    a_att = np.exp(-1.0 / (att * SR))
    smooth = np.maximum(smooth, signal.lfilter([1 - a_att], [1, -a_att], env))
    lvl = 20 * np.log10(np.maximum(smooth, 1e-6))
    over = np.maximum(lvl - thr_db, 0.0)
    gain_db = -over * (1 - 1 / ratio)
    return x * 10 ** (gain_db / 20)


def _phone(x, hp, lp, snr_db, ratio, drive, seed):
    rng = np.random.default_rng(seed)
    sos = signal.butter(2, hp, "high", fs=SR, output="sos")
    y = signal.sosfilt(sos, x)
    sos = signal.butter(4, lp, "low", fs=SR, output="sos")
    y = signal.sosfilt(sos, y)
    # léger relief de micro MEMS autour de 3 kHz
    b, a = signal.iirpeak(3000, 1.0, fs=SR)
    y = y + 0.25 * signal.lfilter(b, a, y)
    y = y / (np.max(np.abs(y)) + 1e-9) * 0.5
    y = _compress(y, ratio)
    # bruit de fond (rose ; + ronflette 50 Hz et harmoniques si fort) à RSB donné (énergie moyenne)
    noise = _pink(len(y), rng)
    if snr_db <= 20:
        t = np.arange(len(y)) / SR
        hum = sum(np.sin(2 * np.pi * 50 * k * t + rng.uniform(0, 6.28)) / k for k in (1, 2, 3))
        noise = noise / np.std(noise) + 0.5 * hum / np.std(hum)
    sig_p = np.mean(y ** 2)
    noise *= np.sqrt(sig_p / (10 ** (snr_db / 10)) / np.mean(noise ** 2))
    y = y + noise
    # saturation (préampli / CAG poussés) ; écrêtage dur si drive fort
    y = np.tanh(drive * y / (np.max(np.abs(y)) + 1e-9)) / np.tanh(drive)
    if drive >= 3:
        y = np.clip(y * 1.15, -0.9, 0.9)
    return y.astype(np.float32)


def _detune(x, cents):
    """Variation de vitesse (rééchantillonnage) : hauteur × 2^(c/1200), durée ÷ même facteur.
    Équivalent à un piano accordé trop haut/bas et joué un peu plus vite/lentement (exact, sans artefact)."""
    import soxr
    f = 2 ** (cents / 1200)
    y = soxr.resample(x, SR * f, SR, quality="VHQ")
    return y.astype(np.float32), f


def normalize(x, peak_db=-1.0):
    p = float(np.max(np.abs(x))) or 1.0
    return (x / p * 10 ** (peak_db / 20)).astype(np.float32)


def apply(cond: str, clean_wav: Path, ref_midi: Path, item_id: str, upright_sfz: Path | None = None):
    """Applique la condition. Renvoie (audio, facteur temps) : un temps t du MIDI de référence
    correspond à t / facteur dans l'audio dégradé."""
    spec = CONDITIONS[cond]
    x, sr = sf.read(clean_wav, dtype="float32", always_2d=True)
    x = x.mean(axis=1)
    if sr != SR:  # quelques WAV MAESTRO sont à 48 kHz
        import soxr
        x = soxr.resample(x, sr, SR, quality="VHQ").astype(np.float32)
    factor = 1.0
    for i, op in enumerate(spec["ops"]):
        seed = seed_for(cond, item_id, str(i))
        kind = op[0]
        if kind in ("opus", "aac"):
            x = _codec(x, kind, op[1])
        elif kind == "reverb":
            x = _reverb(x, op[1], op[2], seed)
        elif kind == "phone":
            x = _phone(x, *op[1:], seed=seed)
        elif kind == "detune":
            x, f = _detune(x, op[1])
            factor *= f
        elif kind == "upright":
            from sfz_render import render
            x = render(ref_midi, upright_sfz, duration=len(x) / SR)
        else:
            raise ValueError(kind)
        x = normalize(x)
    return normalize(x), factor


def scale_midi(src: Path, dst: Path, factor: float) -> None:
    """Divise tous les temps du MIDI par `factor` (vitesse × factor)."""
    import pretty_midi
    pm = pretty_midi.PrettyMIDI(str(src))
    if abs(factor - 1.0) > 1e-9:
        for inst in pm.instruments:
            for n in inst.notes:
                n.start /= factor; n.end /= factor
            for c in inst.control_changes:
                c.time /= factor
            for b in inst.pitch_bends:
                b.time /= factor
    pm.write(str(dst))
