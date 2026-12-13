"""Évaluation de l'analyse globale (option `--global-analysis`) : banc B court et banc B long.

Trois jeux d'entrées, chaque variante tournant sur **exactement les mêmes entrées** :
- `B30`   : les 12 extraits de 30 s du banc B (MIDI Transkun de l'exécution `p2s`, audio de l'extrait) ;
- `Lvu`   : les 12 mêmes œuvres, extraits longs (≈ 100 s, ou la pièce si plus courte, arrêt avant
            toute reprise), MIDI de jeu de référence ASAP + audio MAESTRO (Beat This!) ;
            œuvres « vues » par DuET à l'entraînement (sauf Beethoven op. 14/2) ;
- `Lpropre` : œuvres du test de DuET (= test de MIDI2ScoreTransformer, docs/recherche/04-duet-lecture.md §2.5)
            ayant un audio MAESTRO, mêmes règles d'extrait ;
- `Lentier` : pièce entière (Schubert D899/4 sans reprise), pour l'armure de référence.

Variantes : `base` (chaîne par défaut, option désactivée), `global` (--global-analysis),
`keycfg` (configuration d'armure des auteurs de DuET, key_switch=20, key_model_cost=0.025),
`global_keycfg` (les deux).

    .venv-bench/bin/python bench/global_eval.py prepare
    .venv-bench/bin/python bench/global_eval.py run [--sets B30,Lvu,...] [--variants base,global]
    .venv-bench/bin/python bench/global_eval.py eval
    .venv-bench/bin/python bench/global_eval.py report

Sorties : data/bench_global/ (données et exécutions, hors git) ; bench/results/global_*.csv / .md.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ASAP, BENCH_DATA, DATA, RESULTS, ROOT, RUNS, load_json, save_json, slug  # noqa: E402

GDATA = DATA / "bench_global"
GRUNS = GDATA / "runs"
PY = ROOT / ".venv" / "bin" / "python"
RUNNER = ROOT / "bench" / "global_runner.py"
LONG_TARGET, LONG_MAX, LONG_MIN = 100.0, 120.0, 64.0
VARIANTS = {"base": [], "global": ["--global"], "keycfg": ["--keycfg"],
            "global_keycfg": ["--global", "--keycfg"]}

# œuvres de test de DuET (MIDI2ScoreTransformer TEST_PIECE_IDS) avec audio MAESTRO, une interprétation
CLEAN_PERFS = [
    "Beethoven/Piano_Sonatas/10-1/Hou02M.mid",
    "Schubert/Impromptu_op.90_D.899/1/Duepree08M.mid",
    "Debussy/Images_Book_1/1_Reflets_dans_lEau/Kleisen11M.mid",
    "Rachmaninoff/Preludes_op_23/4/ChenGuang12M.mid",
    "Bach/Fugue/bwv_846/Shi05M.mid",
    "Chopin/Ballades/1/Zhou06M.mid",
    "Haydn/Keyboard_Sonatas/31-1/Song05M.mid",
    "Liszt/Annees_de_pelerinage_2/1_Gondoliera/LeungM08M.mid",
    "Mozart/Piano_Sonatas/12-1/MunA03M.mid",
    "Schumann/Arabeske/Min09M.mid",
    "Scriabin/Etudes_op_8/11/Shi08M.mid",
]
WHOLE_PERFS = ["Schubert/Impromptu_op.90_D.899/4_no_repeat/Huang10M.mid"]


# ============================================================================ préparation
def prepare_item(perf: str, iid: str, out: Path, target: float, vmax: float) -> dict | None:
    """Extrait long : comme prepare.prepare_b, avec une autre durée (coupe sur une barre ASAP)."""
    import numpy as np
    import pandas as pd
    import pretty_midi
    from prepare import crop_audio, crop_midi, excerpt_score, fetch_maestro_wav, maestro_meta, maestro_midi

    if (out / "meta.json").exists():
        return json.loads((out / "meta.json").read_text())
    meta_asap = pd.read_csv(ASAP / "metadata.csv").set_index("midi_performance")
    m = maestro_meta().set_index("audio_filename")
    ann = json.loads((ASAP / "asap_annotations.json").read_text())
    row = meta_asap.loc[perf]
    if isinstance(row.maestro_audio_performance, float):
        print(f"  {perf} : pas d'audio MAESTRO", flush=True)
        return None
    audio_rel = row.maestro_audio_performance.replace("{maestro}/", "")
    start = 0.0 if pd.isna(row.start) else float(row.start)
    a = ann[perf]
    dbs, smap = a["performance_downbeats"], a["downbeats_score_map"]
    offset = smap[0]
    best_k = None
    for k in range(1, len(dbs)):
        if list(smap[:k + 1]) != list(range(offset, offset + k + 1)):
            break
        if dbs[k] > vmax:
            break
        if best_k is None or abs(dbs[k] - target) < abs(dbs[best_k] - target):
            best_k = k
    if best_k is None:
        return None
    out.mkdir(parents=True, exist_ok=True)
    # music21 échoue parfois à exporter un recadrage (voix liées) : on recule d'une mesure
    for k in range(best_k, max(best_k - 8, 0), -1):
        try:
            sinfo = excerpt_score(ASAP / row.xml_score, offset + k, out / "ref_score.musicxml")
            best_k = k
            break
        except Exception as exc:  # noqa: BLE001
            print(f"  export de la référence à {offset + k} mesures impossible : {exc!r}"[:200], flush=True)
    else:
        return None
    t_end = float(dbs[best_k]) - 0.03
    n_meas = offset + best_k
    print(f"[prep] {iid} : {n_meas} mesures, {t_end:.1f} s", flush=True)
    wav = fetch_maestro_wav(audio_rel)
    pm = pretty_midi.PrettyMIDI(str(ASAP / perf))
    mm = maestro_midi(m.loc[audio_rel].midi_filename)
    on_m = np.array(sorted(n.start for i in mm.instruments for n in i.notes))
    on_a = np.array(sorted(n.start for i in pm.instruments for n in i.notes))[:30]
    best = (-1, start)
    for c in on_m[(on_m >= start - 3) & (on_m <= start + 3)]:
        sh = c - on_a[0]
        hits = sum(np.min(np.abs(on_m - (x + sh))) < 0.005 for x in on_a)
        if hits > best[0]:
            best = (hits, sh)
    shift = float(best[1])
    dur = crop_audio(wav, out / "audio.wav", shift, shift + t_end)
    crop_midi(pm, 0.0, t_end).write(str(out / "ref_perf.mid"))
    meta = {"id": iid, "asap_perf": perf, "composer": row.composer, "title": row.title,
            "audio_filename": audio_rel, "maestro_shift": shift, "t_end": t_end, "duration": dur,
            "audio": str(out / "audio.wav"), "ref_perf_midi": str(out / "ref_perf.mid"),
            "ref_score": str(out / "ref_score.musicxml"), **sinfo,
            "ref_key_annot": a["perf_key_signatures"], "ref_ts_annot": a["perf_time_signatures"],
            "partial_reason": None if t_end >= LONG_MIN or best_k == len(dbs) - 1 else "reprise avant 64 s"}
    save_json(out / "meta.json", meta)
    return meta


def prepare() -> None:
    man = json.loads((BENCH_DATA / "manifest.json").read_text())
    sets: dict = {"B30": [], "Lvu": [], "Lpropre": [], "Lentier": []}
    for it in man["B"]:
        sets["B30"].append({**it, "perf_midi": str(RUNS / "p2s" / "B" / it["id"] / "performance.mid"),
                            "set": "B30"})
    for it in man["B"]:
        lid = "L" + it["id"]
        meta = prepare_item(it["asap_perf"], lid, GDATA / "Lvu" / lid, LONG_TARGET, LONG_MAX)
        if meta:
            sets["Lvu"].append({**meta, "perf_midi": meta["ref_perf_midi"], "set": "Lvu"})
    for i, perf in enumerate(CLEAN_PERFS, 1):
        lid = f"P{i:02d}_" + "_".join(slug(perf).split("__")[:-1])
        meta = prepare_item(perf, lid, GDATA / "Lpropre" / lid, LONG_TARGET, LONG_MAX)
        if meta:
            sets["Lpropre"].append({**meta, "perf_midi": meta["ref_perf_midi"], "set": "Lpropre"})
    for perf in WHOLE_PERFS:
        lid = "E_" + "_".join(slug(perf).split("__")[:-1])
        meta = prepare_item(perf, lid, GDATA / "Lentier" / lid, 1e9, 1e9)
        if meta:
            sets["Lentier"].append({**meta, "perf_midi": meta["ref_perf_midi"], "set": "Lentier"})
    save_json(GDATA / "manifest.json", sets)
    print({k: len(v) for k, v in sets.items()})


# ============================================================================ exécutions
def run(sets: list[str], variants: list[str], force: bool = False) -> None:
    man = json.loads((GDATA / "manifest.json").read_text())
    env = {**os.environ, "P2S_THREADS": os.environ.get("P2S_THREADS", "2"),
           "P2S_DUET_THREADS": os.environ.get("P2S_DUET_THREADS", "1")}
    for s in sets:
        for it in man[s]:
            for v in variants:
                out = GRUNS / v / s / it["id"]
                done = out / "bench_run.json"
                if done.exists() and (out / "score.musicxml").exists() and not force:
                    continue
                out.mkdir(parents=True, exist_ok=True)
                cmd = ["nice", str(PY), str(RUNNER), it["audio"], it["perf_midi"], str(out)] + VARIANTS[v]
                print(f"[{v}] {s} {it['id']}", flush=True)
                t = time.perf_counter()
                with open(out / "log.txt", "w") as log:
                    rc = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env).returncode
                save_json(done, {"returncode": rc, "wall_s": round(time.perf_counter() - t, 2),
                                 "cmd": cmd})


# ============================================================================ évaluation
def _cached(est: Path, tag: str, fn):
    cache = est.parent / f"eval_{tag}.json"
    if cache.exists() and cache.stat().st_mtime >= est.stat().st_mtime:
        return json.loads(cache.read_text())
    res = fn()
    save_json(cache, res)
    return res


def _guarded(fn, mem_gb: float = 5.0, timeout: int = 1800) -> dict:
    """Exécute fn() dans un processus fils limité en mémoire (musicdiff dépasse 14 Go sur les
    partitions longues) ; en cas d'échec, renvoie {"guard_error": …}."""
    import multiprocessing as mp
    import resource

    def child(q):
        lim = int(mem_gb * 2**30)
        resource.setrlimit(resource.RLIMIT_AS, (lim, lim))
        try:
            q.put(fn())
        except BaseException as e:  # noqa: BLE001
            q.put({"guard_error": repr(e)[:200]})

    ctx = mp.get_context("fork")
    q = ctx.Queue()
    pr = ctx.Process(target=child, args=(q,))
    pr.start()
    try:
        res = q.get(timeout=timeout)
    except Exception:  # noqa: BLE001
        res = {"guard_error": "timeout ou mémoire"}
    pr.join(5)
    if pr.is_alive():
        pr.kill()
    return res


def key_agreement(est, ref) -> float | None:
    """Part des mesures dont l'armure est celle de la référence à la même position relative."""
    import music21 as m21

    def seq(x):
        s = m21.converter.parse(str(x))
        cur, out = 0, []
        for m in s.parts[0].getElementsByClass(m21.stream.Measure):
            if m.keySignature is not None:
                cur = m.keySignature.sharps
            out.append(cur)
        return out
    a, b = seq(est), seq(ref)
    if not a or not b:
        return None
    return sum(a[int(i * len(a) / len(b))] == b[i] for i in range(len(b))) / len(b)


def evaluate(only_sets=None) -> None:
    import pandas as pd
    import metrics

    man = json.loads((GDATA / "manifest.json").read_text())
    rows = []
    for s, items in man.items():
        if only_sets and s not in only_sets:
            continue
        for it in items:
            rp = _cached(Path(it["ref_score"]), "refpres", lambda: metrics.presentation(it["ref_score"], it))
            for v in VARIANTS:
                d = GRUNS / v / s / it["id"]
                est = d / "score.musicxml"
                if not est.exists():
                    continue
                print(f"  éval {v} {s} {it['id']}", flush=True)
                row = {"set": s, "variant": v, "id": it["id"], "ref_measures": it["n_measures"],
                       "ref_ts": rp["time_signature"], "ref_key": rp["key_sharps"],
                       "duration": round(it["duration"], 1)}
                row.update(_cached(est, "omrned", lambda: _guarded(lambda: metrics.omr_ned(est, it["ref_score"]))))
                row.update(_cached(est, "mv2h", lambda: metrics.mv2h(est, it["ref_score"],
                                                                      timeout=600)))
                pres = _cached(est, "pres", lambda: metrics.presentation(est, {**it, **rp}))
                row.update({f"pres_{k}": pres.get(k) for k in ("n_measures", "time_signature",
                                                              "key_sharps", "n_time_sig_changes",
                                                              "n_key_changes")})
                row["key_agree"] = _cached(est, "keyagree", lambda: {"v": key_agreement(est, it["ref_score"])})["v"]
                r = load_json(d / "run.json", {}) or {}
                tim = r.get("timings", {}) or {}
                row["score_s"] = tim.get("score")
                row["beats_s"] = tim.get("beats")
                br = load_json(d / "bench_run.json", {}) or {}
                row["wall_s"] = br.get("wall_s")
                sc = (r.get("steps", {}) or {}).get("score", {}) or {}
                g = (sc.get("global_analysis") or {}).get("meter") or {}
                dec = g.get("decision") or {}
                row["g_action"] = ("redecode-ok" if (dec.get("redecode") or {}).get("accepted") else
                                   "redecode-refusé" if dec.get("redecode") else
                                   "changements-gardés" if dec.get("kept_changes") else None)
                row["g_seconds"] = g.get("seconds")
                kc = ((sc.get("global_analysis") or {}).get("keys") or [{}])[0] or {}
                row["g_key_ref"] = (kc.get("reference") or {}).get("fifths")
                row["g_key_changes"] = len(kc.get("changes") or [])
                rows.append(row)
    df = pd.DataFrame(rows)
    RESULTS.mkdir(parents=True, exist_ok=True)
    df.to_csv(RESULTS / "global_eval.csv", index=False)
    print(f"{len(df)} lignes -> {RESULTS / 'global_eval.csv'}")


def _f(x, nd=3):
    try:
        if x is None or x != x:
            return "–"
        return f"{x:.{nd}f}".replace(".", ",")
    except (TypeError, ValueError):
        return str(x)


SET_TITLES = {"B30": "Banc B, 12 extraits de 30 s (MIDI Transkun + audio), œuvres vues par DuET sauf op. 14/2",
              "Lpropre": "Extraits longs (64–120 s), œuvres du test de DuET (propres), MIDI de référence + audio",
              "Lvu": "Extraits longs (≈ 100 s), 12 œuvres du banc B (vues par DuET), MIDI de référence + audio",
              "Lentier": "Pièce entière (Schubert D899/4, 274 mesures, 400 s), MIDI de référence + audio"}


def report() -> None:
    import pandas as pd

    df = pd.read_csv(RESULTS / "global_eval.csv")
    out = ["# Analyse globale (mesure et armure) : avant / après par pièce", "",
           "Généré par `bench/global_eval.py report` à partir de `global_eval.csv`. « avant » = chaîne par défaut "
           "(option désactivée), « après » = `--global-analysis`, **mêmes entrées**. `keycfg` = configuration "
           "d'armure des auteurs de DuET (key_switch=20, key_model_cost=0,025). Mesures : nombre (référence) ; "
           "armure : quintes dominantes (référence) ; accord d'armure = part des mesures à la bonne armure.", ""]
    for s in ("B30", "Lpropre", "Lvu", "Lentier"):
        d = df[df.set == s]
        if d.empty:
            continue
        out += [f"## {s} — {SET_TITLES[s]}", "",
                "| Extrait | OMR-NED avant → après | MV2H avant → après | Mesures (réf.) | Chiffrage (réf.) | "
                "Armure (réf.) | Accord d'armure | Action globale | Surcoût (s) |",
                "|---|---|---|---|---|---|---|---|---|"]
        piv = {v: d[d.variant == v].set_index("id") for v in VARIANTS}
        b, g = piv["base"], piv["global"]
        for iid in b.index:
            if iid not in g.index:
                continue
            rb, rg = b.loc[iid], g.loc[iid]
            ts = f"{rb.pres_time_signature} → {rg.pres_time_signature} ({rb.ref_ts})" \
                if rb.pres_time_signature != rg.pres_time_signature else f"{rb.pres_time_signature} ({rb.ref_ts})"
            ks = f"{int(rb.pres_key_sharps)} → {int(rg.pres_key_sharps)} ({int(rb.ref_key)})" \
                if rb.pres_key_sharps != rg.pres_key_sharps else f"{int(rb.pres_key_sharps)} ({int(rb.ref_key)})"
            nm = f"{int(rb.pres_n_measures)} → {int(rg.pres_n_measures)} ({int(rb.ref_measures)})" \
                if rb.pres_n_measures != rg.pres_n_measures else f"{int(rb.pres_n_measures)} ({int(rb.ref_measures)})"
            extra = (rg.score_s or 0) - (rb.score_s or 0)
            out.append(f"| {iid} | {_f(rb.omr_ned)} → {_f(rg.omr_ned)} | {_f(rb.mv2h)} → {_f(rg.mv2h)} | {nm} | {ts} | "
                       f"{ks} | {_f(rb.key_agree, 2)} → {_f(rg.key_agree, 2)} | {rg.g_action if isinstance(rg.g_action, str) else '–'} | "
                       f"{_f(extra, 1)} |")
        out += ["", "| Variante | n | OMR-NED ↓ | OMR-NED notes ↓ | MV2H ↑ | MV2H métrique ↑ | MV2H harmonie ↑ | "
                "Chiffrage juste | Armure juste | Mesures ±10 % | Accord d'armure | Temps partition (s) |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        ids = set(b.index)
        for v in VARIANTS:
            x = piv[v]
            x = x[x.index.isin(ids)]
            if x.empty:
                continue
            n = len(x)
            ts_ok = (x.pres_time_signature == x.ref_ts).sum()
            k_ok = (x.pres_key_sharps == x.ref_key).sum()
            m_ok = ((x.pres_n_measures - x.ref_measures).abs() <= 0.1 * x.ref_measures).sum()
            out.append(f"| {v} | {n} | {_f(x.omr_ned.mean())} | {_f(x.omr_ned_notes.mean())} | "
                       f"{_f(x.mv2h.mean())} ({x.mv2h.notna().sum()}) | {_f(x.mv2h_meter.mean())} | "
                       f"{_f(x.mv2h_harmony.mean())} | {ts_ok}/{n} | {k_ok}/{n} | {m_ok}/{n} | "
                       f"{_f(x.key_agree.mean(), 2)} | {_f(x.score_s.mean(), 1)} |")
        out.append("")
    (RESULTS / "global_avant_apres.md").write_text("\n".join(out) + "\n")
    print(RESULTS / "global_avant_apres.md")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    args = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
    sets = args.get("--sets", "B30,Lvu,Lpropre,Lentier").split(",")
    variants = args.get("--variants", ",".join(VARIANTS)).split(",")
    if cmd == "prepare":
        prepare()
    elif cmd == "run":
        run(sets, variants, force="--force" in sys.argv)
    elif cmd == "eval":
        evaluate(sets)
    elif cmd == "report":
        report()
