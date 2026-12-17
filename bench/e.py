"""Banc E — « sans fuite » : partition sur de la musique qu'aucun modèle de la chaîne n'a vue.

    .venv-bench/bin/python bench/run.py E [--step all|check|prepare|systems|eval|report] [--systems p2s,p2s_keyauth,rubato]

Manifeste versionné : bench/e_manifest.json (enregistrement MAESTRO v3 : split, fichiers, fenêtre de recherche ;
partition : dépôt **kern + commit ou chemin PDMX ; motifs de contrôle de fuite). Rien d'audio ni de partition
dans git : audio extrait du zip MAESTRO par HTTP Range (comme le banc A/B), partitions clonées dans
data/e_assets/, extraits dans data/bench_e/, sorties dans data/bench_runs/e/<système>/.

Étapes :
- check   : contrôle de fuite (ASAP : dossiers d'œuvres et enregistrements ; PERiScoPe v1.0 : interprétations
            avec / sans partition, métadonnées publiques de SyMuPe/PERiScoPe) -> results/e_proprete.csv ;
- prepare : partition -> MIDI de partition (tempo nominal) aligné par DTW en sous-séquence sur le MIDI de jeu
            MAESTRO (rouleau de hauteurs, attaques renforcées), avec et sans dépliage des reprises (le moins
            coûteux gagne) ; K mesures pour un extrait le plus près de 60 s (45-66 s) ; fin calée sur
            l'attaque jouée la plus proche de la barre K+1, coupée 30 ms avant. Vérité de notes exacte : MIDI de jeu
            MAESTRO recadré (ref_perf.mid) ; partition de référence : K premières mesures (ref_score.musicxml) ;
- systems : p2s (chaîne par défaut, --stage score), p2s_keyauth (même MIDI de jeu, --key-authors), rubato (score) ;
            un seul processus lourd à la fois ; P2S_THREADS, P2S_DUET_THREADS, BENCH_RUBATO_THREADS (défaut 1 ici) ;
- eval    : OMR-NED (+ notes seules), MV2H, MUSTER, orthographe, vérifications de présentation, F1 de notes
            (Transkun, contre le MIDI de jeu) -> results/bench_E.csv ;
- report  : moyennes et IC 95 % par bootstrap (rééchantillonnage par œuvre), écarts appariés -> results/tableaux_E.md.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ASAP, BENCH, DATA, RESULTS, RUNS, load_json, save_json  # noqa: E402

MANIFEST = BENCH / "e_manifest.json"
E_DATA = DATA / "bench_e"
E_RUNS = RUNS / "e"
ASSETS = DATA / "e_assets"
PERISCOPE_URL = "https://huggingface.co/datasets/SyMuPe/PERiScoPe/resolve/main/v1.0/metadata_v1.0.csv"
FS = 20.0                      # trames / s pour l'alignement
SYSTEMS = ["p2s", "p2s_keyauth", "rubato"]
os.environ.setdefault("BENCH_RUBATO_THREADS", "1")
os.environ.setdefault("P2S_THREADS", "1")
os.environ.setdefault("P2S_DUET_THREADS", "1")


def manifest() -> dict:
    return json.loads(MANIFEST.read_text())


# ---------------------------------------------------------------------------- contrôle de fuite
def check() -> pd.DataFrame:
    import urllib.request
    pc = ASSETS / "periscope_metadata_v1.0.csv"
    if not pc.exists():
        pc.parent.mkdir(parents=True, exist_ok=True)
        print("[E] téléchargement des métadonnées PERiScoPe v1.0 (13 Mo)", flush=True)
        urllib.request.urlretrieve(PERISCOPE_URL, pc)
    per = pd.read_csv(pc)
    per["work"] = per.performance.str.rsplit("/", n=1).str[0]
    asap = pd.read_csv(ASAP / "metadata.csv")
    asap_audio = set(asap.maestro_audio_performance.dropna().str.replace("{maestro}/", "", regex=False))
    rows = []
    for it in manifest()["items"]:
        lc, rec = it["leak_check"], it["recording"]
        m = per[per.work.str.contains(lc["periscope_pattern"], regex=True, case=False, na=False)]
        af = asap[asap.folder.str.contains(lc["asap_pattern"], regex=True, case=False)]
        rows.append({"id": it["id"], "split_maestro": rec["split"],
                     "audio_dans_asap": rec["audio_filename"] in asap_audio,
                     "oeuvres_asap_motif": len(af.folder.unique()),
                     "periscope_perf": len(m), "periscope_perf_avec_partition": int(m.xml.notna().sum()),
                     "periscope_oeuvres": "; ".join(sorted(m.work.str.split("/", n=1).str[1].unique()))[:200],
                     "partition_source": it["score"]["source"]})
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / "e_proprete.csv", index=False)
    bad = df[df.audio_dans_asap | (df.periscope_perf_avec_partition > 0)]
    print(df[["id", "split_maestro", "audio_dans_asap", "oeuvres_asap_motif", "periscope_perf",
              "periscope_perf_avec_partition"]].to_string(index=False))
    print(f"[E] {len(bad)} extrait(s) suspect(s)" if len(bad) else "[E] aucun recouvrement détecté")
    return df


# ---------------------------------------------------------------------------- préparation
def score_path(it: dict) -> Path:
    import c2
    sc = it["score"]
    if sc["source"] == "kern":
        d = ASSETS / sc["local_dir"]
        c2.ensure_git(sc["repo"], sc["commit"], d)
        p = d / sc["path"]
    elif sc["source"] == "pdmx":
        p = c2.ASSETS / "pdmx" / "mxl_sel" / sc["path"].lstrip("./")
        if not p.exists():
            ensure_pdmx_hf()
    else:
        raise ValueError(sc["source"])
    if sc.get("sha256") and c2._hash(p, "sha256") != sc["sha256"]:
        raise RuntimeError(f"{it['id']} : empreinte de la partition différente du manifeste")
    return p


PDMX_HF = "https://huggingface.co/datasets/openmusic/pdmx/resolve/main/PDMX.tar.gz"


def ensure_pdmx_hf() -> None:
    """Extrait en flux les MusicXML PDMX du manifeste depuis le miroir Hugging Face (1,6 Go lus, rien gardé
    d'autre) ; Zenodo (c2.ensure_pdmx) refuse parfois le téléchargement (HTTP 403)."""
    import subprocess
    import c2
    want = [it["score"]["path"] for it in manifest()["items"] if it["score"]["source"] == "pdmx"]
    root = c2.ASSETS / "pdmx" / "mxl_sel"
    missing = sorted({w for w in want if not (root / w.lstrip("./")).exists()})
    if not missing:
        return
    root.mkdir(parents=True, exist_ok=True)
    lst = c2.ASSETS / "pdmx" / "wanted_e.txt"
    lst.write_text("\n".join("PDMX/" + w.lstrip("./") for w in missing) + "\n")
    print(f"[E] extraction de {len(missing)} partitions PDMX (flux de 1,6 Go, miroir HF)…", flush=True)
    subprocess.run(f'curl -s -L "{PDMX_HF}" | tar xzf - -C "{root}" --strip-components=1 -T "{lst}"',
                   shell=True, check=True)


def humdrum_expand(src: Path, dst: Path) -> bool:
    """Déplie les reprises d'un fichier **kern selon sa liste d'expansion `*>[A,A,B,…]` (équivalent de
    `thrux`) ; music21 ne sait pas le faire. Renvoie False si le fichier n'a pas de liste."""
    lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
    order, head, secs, tail, cur = None, [], {}, [], None
    for ln in lines:
        tok = ln.split("\t")[0]
        if tok.startswith("*>[") and order is None:
            order = tok[3:-1].split(",")
            continue
        if tok.startswith("*>") and "[" in tok:      # autres listes (norep…)
            continue
        if tok.startswith("*>"):
            cur = tok[2:]
            secs.setdefault(cur, [])
            continue
        if tok.startswith("*-"):
            cur = None
            tail.append(ln)
            continue
        (secs[cur] if cur is not None else (tail if tail else head)).append(ln)
    if not order or any(o not in secs for o in order):
        return False
    body = [ln for o in order for ln in secs[o]]
    dst.write_text("\n".join(head + body + tail) + "\n", encoding="utf-8")
    return True


def two_staves(xml: Path) -> int:
    """Réécrit une partition de référence à plus de deux parties (encodages **kern « une spine par voix »,
    ex. fugues du Clavier bien tempéré) en deux portées : parties regroupées par hauteur moyenne (≥ do4 : main
    droite), chaque partie devenant une voix. Renvoie le nombre de parties d'origine."""
    import copy
    import music21 as m21
    s = m21.converter.parse(str(xml))
    parts = list(s.parts)
    if len(parts) == 2:
        return 2
    def mean_pitch(p):
        ps = [x.pitch.midi for x in p.recurse().notes for x in (x.notes if x.isChord else [x])]
        return float(np.mean(ps)) if ps else 60.0
    groups = {"haut": [p for p in parts if mean_pitch(p) >= 60], "bas": [p for p in parts if mean_pitch(p) < 60]}
    out = m21.stream.Score()
    for name in ("haut", "bas"):
        g = groups[name]
        if not g:
            continue
        np_ = m21.stream.Part()
        meas = [list(p.getElementsByClass(m21.stream.Measure)) for p in g]
        for i in range(min(len(x) for x in meas)):
            m0 = meas[0][i]
            nm = m21.stream.Measure(number=m0.number)
            for el in m0.getElementsByClass((m21.meter.TimeSignature, m21.key.KeySignature)):
                nm.insert(0, copy.deepcopy(el))
            if i == 0:
                nm.insert(0, m21.clef.TrebleClef() if name == "haut" else m21.clef.BassClef())
            for j, ms in enumerate(meas):
                v = m21.stream.Voice(id=str(j + 1))
                for el in ms[i].flatten().notesAndRests:
                    v.insert(el.offset, copy.deepcopy(el))
                nm.insert(0, v)
            np_.append(nm)
        out.insert(0, np_)
    out.write("musicxml", fp=str(xml))
    return len(parts)


def _roll(notes, t0: float, t1: float, fs: float = FS) -> np.ndarray:
    """Rouleau 88 hauteurs : attaque = 1, tenue 0,3 (≤ 0,6 s) ; colonnes normalisées (cosinus)."""
    n = int(np.ceil((t1 - t0) * fs)) + 1
    R = np.zeros((88, n), dtype=np.float32)
    for a, b, p in notes:
        if not (21 <= p <= 108) or a < t0 or a >= t1:
            continue
        i = int((a - t0) * fs)
        j = min(n, int((min(b, a + 0.6) - t0) * fs) + 1)
        R[p - 21, i:j] = np.maximum(R[p - 21, i:j], 0.3)
        R[p - 21, i] = 1.0
    # légère diffusion temporelle (tolérance aux asynchronies)
    R = np.maximum(R, np.pad(R, ((0, 0), (1, 0)))[:, :-1] * 0.5)
    R += 1e-3
    return R / np.linalg.norm(R, axis=0, keepdims=True)


def _align(score_notes, perf_notes, a0: float, a1: float):
    """DTW ancrée au début (le premier temps de la partition = première attaque jouée après a0), fin libre :
    partition au tempo nominal contre le jeu [a0, a1]. -> (t_partition -> t_jeu, coût moyen le long du chemin).
    (Une DTW en sous-séquence libre se recale parfois sur une reprise du thème plus loin dans la pièce.)"""
    import librosa
    from scipy.spatial.distance import cdist
    a0 = max(a0, min(x[0] for x in perf_notes) - 0.2)
    X = _roll(score_notes, 0.0, max(b for _, b, _ in score_notes) + 0.5)
    Y = _roll(perf_notes, a0, a1)
    C = cdist(X.T, Y.T, metric="cosine")
    D = librosa.sequence.dtw(C=C, subseq=False, backtrack=False)
    n = C.shape[0]
    j = int(np.argmin(D[-1, :] / (n + np.arange(C.shape[1]))))
    D, wp = librosa.sequence.dtw(C=C[:, :j + 1], subseq=False, backtrack=True)
    cost = float(D[-1, -1] / len(wp))
    wp = wp[::-1]
    ts, ta = wp[:, 0] / FS, a0 + wp[:, 1] / FS
    uniq = np.unique(ts)
    tam = np.maximum.accumulate(np.array([ta[ts == u].mean() for u in uniq]))
    return (lambda t: np.interp(t, uniq, tam)), cost


def _variant(s, it, perf_notes, a0, a1, prefix_s: float = 120.0):
    import c2
    minfo = c2.measure_info(s)
    qpm = float(it["excerpt"].get("nominal_qpm", 90))
    spq = 60.0 / qpm
    # préfixe de partition d'environ 120 s au tempo nominal (et au moins 2 mesures de plus que nécessaire)
    max_m = len(minfo)
    for k, mi in enumerate(minfo):
        if (mi["offset"] + mi["ql"]) * spq > prefix_s:
            max_m = k + 1
            break
    upto = minfo[max_m - 1]["offset"] + minfo[max_m - 1]["ql"]
    spq = min(spq, 0.8 * (a1 - a0) / upto)
    notes = c2.score_notes(s, upto, spq)
    fmap, cost = _align(notes, perf_notes, a0, a1)
    return {"s": s, "minfo": minfo, "max_m": max_m, "spq": spq, "notes": notes, "fmap": fmap, "cost": cost}


def prepare_item(it: dict, force: bool = False) -> dict:
    import c2
    import prepare
    d = E_DATA / it["id"]
    mj = d / "meta.json"
    if mj.exists() and not force:
        return load_json(mj)
    man = manifest()
    rec = it["recording"]
    pm = prepare.maestro_midi(rec["midi_filename"])
    perf = sorted((n.start, n.end, n.pitch) for ins in pm.instruments for n in ins.notes)
    a0, a1 = rec["search_s"]
    a1 = min(a1, a0 + 400.0)
    perf_w = [x for x in perf if a0 <= x[0] < a1]
    sp = score_path(it)
    tgt, mx, mn = man["target_s"], man["max_s"], man["min_s"]
    on = np.array([x[0] for x in perf_w])

    def snap(t, tol=0.15):
        k = np.abs(on - t)
        return float(on[np.argmin(k)]) if len(on) and k.min() <= tol else float(t)

    scores = {}
    hx = d.parent / "_tmp" / (it["id"] + "_thrux.krn")
    hx.parent.mkdir(parents=True, exist_ok=True)
    has_list = sp.suffix == ".krn" and humdrum_expand(sp, hx)
    for expand in (False, True):
        try:
            if expand and has_list:
                scores[expand] = c2.load_score(hx, False, it["excerpt"].get("insert_time_signature"))
            else:
                scores[expand] = c2.load_score(sp, expand, it["excerpt"].get("insert_time_signature"))
        except Exception as e:  # noqa: BLE001
            print(f"[E] {it['id']} : variante reprises={'dépliées' if expand else 'telles quelles'} "
                  f"impossible : {e!r}"[:300], flush=True)
    if not scores:
        raise RuntimeError("aucune variante de partition exploitable")
    for prefix_s in (120.0, 240.0):   # préfixe plus long si la coupe tombe en bout de préfixe aligné
        variants = {}
        for expand, sc in scores.items():
            try:
                variants[expand] = _variant(sc, it, perf_w, a0, a1, prefix_s)
            except Exception as e:  # noqa: BLE001
                print(f"[E] {it['id']} : alignement impossible ({e!r})"[:300], flush=True)
        if not variants:
            raise RuntimeError("aucun alignement")
        expand = min(variants, key=lambda k: variants[k]["cost"])
        if it["excerpt"].get("expand_repeats") is not None:
            expand = bool(it["excerpt"]["expand_repeats"])
        v = variants[expand]
        minfo, spq, fmap = v["minfo"], v["spq"], v["fmap"]
        starts = [m["offset"] * spq for m in minfo[:v["max_m"]]] + \
                 [(minfo[v["max_m"] - 1]["offset"] + minfo[v["max_m"] - 1]["ql"]) * spq]
        t_first = snap(float(fmap(v["notes"][0][0])), 0.5)
        t0 = max(a0, t_first - 0.3)
        best = None
        for k in range(1, v["max_m"] - 1):     # on garde au moins une mesure alignée après la coupe
            dur = float(fmap(starts[k])) - t0
            if dur > mx:
                break
            if dur >= mn and (best is None or abs(dur - tgt) < abs(best[1] - tgt)):
                best = (k, dur)
        if (best and (best[0] < v["max_m"] - 3 or abs(best[1] - tgt) < 3)) or v["max_m"] == len(minfo):
            break
    if it["excerpt"].get("n_measures"):
        K = int(it["excerpt"]["n_measures"])
    elif best:
        K = best[0]
    else:
        raise RuntimeError(f"pas de coupe de {mn}-{mx} s dans le préfixe aligné ({v['max_m']} mesures)")
    t_end = snap(float(fmap(starts[K]))) - 0.03
    wav = prepare.fetch_maestro_wav(rec["audio_filename"])
    d.mkdir(parents=True, exist_ok=True)
    dur = prepare.crop_audio(wav, d / "audio.wav", t0, t_end)
    prepare.crop_midi(pm, t0, t_end).write(str(d / "ref_perf.mid"))
    sinfo = c2.excerpt_xml(v["s"], K, d / "ref_score.musicxml")
    if sinfo["n_parts"] != 2:
        sinfo["n_parts_source"] = two_staves(d / "ref_score.musicxml")
        sinfo["n_parts"] = 2
    n_score = len(c2.score_notes(v["s"], starts[K] / spq, spq))
    n_perf = int(sum(1 for x in perf_w if t0 <= x[0] < t_end))
    # contrôle d'alignement : part des notes de partition (temps alignés) retrouvées dans le jeu (même hauteur, ±250 ms)
    sn = [(float(fmap(a)), p_) for a, b_, p_ in v["notes"] if a < starts[K]]
    byp: dict[int, np.ndarray] = {}
    for a, b_, p_ in perf_w:
        byp.setdefault(p_, []).append(a)
    byp = {k: np.array(x) for k, x in byp.items()}
    hit = sum(1 for t, p_ in sn if p_ in byp and np.abs(byp[p_] - t).min() <= 0.25)
    align_match = hit / max(len(sn), 1)
    meta = {"id": it["id"], "work": it["work"], "audio": str(d / "audio.wav"),
            "ref_perf_midi": str(d / "ref_perf.mid"), "ref_score": str(d / "ref_score.musicxml"),
            "t_start": t0, "t_end": t_end, "duration": dur, "expand_repeats": expand,
            "dtw_cost": v["cost"], "dtw_cost_other": {str(k): vv["cost"] for k, vv in variants.items()},
            "n_notes_score": n_score, "n_notes_perf": n_perf, "note_ratio": n_perf / max(n_score, 1),
            "align_match": align_match,
            **sinfo, "audio_sha256": c2._hash(d / "audio.wav", "sha256")}
    save_json(mj, meta)
    print(f"[E] {it['id']} : {K} mesures, {dur:.1f} s, reprises {'dépliées' if expand else 'non'}, "
          f"coût {v['cost']:.3f}, notes jeu/partition {meta['note_ratio']:.2f}, "
          f"appariement {align_match:.2f}", flush=True)
    return meta


def prepare_all(force: bool = False) -> list[dict]:
    out = []
    for it in manifest()["items"]:
        if it.get("exclude"):
            print(f"[E] {it['id']} : exclu ({it['exclude'][:80]}…)", flush=True)
            continue
        try:
            out.append({**it, "prep": prepare_item(it, force)})
        except Exception as e:  # noqa: BLE001
            print(f"[E] {it['id']} : ÉCHEC de préparation : {e!r}"[:400], flush=True)
    cols = ["t_start", "t_end", "duration", "n_measures", "time_signature", "key_sharps", "pickup",
            "expand_repeats", "dtw_cost", "note_ratio", "align_match", "audio_sha256"]
    pd.DataFrame([{"id": it["id"], **{c: it["prep"].get(c) for c in cols}} for it in out]).to_csv(
        RESULTS / "e_excerpts.csv", index=False)
    return out


def items(prepared_only: bool = True) -> list[dict]:
    out = []
    for it in manifest()["items"]:
        p = load_json(E_DATA / it["id"] / "meta.json")
        if p is None and prepared_only:
            continue
        if it.get("exclude"):
            continue
        out.append({**it, "prep": p})
    return out


# ---------------------------------------------------------------------------- systèmes
def run_systems(systems: list[str], force: bool = False) -> None:
    from systems import run_p2s, run_rubato
    for it in items():
        p = it["prep"]
        if "p2s" in systems or "p2s_keyauth" in systems:
            print(f"[E p2s] {it['id']}", flush=True)
            r = run_p2s(p["audio"], E_RUNS / "p2s" / it["id"], stage="score", force=force)
            perf = E_RUNS / "p2s" / it["id"] / "performance.mid"
            if "p2s_keyauth" in systems and r.get("returncode") == 0 and perf.exists():
                print(f"[E p2s --key-authors] {it['id']}", flush=True)
                run_p2s(p["audio"], E_RUNS / "p2s_keyauth" / it["id"], stage="score", midi=str(perf),
                        force=force, extra=["--key-authors"])
        if "rubato" in systems:
            print(f"[E rubato] {it['id']}", flush=True)
            run_rubato(p["audio"], E_RUNS / "rubato" / it["id"], "score", force)


# ---------------------------------------------------------------------------- évaluation
def _eval_one(args) -> dict:
    import metrics
    from meter_v4 import _cached, _guarded
    system, it = args
    p = it["prep"]
    d = E_RUNS / system / it["id"]
    est = d / "score.musicxml"
    row = {"system": system, "id": it["id"], "work": it["work"], "period": it["period"],
           "split": it["recording"]["split"], "score_source": it["score"]["source"],
           "duration": p["duration"], "ref_measures": p["n_measures"]}
    br = load_json(d / ("run_score.json" if system == "rubato" else "bench_run.json"), {}) or {}
    row["wall_s"] = br.get("wall_s")
    if not est.exists():
        row["status"] = "absent"
        return row
    row["status"] = "ok"
    ref = p["ref_score"]
    row.update({k: v for k, v in _cached(est, "omrned", lambda: _guarded(lambda: metrics.omr_ned(est, ref), 6.0,
                                                                          1800)).items() if k != "omr_detail"})
    row.update(_cached(est, "mv2h", lambda: metrics.mv2h(est, ref, timeout=600)))
    row.update(_cached(est, "muster", lambda: _guarded(lambda: metrics.muster(est, ref), 4.0, 900)))
    row.update(_cached(est, "spell", lambda: metrics.spelling(est, ref)))
    ref_pres = _cached(Path(ref), "refpres", lambda: metrics.presentation(ref, p))
    ref_meta = {**p, "time_signature": ref_pres["time_signature"], "key_sharps": ref_pres["key_sharps"]}
    pres = _cached(est, "pres", lambda: metrics.presentation(est, ref_meta))
    sc = metrics.presentation_score(pres, ref_pres)
    row.update({f"chk_{k}": v for k, v in sc["checks"].items()})
    row["checks_passed"] = sc["checks_passed"]
    row["ref_ts"], row["out_ts"] = ref_pres.get("time_signature"), pres.get("time_signature")
    row["ref_key"], row["out_key"] = ref_pres.get("key_sharps"), pres.get("key_sharps")
    row["out_measures"] = pres.get("n_measures")
    row["ts_ok"] = bool(pres.get("ts_ok"))
    row["ts_bar_equiv"] = bool(pres.get("ts_bar_equiv"))
    row["key_ok"] = bool(pres.get("key_ok"))
    row["measures_ok"] = abs((pres.get("measure_ratio") or 0) - 1) <= 0.10
    perf = d / "performance.mid"
    if system != "rubato" and perf.exists():
        row.update({f"note_{k}": v for k, v in _cached(perf, "notes", lambda: metrics.note_metrics(
            p["ref_perf_midi"], perf)).items() if isinstance(v, (int, float))})
    return row


def evaluate(systems: list[str]) -> pd.DataFrame:
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(s, it) for s in systems for it in items()]
    with ProcessPoolExecutor(int(os.environ.get("BENCH_E_EVAL_PROCS", "1"))) as ex:
        rows = list(ex.map(_eval_one, jobs))
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / "bench_E.csv", index=False)
    print(f"[E] {len(df)} lignes -> {RESULTS / 'bench_E.csv'}")
    return df


# ---------------------------------------------------------------------------- rapport
METRICS = [("omr_ned", "OMR-NED ↓", 3), ("omr_ned_notes", "OMR-NED notes ↓", 3), ("mv2h", "MV2H ↑", 3),
           ("muster_newmean", "MUSTER % ↓", 1), ("spell_acc", "orthographe ↑", 3), ("ts_ok", "chiffrage ↑", 2),
           ("key_ok", "armure ↑", 2), ("measures_ok", "nb mesures ±10 % ↑", 2), ("checks_passed", "vérif. /10 ↑", 1)]


def cluster_boot(df: pd.DataFrame, col: str, n: int = 10000, seed: int = 0) -> tuple[float, float, float]:
    """Moyenne et IC 95 % percentile ; rééchantillonnage des œuvres (les extraits d'une même œuvre restent ensemble)."""
    d = df[["work", col]].dropna()
    if d.empty:
        return (np.nan, np.nan, np.nan)
    g = d.groupby("work")[col].agg(["sum", "count"])
    s, c = g["sum"].to_numpy(float), g["count"].to_numpy(float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(g), size=(n, len(g)))
    bs = s[idx].sum(1) / c[idx].sum(1)
    return (float(d[col].astype(float).mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)))


def paired(df: pd.DataFrame, a: str, b: str, col: str) -> dict:
    x = df[df.system == a].set_index("id")[[col, "work"]]
    y = df[df.system == b].set_index("id")[[col]]
    j = x.join(y, rsuffix="_b").dropna()
    if j.empty:
        return {}
    j["diff"] = j[col].astype(float) - j[col + "_b"].astype(float)
    m, lo, hi = cluster_boot(j.reset_index(), "diff")
    return {"n": len(j), "diff": m, "lo": lo, "hi": hi, "a_better": int((j["diff"] < 0).sum()),
            "b_better": int((j["diff"] > 0).sum()), "ties": int((j["diff"] == 0).sum())}


def fmt(v, nd=3):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    return f"{v:.{nd}f}".replace(".", ",")


def report() -> str:
    df = pd.read_csv(RESULTS / "bench_E.csv")
    ok = df[df.status == "ok"].copy()
    for c in ("ts_ok", "key_ok", "measures_ok"):
        ok[c] = ok[c].astype(float)
    lines = ["# Banc E — tableaux (généré par `bench/e.py report`)", "",
             f"{ok.id.nunique()} extraits, {ok.work.nunique()} œuvres ; IC 95 % : bootstrap par œuvre (10 000 tirages).", "",
             "| système | n | " + " | ".join(lbl for _, lbl, _ in METRICS) + " |",
             "|---|---|" + "---|" * len(METRICS)]
    for s in SYSTEMS:
        d = ok[ok.system == s]
        if d.empty:
            continue
        cells = []
        for col, _, nd in METRICS:
            m, lo, hi = cluster_boot(d, col)
            cells.append(f"{fmt(m, nd)} [{fmt(lo, nd)} ; {fmt(hi, nd)}]")
        lines.append(f"| {s} | {len(d)} | " + " | ".join(cells) + " |")
    lines += ["", "Écarts appariés (a − b, IC 95 % par œuvre ; « a mieux » compte les extraits où a est meilleur "
              "pour une métrique ↓, inversé pour ↑) :", "",
              "| comparaison | métrique | n | écart [IC 95 %] | a mieux / b mieux / égal |", "|---|---|---|---|---|"]
    for a, b in (("p2s", "rubato"), ("p2s_keyauth", "rubato"), ("p2s_keyauth", "p2s")):
        for col, lbl, nd in METRICS[:5] + [METRICS[6]]:
            r = paired(ok, a, b, col)
            if not r:
                continue
            up = "↑" in lbl
            ab, bb = (r["b_better"], r["a_better"]) if up else (r["a_better"], r["b_better"])
            lines.append(f"| {a} − {b} | {lbl} | {r['n']} | {fmt(r['diff'], nd)} [{fmt(r['lo'], nd)} ; "
                         f"{fmt(r['hi'], nd)}] | {ab} / {bb} / {r['ties']} |")
    lines += ["", "Par période (OMR-NED moyen) :", "", "| période | " + " | ".join(SYSTEMS) + " |",
              "|---|" + "---|" * len(SYSTEMS)]
    for per, d in ok.groupby("period"):
        lines.append(f"| {per} ({d.id.nunique()}) | " + " | ".join(
            fmt(d[d.system == s].omr_ned.mean()) for s in SYSTEMS) + " |")
    lines += ["", "Par extrait (OMR-NED ; chiffrage sortie/réf. ; armure sortie/réf.) :", "",
              "| extrait | " + " | ".join(SYSTEMS) + " | réf. chiffrage / armure |", "|---|" + "---|" * (len(SYSTEMS) + 1)]
    for iid, d in ok.groupby("id"):
        cells = []
        for s in SYSTEMS:
            r = d[d.system == s]
            cells.append("–" if r.empty else f"{fmt(r.omr_ned.iloc[0])} ({r.out_ts.iloc[0]}, {r.out_key.iloc[0]})")
        r0 = d.iloc[0]
        lines.append(f"| {iid} | " + " | ".join(cells) + f" | {r0.ref_ts} / {r0.ref_key} |")
    nt = ok[(ok.system == "p2s")]
    if "note_onset_f1" in nt:
        m, lo, hi = cluster_boot(nt, "note_onset_f1")
        lines += ["", f"Transkun (notes, contre le MIDI de jeu MAESTRO) : F1 attaque {fmt(m)} [{fmt(lo)} ; {fmt(hi)}]."]
    txt = "\n".join(lines) + "\n"
    (RESULTS / "tableaux_E.md").write_text(txt)
    print(txt)
    return txt


def main(step: str = "all", systems: list[str] | None = None, force: bool = False) -> None:
    systems = systems or SYSTEMS
    if step in ("all", "check"):
        check()
    if step in ("all", "prepare"):
        prepare_all(force)
    if step in ("all", "systems"):
        run_systems(systems, force)
    if step in ("all", "eval"):
        evaluate([s for s in SYSTEMS if s in systems or step == "eval"])
    if step in ("all", "eval", "report"):
        report()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("step", nargs="?", default="all")
    ap.add_argument("--systems", default=",".join(SYSTEMS))
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    main(a.step, a.systems.split(","), a.force)
