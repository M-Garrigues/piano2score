"""Banc C2 — enregistrements réels (licence libre) avec partition de référence.

Manifeste versionné : bench/c2_manifest.json (URL, licence, SHA-1 de l'enregistrement ; source, licence,
commit ou empreinte de la partition ; extrait). Rien d'audio ni de partition dans git : tout est
retéléchargé dans data/bench_c/C2/ et data/c_assets/ (hors git).

Préparation d'un extrait :
1. téléchargement de l'enregistrement, contrôle SHA-1, décodage en WAV mono 44,1 kHz ;
2. partition : **kern (dépôts de C. S. Sapp), MusicXML PDMX (Zenodo) ; reprises dépliées si demandé ;
   mesures [0, K[ -> ref_score.musicxml ;
3. alignement partition -> audio sans passer par notre transcription : les K+2 premières mesures sont
   rendues avec le piano échantillonné (bench/sfz_render.py) puis alignées sur l'audio par DTW en
   sous-séquence sur des chromas CQT (librosa) ; la barre de la mesure K+1 donne la fin de l'extrait
   (recalée sur l'attaque audio la plus proche, à ±150 ms, coupée 30 ms avant) ;
4. ref_aligned.mid : notes de la partition déplacées dans le temps de l'interprétation (chemin DTW),
   vérité APPROXIMATIVE pour un F1 d'attaques à ±100 ms (ornements, reprises, rubato : voir rapport).
Si `n_measures` est absent du manifeste, K est choisi pour un extrait de 20–38 s sans franchir de
reprise (valeur affichée, à reporter dans le manifeste pour figer l'extrait).
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import BENCH, DATA, RESULTS, RUNS, load_json, save_json  # noqa: E402

C2_DATA = DATA / "bench_c" / "C2"
C2_RUNS = RUNS / "p2s_c2"
ASSETS = DATA / "c_assets"
MANIFEST = BENCH / "c2_manifest.json"
UA = {"User-Agent": "piano2score-bench/1.0 (evaluation script)"}
SR = 44100
TARGET_S, MIN_S, MAX_S = 30.0, 18.0, 38.0
WORKERS = int(os.environ.get("BENCH_C_WORKERS", "2"))


# ---------------------------------------------------------------------------- sources
def _hash(p: Path, algo: str) -> str:
    h = hashlib.new(algo)
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fetch_recording(it: dict) -> Path:
    rec = it["recording"]
    ext = Path(rec["url"].split("?")[0]).suffix
    dst = C2_DATA / "src" / f"{it['id']}{ext}"
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        print(f"[C2] téléchargement {rec['url'][:90]}", flush=True)
        import time
        import urllib.error
        tries = int(os.environ.get("BENCH_C2_RETRIES", "8"))
        for attempt in range(tries + 1):  # upload.wikimedia.org limite le débit (HTTP 429) : on attend et on réessaie
            try:
                with urllib.request.urlopen(urllib.request.Request(rec["url"], headers=UA), timeout=300) as r:
                    dst.write_bytes(r.read())
                time.sleep(5)
                break
            except urllib.error.HTTPError as e:
                if e.code != 429 or attempt >= tries:
                    raise
                wait = int(e.headers.get("Retry-After") or 300) + 30
                print(f"[C2] HTTP 429, nouvel essai dans {wait} s", flush=True)
                time.sleep(wait)
    if rec.get("sha1") and _hash(dst, "sha1") != rec["sha1"]:
        raise RuntimeError(f"{it['id']} : SHA-1 de l'enregistrement différent du manifeste")
    return dst


def ensure_git(repo: str, commit: str, dst: Path) -> None:
    if not dst.exists():
        subprocess.run(["git", "clone", "-q", repo, str(dst)], check=True)
    subprocess.run(["git", "-C", str(dst), "checkout", "-q", commit], check=True)


def ensure_pdmx(paths: list[str], url: str) -> None:
    """Extrait seulement les MusicXML voulus de mxl.tar.gz (1,9 Go) en flux, sans le stocker."""
    root = ASSETS / "pdmx" / "mxl_sel"
    missing = [p for p in paths if not (root / p.lstrip("./")).exists()]
    if not missing:
        return
    root.mkdir(parents=True, exist_ok=True)
    print(f"[C2] extraction de {len(missing)} partitions PDMX (flux de 1,9 Go)…", flush=True)
    wanted = ASSETS / "pdmx" / "wanted_c2.txt"
    wanted.write_text("\n".join("*" + p.split("/")[-1] for p in missing))
    subprocess.run(f'curl -s -L "{url}" | tar xzf - -C "{root}" --wildcards -T "{wanted}"', shell=True, check=True)


def score_path(it: dict) -> Path:
    sc = it["score"]
    if sc["source"] == "kern":
        d = ASSETS / sc["local_dir"]
        ensure_git(sc["repo"], sc["commit"], d)
        p = d / sc["path"]
    elif sc["source"] == "pdmx":
        ensure_pdmx([sc["path"]], sc["archive_url"])
        p = ASSETS / "pdmx" / "mxl_sel" / sc["path"].lstrip("./")
    else:
        raise ValueError(sc["source"])
    if sc.get("sha256") and _hash(p, "sha256") != sc["sha256"]:
        raise RuntimeError(f"{it['id']} : empreinte de la partition différente du manifeste")
    return p


# ---------------------------------------------------------------------------- partition
def load_score(p: Path, expand: bool, insert_ts: str | None = None):
    import music21 as m21
    s = m21.converter.parse(str(p))
    if insert_ts and not s.flatten().getElementsByClass("TimeSignature"):
        # partition source sans chiffrage explicite (documenté dans le manifeste)
        for part in s.parts:
            ms = part.getElementsByClass("Measure")
            if ms:
                ms[0].insert(0, m21.meter.TimeSignature(insert_ts))
    if expand:
        s = s.expandRepeats()
    return s


def measure_info(s) -> list[dict]:
    """Par mesure (indice) : début en noires, durée, reprise/volta qui commence ou finit là."""
    import music21 as m21
    out = []
    for m in s.parts[0].getElementsByClass("Measure"):
        rb = m.rightBarline
        lb = m.leftBarline
        rep_end = isinstance(rb, m21.bar.Repeat) and rb.direction == "end"
        rep_start = isinstance(lb, m21.bar.Repeat) and lb.direction == "start"
        volta = bool(m.getSpannerSites("RepeatBracket"))
        out.append({"offset": float(m.offset), "ql": float(m.duration.quarterLength),
                    "number": m.number, "repeat_end": rep_end, "repeat_start": rep_start, "volta": volta})
    return out


def score_notes(s, upto_ql: float, sec_per_ql: float) -> list[tuple[float, float, int]]:
    """Notes (début s, fin s, hauteur) jusqu'à upto_ql, tempo fixe (pour l'alignement)."""
    out = []
    st = s.stripTies() if hasattr(s, "stripTies") else s
    for n in st.flatten().notes:
        off = float(n.getOffsetInHierarchy(st)) if hasattr(n, "getOffsetInHierarchy") else float(n.offset)
        if off >= upto_ql:
            continue
        dur = float(n.duration.quarterLength) or 0.125  # notes d'agrément
        for p in n.pitches:
            out.append((off * sec_per_ql, min(off + dur, upto_ql) * sec_per_ql, int(p.midi)))
    return sorted(out)


def write_midi(notes, path: Path, vel: int = 70) -> None:
    import pretty_midi
    pm = pretty_midi.PrettyMIDI()
    inst = pretty_midi.Instrument(0)
    for a, b, p in notes:
        inst.notes.append(pretty_midi.Note(velocity=vel, pitch=p, start=a, end=max(b, a + 0.05)))
    pm.instruments.append(inst)
    pm.write(str(path))


def excerpt_xml(s, n_measures: int, out: Path) -> dict:
    ex = s.measures(0, n_measures, indicesNotNumbers=True)
    ex.write("musicxml", fp=str(out))
    fl = s.parts[0].flatten()
    ts = (fl.getElementsByClass("TimeSignature") or [None])[0]
    ks = (fl.getElementsByClass("KeySignature") or [None])[0]
    p0 = s.parts[0].getElementsByClass("Measure")
    pickup = bool(ts and p0[0].duration.quarterLength < ts.barDuration.quarterLength - 1e-6)
    return {"n_measures": n_measures, "time_signature": ts.ratioString if ts else None,
            "key_sharps": ks.sharps if ks else None, "pickup": pickup, "n_parts": len(s.parts),
            "n_measures_total": len(p0)}


# ---------------------------------------------------------------------------- alignement
def _chroma(y, sr=22050, hop=512):
    import librosa
    c = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop, bins_per_octave=36)
    c = np.nan_to_num(c) + 1e-3  # silences : vecteur uniforme plutôt que nul (distance cosinus définie)
    return c / (np.linalg.norm(c, axis=0, keepdims=True) + 1e-9)


def align(audio: np.ndarray, synth: np.ndarray, hop: int = 512, sr: int = 22050):
    """DTW en sous-séquence : toute la partition rendue (X) contre une portion de l'audio (Y).
    Renvoie une fonction t_partition -> t_audio et le coût moyen le long du chemin."""
    import librosa
    X, Y = _chroma(synth, sr, hop), _chroma(audio, sr, hop)
    if X.shape[1] >= Y.shape[1]:
        raise ValueError("la partition rendue doit être plus courte que l'audio (accélérer le rendu)")
    D, wp = librosa.sequence.dtw(X=X, Y=Y, metric="cosine", subseq=True, backtrack=True)
    cost = float(D[wp[0, 0], wp[0, 1]] / len(wp))
    wp = wp[::-1]
    ts = wp[:, 0] * hop / sr
    ta = wp[:, 1] * hop / sr
    # monotone : pour chaque temps partition, moyenne des temps audio appariés
    uniq = np.unique(ts)
    tam = np.array([ta[ts == u].mean() for u in uniq])
    tam = np.maximum.accumulate(tam)
    return (lambda t: np.interp(t, uniq, tam)), cost


def _onsets(y, sr):
    import librosa
    return librosa.onset.onset_detect(y=y, sr=sr, units="time", backtrack=False)


def prepare_item(it: dict) -> dict:
    import librosa
    from sfz_render import render
    from c1 import UPRIGHT_SFZ, ensure_upright
    d = C2_DATA / it["id"]
    mj = d / "meta.json"
    if mj.exists():
        return load_json(mj)
    ensure_upright()
    d.mkdir(parents=True, exist_ok=True)
    src = fetch_recording(it)
    full = d / "full.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ac", "1", "-ar", str(SR),
                    "-c:a", "pcm_s16le", str(full)], check=True)
    y, _ = sf.read(full, dtype="float32")
    ex = it.get("excerpt", {})
    s = load_score(score_path(it), ex.get("expand_repeats", False), ex.get("insert_time_signature"))
    minfo = measure_info(s)
    # partition rendue à tempo nominal (noire = 60/qpm s)
    qpm = ex.get("nominal_qpm", 80.0)
    spq = 60.0 / qpm
    max_m = min(len(minfo), ex.get("max_measures", 60))
    upto = minfo[max_m - 1]["offset"] + minfo[max_m - 1]["ql"]
    a0 = float(ex.get("audio_search_start_s", 0.0))
    a1 = float(ex.get("audio_search_end_s", min(len(y) / SR, a0 + 150.0)))
    spq = min(spq, 0.8 * (a1 - a0) / upto)  # le rendu doit rester plus court que l'audio cherché
    notes = score_notes(s, upto, spq)
    write_midi(notes, d / "score_nominal.mid")
    synth = render(d / "score_nominal.mid", UPRIGHT_SFZ)
    seg = y[int(a0 * SR): int(a1 * SR)]
    y22 = librosa.resample(seg, orig_sr=SR, target_sr=22050)
    s22 = librosa.resample(synth, orig_sr=SR, target_sr=22050)
    fmap, cost = align(y22, s22)
    tmap = lambda t: a0 + fmap(t)  # noqa: E731
    starts = [m["offset"] * spq for m in minfo[:max_m]] + [upto * spq]
    # choix de K
    if ex.get("n_measures"):
        K = int(ex["n_measures"])
    else:
        t_first = tmap(notes[0][0]) if notes else tmap(0.0)
        best = None
        for k in range(1, max_m):
            mi = minfo[k - 1]
            if not ex.get("expand_repeats") and (minfo[k - 1]["volta"]):
                break
            dur = tmap(starts[k]) - max(0.0, t_first - 0.3)
            if dur > MAX_S:
                break
            if dur >= MIN_S and (best is None or abs(dur - TARGET_S) < abs(best[1] - TARGET_S)):
                best = (k, dur)
            if not ex.get("expand_repeats") and mi["repeat_end"]:
                if best is None:
                    best = (k, dur)
                break
        K = best[0] if best else min(8, max_m - 1)
        print(f"[C2] {it['id']} : K = {K} mesures choisi automatiquement", flush=True)
    t_first = float(tmap(notes[0][0])) if notes else 0.0
    t0 = max(0.0, t_first - 0.3)
    t_end = float(tmap(starts[K]))
    ons = _onsets(y[int(t0 * SR): int((t_end + 1) * SR)], SR) + t0
    near = ons[np.abs(ons - t_end) <= 0.15]
    if len(near):
        t_end = float(near[np.argmin(np.abs(near - t_end))])
    t_end -= 0.03
    sf.write(d / "audio.wav", y[int(t0 * SR): int(t_end * SR)], SR, subtype="PCM_16")
    sinfo = excerpt_xml(s, K, d / "ref_score.musicxml")
    # vérité approximative : notes des K mesures, temps de l'interprétation (relatifs à t0)
    upto_k = starts[K] / spq
    al = [(float(tmap(a)) - t0, float(tmap(b)) - t0, p) for a, b, p in score_notes(s, upto_k, spq)]
    write_midi([(max(a, 0.0), max(b, a + 0.05), p) for a, b, p in al], d / "ref_aligned.mid")
    nominal = starts[K] - notes[0][0] if notes else starts[K]
    qpm = 60.0 / spq
    meta = {"id": it["id"], "audio": str(d / "audio.wav"), "ref_score": str(d / "ref_score.musicxml"),
            "ref_aligned_midi": str(d / "ref_aligned.mid"), "t_start": t0, "t_end": t_end,
            "duration": t_end - t0, "dtw_cost": cost, "tempo_ratio": (t_end - t_first) / max(nominal, 1e-6),
            "qpm_estimated": qpm / ((t_end - t_first) / max(nominal, 1e-6)), **sinfo,
            "audio_sha256": _hash(d / "audio.wav", "sha256")}
    save_json(mj, meta)
    return meta


def items_from_manifest(sel: list[str] | None = None) -> list[dict]:
    m = json.loads(MANIFEST.read_text())
    return [it for it in m["items"] if not sel or it["id"] in sel]


def prepare(sel: list[str] | None = None) -> list[dict]:
    out = []
    for it in items_from_manifest(sel):
        try:
            meta = prepare_item(it)
        except Exception as e:  # noqa: BLE001
            print(f"[C2] {it['id']} : ÉCHEC de préparation : {e!r}", flush=True)
            continue
        out.append({**it, "prep": meta})
    rows = [{"id": it["id"], "t_start": it["prep"]["t_start"], "t_end": it["prep"]["t_end"],
             "n_measures": it["prep"]["n_measures"], "dtw_cost": it["prep"]["dtw_cost"],
             "audio_sha256": it["prep"]["audio_sha256"]} for it in out]
    pd.DataFrame(rows).to_csv(RESULTS / "c2_excerpts.csv", index=False)
    return out


def run(items: list[dict], force: bool = False) -> None:
    from systems import p2s_available, run_p2s
    ok, msg = p2s_available()
    if not ok:
        print("[p2s] indisponible :", msg[-300:]); return
    with ThreadPoolExecutor(WORKERS) as ex:
        futs = [ex.submit(run_p2s, it["prep"]["audio"], C2_RUNS / it["id"], expect="score.pdf", force=force)
                for it in items]
        for f in as_completed(futs):
            f.result()


def _eval_one(it):
    import evaluate
    import metrics
    p = it["prep"]
    d = C2_RUNS / it["id"]
    row = {"id": it["id"], "genre": it.get("genre"), "recording_kind": it.get("recording_kind"),
           "duration": p["duration"], "n_measures": p["n_measures"], "dtw_cost": p["dtw_cost"],
           "ref_ts": p["time_signature"], "ref_key": p["key_sharps"]}
    est = d / "score.musicxml"
    br = load_json(d / "bench_run.json", {}) or {}
    row["wall_s"] = br.get("wall_s")
    if not est.exists():
        row["status"] = "absent"; return row
    row["status"] = "ok"
    pm = d / "performance.mid"
    if pm.exists():
        nm = evaluate._cached(pm, "notes_approx", lambda: approx_note_f1(p["ref_aligned_midi"], pm))
        row.update(nm)
    row.update(evaluate._cached(est, "omrned", lambda: metrics.omr_ned(est, p["ref_score"])))
    row.update(evaluate._cached(est, "mv2h", lambda: metrics.mv2h(est, p["ref_score"])))
    ref_pres = metrics.presentation(p["ref_score"], p)
    ref_meta = {**p, "time_signature": ref_pres["time_signature"], "key_sharps": ref_pres["key_sharps"]}
    pres = evaluate._cached(est, "pres", lambda: metrics.presentation(est, ref_meta))
    sc = metrics.presentation_score(pres, ref_pres)
    row.update({f"chk_{k}": v for k, v in sc["checks"].items()})
    row["checks_passed"] = sc["checks_passed"]; row["checks_total"] = sc["checks_total"]
    row["out_measures"] = pres.get("n_measures"); row["out_ts"] = pres.get("time_signature")
    row["out_key"] = pres.get("key_sharps")
    rv = load_json(d / "review.json")
    if isinstance(rv, list):
        row["review_points"] = len(rv)
        row["review_meter_points"] = sum(1 for x in rv if x.get("kind") == "meter")
    return row


def approx_note_f1(ref_mid, est_mid, tol: float = 0.1) -> dict:
    """F1 d'attaques contre la partition alignée par DTW (vérité approximative), ±100 ms, hauteur exacte."""
    import mir_eval
    import metrics
    ri, rp, _ = metrics.midi_notes(ref_mid, apply_pedal=False)
    ei, ep, _ = metrics.midi_notes(est_mid, apply_pedal=False)
    if len(rp) == 0 or len(ep) == 0:
        return {"approx_onset_f1": 0.0, "approx_onset_p": 0.0, "approx_onset_r": 0.0}
    p, r, f, _ = mir_eval.transcription.precision_recall_f1_overlap(ri, rp, ei, ep, onset_tolerance=tol,
                                                                   offset_ratio=None)
    # même calcul en classes de hauteurs, insensible aux erreurs d'octave
    rpc = mir_eval.util.midi_to_hz(60 + (np.round(mir_eval.util.hz_to_midi(rp)) % 12))
    epc = mir_eval.util.midi_to_hz(60 + (np.round(mir_eval.util.hz_to_midi(ep)) % 12))
    _, _, fpc, _ = mir_eval.transcription.precision_recall_f1_overlap(ri, rpc, ei, epc, onset_tolerance=tol,
                                                                     offset_ratio=None)
    return {"approx_onset_f1": f, "approx_onset_p": p, "approx_onset_r": r, "approx_onset_f1_pc": fpc,
            "n_ref": int(len(rp)), "n_est": int(len(ep))}


def evaluate_c2(items: list[dict]) -> pd.DataFrame:
    with ProcessPoolExecutor(int(os.environ.get("BENCH_C_EVAL_PROCS", "3"))) as ex:
        rows = list(ex.map(_eval_one, items))
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / "bench_C2.csv", index=False)
    print(f"[C2] {len(df)} lignes -> {RESULTS / 'bench_C2.csv'}")
    return df
