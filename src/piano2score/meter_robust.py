"""Décision de mesure graduée et phase du premier temps (option `--meter-robust`, v4, expérimentale).

Diagnostic (bench/results/rapport-v4.md) : la règle `meter` v2 bascule d'un bloc sous audio dégradé
parce que **Beat This! change de niveau métrique** (Bach BWV 858 : temps de 1,04 s en propre, 0,52 s
sous prise smartphone ou grande salle), pas parce qu'une marge est proche d'un seuil : le rapport
r = noires par temps entendu vaut 2,0 ou 1,0, jamais 1,4. Une hystérésis sur r ne change donc rien ;
il faut une seconde opinion indépendante et le droit de s'abstenir.

Ce module apporte :

1. **Explore This!** (Kihlborg, Holzapfel, Schlüter, ISMIR 2026 ; code et poids MIT,
   github.com/CPJKU/explore_this, poids « final0 » sur cloud.cp.jku.at, 78 Mo) : temps et premiers
   temps décodés depuis une grille de tatums apprise (décodage de Viterbi, probabilité de transition
   0,3 comme dans l'article). Second suiveur, plus continu que Beat This!.
2. **Vote pondéré à deux suiveurs avec abstention** pour le niveau de pulsation (étirement) et le
   regroupement 2/4 ↔ 4/4 : on ne quitte le choix de DuET que si les suiveurs fiables qui s'expriment
   vont dans le même sens (poids = régularité des temps) ; en cas de désaccord, on garde DuET et on
   le signale (priorité haute) avec l'alternative.
3. **Phase du premier temps** : décalage des barres de mesure (levée) choisi parmi les positions à la
   croche près dans la mesure, d'après (a) l'accord avec les premiers temps des deux suiveurs et
   (b) l'accentuation des notes de la partition DuET (basse, accord, durée, intensité). Les barres ne
   sont déplacées que si les deux familles d'indices ne se contredisent pas et que le gain dépasse une
   marge fixée a priori (voir PHASE_*).

Tous les seuils ci-dessous ont été fixés avant l'évaluation, sauf mention contraire.
"""

from __future__ import annotations

import math
import os
import time
import urllib.request
from collections import Counter
from pathlib import Path

import numpy as np

# Explore This! -------------------------------------------------------------------------------
ET_URL = "https://cloud.cp.jku.at/public.php/webdav/final0"   # partage public, jeton ci-dessous
ET_SHARE_TOKEN = "wAkMA2T6NjxJjTo"                            # README du dépôt explore_this
ET_SHA256 = "ca262c9848f0b8c2"                                # préfixe (vérifié au téléchargement)
ET_FPS = 50
_ET = None

# Vote ------------------------------------------------------------------------------------------
TOL = 1.35            # même tolérance de pulsation que la règle v2 (meter.TOL)
MIN_REG = 0.6         # suiveur jugé fiable (meter.reliable)
MIN_MARGIN = 0.5      # poids « changer » − poids « garder » exigé pour quitter le choix de DuET
COMPAT = math.log(1.2)  # deux propositions d'étirement compatibles
SNAP_RATIOS = (1 / 3, 1 / 2, 2 / 3, 3 / 2, 2.0, 3.0)
SNAP_TOL = math.log(1.06)   # facteur ramené au rapport simple s'il en est à ±6 %

# Phase -----------------------------------------------------------------------------------------
PHASE_STEP = 0.5          # candidats : décalages à la croche près
PHASE_TOL_S = 0.10        # tolérance d'accord barre / premier temps entendu (s)
PHASE_MIN_D_GAIN = 0.25   # gain d'accord (F, moyenne des suiveurs) …
PHASE_MIN_S_GAIN = 1.0    # … ou gain d'accent (écarts-types) exigé pour déplacer les barres
PHASE_MIN_BARS = 6
PHASE_METER_SHARE = 0.9   # mesure dominante sur ≥ 90 % des mesures (sinon pas de rephasage)


# =============================================================================== Explore This!
def _et_checkpoint() -> Path:
    p = os.environ.get("P2S_EXPLORE_CKPT")
    if p:
        return Path(p)
    dst = Path(os.path.expanduser("~/.cache/torch/hub/checkpoints/explore_this-final0.ckpt"))
    if not dst.exists():
        import base64
        import hashlib

        dst.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(ET_URL, headers={
            "Authorization": "Basic " + base64.b64encode(f"{ET_SHARE_TOKEN}:".encode()).decode()})
        tmp = dst.with_suffix(".part")
        with urllib.request.urlopen(req, timeout=600) as r, open(tmp, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        h = hashlib.sha256(tmp.read_bytes()).hexdigest()
        if not h.startswith(ET_SHA256):
            tmp.unlink()
            raise RuntimeError(f"empreinte inattendue pour les poids Explore This! ({h[:16]})")
        tmp.replace(dst)
    return dst


def _load_et(device: str = "cpu"):
    global _ET
    if _ET is None:
        from explore_this.inference import load_model
        from explore_this.preprocessing import LogMelSpect

        m = load_model(str(_et_checkpoint()), device).eval()
        m.subgrid_processor.mask_method = "viterbi"
        m.subgrid_processor.viterbi_transition_prob = 0.3
        _ET = (m, LogMelSpect(device=device))
    return _ET


def available() -> bool:
    try:
        import explore_this  # noqa: F401
        return True
    except ImportError:
        return False


def track_explore(audio_path: Path, device: str = "cpu", threads: int | None = None) -> dict:
    """Temps et premiers temps (s) d'Explore This! sur l'audio (même format que beats.track)."""
    import soxr
    import torch
    from explore_this.inference import split_predict_aggregate

    from .beats import read_wav

    t0 = time.perf_counter()
    if threads is None:
        threads = int(os.environ.get("P2S_BEAT_THREADS", os.environ.get("P2S_THREADS", "2")))
    prev = torch.get_num_threads()
    torch.set_num_threads(max(1, threads))
    try:
        model, spect = _load_et(device)
        x, sr = read_wav(Path(audio_path))
        if sr != 22050:
            x = soxr.resample(x, sr, 22050)
        with torch.inference_mode():
            out = split_predict_aggregate(spect(torch.tensor(x, dtype=torch.float32)), 1500,
                                          "keep_first", model)
        b = np.nonzero(out.beat_mask.cpu().numpy())[0] / ET_FPS
        d = np.nonzero(out.downbeat_mask.cpu().numpy())[0] / ET_FPS
    finally:
        torch.set_num_threads(prev)
    return {"source": "audio", "model": "explore_this final0 (viterbi 0.3)",
            "beats": [round(float(v), 4) for v in b], "downbeats": [round(float(v), 4) for v in d],
            "seconds": round(time.perf_counter() - t0, 3)}


# ======================================================================== vote sur le niveau
def _reliable(a: dict) -> bool:
    return (a.get("source") == "audio" and a.get("n_beats", 0) >= 8
            and a.get("beat_regularity", 0) >= MIN_REG and a.get("ratio") is not None)


def level_votes(analyses: dict[str, dict]) -> dict:
    """Vote des suiveurs sur le niveau de pulsation de DuET.

    analyses : {nom du suiveur: meter.analyse(...)}. Chaque suiveur fiable vote « garder » (r à
    ×TOL de 1) ou « étirer de 1/r », avec un poids égal à la régularité de ses temps."""
    votes = []
    for name, a in analyses.items():
        if not _reliable(a):
            votes.append({"tracker": name, "vote": "abstention", "ratio": a.get("ratio"),
                          "regularity": a.get("beat_regularity")})
            continue
        r, w = float(a["ratio"]), float(a["beat_regularity"])
        if abs(math.log(r)) <= math.log(TOL):
            votes.append({"tracker": name, "vote": "garder", "ratio": r, "weight": w})
        else:
            votes.append({"tracker": name, "vote": "étirer", "ratio": r, "weight": w,
                          "factor": round(1.0 / r, 4)})
    ch = [v for v in votes if v["vote"] == "étirer"]
    keep = sum(v["weight"] for v in votes if v["vote"] == "garder")
    res = {"votes": votes, "factor": None, "status": "accord"}
    if not ch:
        return res
    fs = [v["factor"] for v in ch]
    if max(fs) / min(fs) > math.exp(COMPAT):
        res["status"] = "désaccord"            # deux suiveurs proposent des étirements différents
        return res
    margin = sum(v["weight"] for v in ch) - keep
    f = float(np.exp(np.mean(np.log(fs))))
    res["margin"] = round(margin, 3)
    res["proposed_factor"] = round(f, 4)
    from .meter import STRETCH_RANGE

    if margin >= MIN_MARGIN and STRETCH_RANGE[0] <= f <= STRETCH_RANGE[1]:
        # rapport musical simple le plus proche : la sortie ne dépend plus du bruit des suiveurs
        snap = min(SNAP_RATIOS, key=lambda x: abs(math.log(f / x)))
        if abs(math.log(f / snap)) <= SNAP_TOL:
            f = snap
        res["factor"] = round(f, 4)
        res["status"] = "changer"
    else:
        res["status"] = "désaccord" if keep > 0 else "trop faible"
    return res


def better_multi(new: dict[str, dict], old: dict[str, dict]) -> bool:
    """Le second passage s'accorde-t-il mieux (moyenne des |log r| des suiveurs fiables au premier
    passage, ceux qui ont voté) ?"""
    names = [n for n, a in old.items() if _reliable(a)]      # suiveurs qui ont voté

    def score(an):
        xs = [abs(math.log(an[n]["ratio"])) for n in names if an.get(n, {}).get("ratio")]
        return float(np.mean(xs)) if len(xs) == len(names) and xs else None
    sn, so = score(new), score(old)
    return sn is not None and so is not None and sn < so and sn <= math.log(TOL)


def regroup_vote(analyses: dict[str, dict]) -> tuple[str | None, list]:
    """Regroupement 2/4 ↔ 4/4 : appliqué si au moins un suiveur le demande et qu'aucun suiveur
    fiable avec premiers temps réguliers ne le contredit (rapport de mesure à ±10 % de 1)."""
    from . import meter

    plans = {n: meter.regroup_plan(a) for n, a in analyses.items()}
    asked = {p for p in plans.values() if p}
    detail = [{"tracker": n, "plan": p, "bar_ratio": analyses[n].get("bar_ratio")}
              for n, p in plans.items()]
    if len(asked) != 1:
        return None, detail
    plan = asked.pop()
    for n, a in analyses.items():
        if plans[n] is None and _reliable(a) and a.get("downbeat_regularity", 0) >= 0.4 \
                and a.get("bar_ratio") is not None and abs(math.log(a["bar_ratio"])) < math.log(1.1):
            return None, detail + [{"veto": n}]
    return plan, detail


# ================================================================================ phase
def _bar_grid(score) -> tuple[float, str, float] | None:
    """(longueur dominante en noires, chiffrage, fin de la partition) si la mesure est constante."""
    L = np.round(np.asarray(score.bar_lengths, float), 3)
    if len(L) < PHASE_MIN_BARS:
        return None
    c = Counter(L.tolist())
    Ld, n = c.most_common(1)[0]
    # la première et la dernière mesure peuvent être incomplètes
    inner = L[1:-1] if len(L) > 2 else L
    if np.mean(np.abs(inner - Ld) < 1e-3) < PHASE_METER_SHARE:
        return None
    meters = [m for m, ll in zip(score.meters, L) if abs(ll - Ld) < 1e-3]
    end = float(score.bar_starts[-1] + score.bar_lengths[-1])
    return float(Ld), Counter(meters).most_common(1)[0][0], end


def position_salience(score, vel: np.ndarray, step: float) -> tuple[np.ndarray, np.ndarray]:
    """Accent de chaque position de la grille (pas `step` noires) : somme de 4 indices centrés-
    réduits (attaque la plus grave, nombre d'attaques, durée la plus longue, vélocité totale) ;
    une position sans attaque vaut le minimum."""
    notes = np.asarray(score.notes, float)
    q, pitch, dur = notes[:, 1], notes[:, 0], notes[:, 2]
    end = float(score.bar_starts[-1] + score.bar_lengths[-1])
    grid = np.arange(0.0, end + 1e-9, step)
    k = np.round(q / step).astype(int)
    on = np.abs(q / step - k) < 1e-3                   # attaques posées sur la grille
    feats = np.full((len(grid), 4), np.nan)
    for g in np.unique(k[on]):
        if g >= len(grid):
            continue
        sel = on & (k == g)
        feats[g] = [-pitch[sel].min(), sel.sum(), dur[sel].max(), vel[sel].sum()]
    has = ~np.isnan(feats[:, 0])
    z = np.zeros(len(grid))
    if has.sum() >= 4:
        f = feats[has]
        sd = f.std(0)
        sd[sd == 0] = 1.0
        zz = ((f - f.mean(0)) / sd).sum(1)
        z[has] = zz
        z[~has] = zz.min()
    return grid, z


def _f_measure(est: np.ndarray, ref: np.ndarray, tol: float) -> float:
    if len(est) == 0 or len(ref) == 0:
        return 0.0
    used, hit = set(), 0
    for r in ref:
        d = np.abs(est - r)
        j = int(np.argmin(d))
        if d[j] <= tol and j not in used:
            used.add(j)
            hit += 1
    p, rc = hit / len(est), hit / len(ref)
    return 0.0 if hit == 0 else 2 * p * rc / (p + rc)


def phase_decision(score, sec_of_q, vel: np.ndarray, downbeats: dict[str, np.ndarray],
                   span: tuple[float, float]) -> dict:
    """Choisit le décalage g (noires) des barres : premiers temps aux positions g + kL.

    sec_of_q : position écrite (noires) -> temps joué (s) ; downbeats : premiers temps (s) des
    suiveurs (MIDI non étiré) ; span : intervalle joué couvert par les notes."""
    grid_info = _bar_grid(score)
    if grid_info is None:
        return {"status": "mesure non constante ou trop courte"}
    L, meter, end = grid_info
    step = PHASE_STEP
    grid, sal = position_salience(score, vel, step)
    first = float(score.bar_starts[1]) if len(score.bar_starts) > 1 else 0.0
    base = first % L                       # phase actuelle (la 1re mesure peut être une levée)
    cands = np.arange(0.0, L - 1e-9, step)
    dbs = {n: np.asarray(d, float) for n, d in downbeats.items() if d is not None and len(d) >= 4}
    rows = []
    for c in cands:
        g = (base + c) % L
        pos = np.arange(g, end - 1e-9, L)
        idx = np.round(pos / step).astype(int)
        idx = idx[idx < len(sal)]
        s_on = float(sal[idx].mean()) if len(idx) else float("nan")
        t = sec_of_q(pos)
        t = t[(t >= span[0] - 0.05) & (t <= span[1] + 0.05)]
        d = {n: _f_measure(t, x[(x >= span[0] - 0.05) & (x <= span[1] + 0.05)], PHASE_TOL_S)
             for n, x in dbs.items()}
        rows.append({"shift": round(float(c), 3), "g": round(float(g), 3), "S": round(s_on, 3),
                     "D": {k: round(v, 3) for k, v in d.items()},
                     "Dm": round(float(np.mean(list(d.values()))), 3) if d else None})
    cur = rows[0]
    s_mean = float(np.mean([r["S"] for r in rows]))
    for r in rows:                         # accent relatif à la moyenne des décalages
        r["S"] = round(r["S"] - s_mean, 3)

    def total(r):
        return r["S"] / max(PHASE_MIN_S_GAIN, 1e-9) + ((r["Dm"] or 0.0) / PHASE_MIN_D_GAIN)
    best = max(rows, key=total)
    res = {"bar_quarters": L, "meter": meter, "current_g": round(base, 3), "candidates": rows,
           "best": best, "status": "garder"}
    if best is cur:
        return res
    dS = best["S"] - cur["S"]
    dD = (best["Dm"] - cur["Dm"]) if best["Dm"] is not None and cur["Dm"] is not None else None
    ok = False
    if dD is not None:
        ok = (dD >= PHASE_MIN_D_GAIN and dS >= 0) or (dS >= PHASE_MIN_S_GAIN and dD >= 0)
    else:
        ok = False                         # sans premiers temps entendus, l'accent seul ne suffit pas
    res.update(dS=round(dS, 3), dD=None if dD is None else round(dD, 3))
    if ok:
        res["status"] = "déplacer"
        res["shift"] = best["shift"]
        res["g"] = best["g"]
    else:
        res["status"] = "incertain"
    return res


def rephase_score(score, g: float, L: float, meter: str):
    """Barres aux positions g + kL (notes inchangées) ; la 1re mesure devient une levée de g
    noires (aucune si g = 0) ; la dernière peut être incomplète."""
    end = float(score.bar_starts[-1] + score.bar_lengths[-1])
    starts = ([0.0] if g > 1e-6 else []) + list(np.arange(g, end - 1e-6, L))
    lengths = [min(s + L, end) - s for s in starts]
    if g > 1e-6:
        lengths[0] = g
    old_s = np.asarray(score.bar_starts, float)
    keys = np.asarray(score.keys)
    nk, nm = [], []
    for s in starts:
        j = max(0, int(np.searchsorted(old_s, s + 1e-6)) - 1)
        nk.append(keys[j])
        nm.append(meter)
    score.bar_starts = np.array(starts, dtype=float)
    score.bar_lengths = np.array(lengths, dtype=float)
    score.meters = nm
    score.keys = np.array(nk)
    return score


# ========================================================================== review.json
def review_items(lv: dict, ph: dict, n0: int = 0) -> list[dict]:
    """Points `meter` de la règle v4 : désaccord des suiveurs sur la pulsation, phase."""
    items = []

    def add(prio, question, evidence, auto):
        items.append({"id": f"meter:robust-{len(items) + 1}", "kind": "meter", "priority": prio,
                      "bars": "1-", "question": question, "evidence": evidence, "auto": auto,
                      "options": [{"label": "garder", "edit": None}]})
    votes = "; ".join(f"{v['tracker']} : {v['vote']}" + (f" (r = {v['ratio']:.2f})" if v.get("ratio") else "")
                      for v in lv.get("votes", []))
    if lv.get("status") in ("désaccord", "trop faible") and lv.get("proposed_factor"):
        f = lv["proposed_factor"]
        add("high", "Niveau de pulsation ambigu : les suiveurs de temps ne s'accordent pas. Valeurs "
            + ("deux fois trop longues ?" if f < 1 else "deux fois trop courtes ?")
            + " (partition de DuET gardée)", votes, f"aucune correction (étirement ×{f:g} proposé)")
    elif lv.get("status") == "changer":
        add("high", "Niveau de pulsation corrigé (suiveurs d'accord) : mesures et valeurs à vérifier.",
            votes, f"MIDI étiré ×{lv['factor']:g} avant DuET")
    st = ph.get("status")
    if st == "déplacer":
        add("high", f"Barres de mesure déplacées de {ph['shift']:g} noire(s) : la 1re mesure devient "
            "une levée. Le premier temps est-il au bon endroit ?",
            f"accord avec les premiers temps entendus +{ph.get('dD')}, accent +{ph.get('dS')}",
            f"levée de {ph['g']:g} noire(s)")
    elif st == "incertain":
        b = ph.get("best") or {}
        add("low", f"Premier temps peut-être décalé de {b.get('shift', 0):g} noire(s) (indices "
            "insuffisants ou contradictoires).",
            f"gain d'accord {ph.get('dD')}, gain d'accent {ph.get('dS')}", "barres de DuET gardées")
    return items
