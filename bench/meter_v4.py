"""v4 : décision de mesure graduée et phase du premier temps (option `--meter-robust`).

    .venv/bin/python bench/meter_v4.py diag            # diagnostic : DuET, Beat This!, Explore This! vs vérité
    .venv/bin/python bench/meter_v4.py run [--groups=nonvu,c1,c2,bvu] [--workers=3] [--force]
    .venv/bin/python bench/meter_v4.py bars            # temps des barres sorties (F barres)
    .venv-bench/bin/python bench/meter_v4.py eval      # OMR-NED, MV2H, MUSTER, présentation
    .venv-bench/bin/python bench/meter_v4.py report    # bench/results/meter_v4_*.md / .csv

« avant » = sorties existantes de la chaîne par défaut (banc C1 `data/bench_runs/p2s_c1`, C2
`data/bench_runs/p2s_c2`, extraits longs propres `data/bench_global/runs/base/Lpropre`) ;
« après » = même audio et même MIDI de jeu, étape partition relancée avec `--meter-robust`
(`data/bench_v4/runs/`). P2S_THREADS=2, P2S_DUET_THREADS=1.

Groupes :
- `nonvu` : œuvres du test de DuET (non vues) : Beethoven op. 14/2 (B04) et T01-T03 (30 s, banc C1
  propre), plus les 10 extraits longs propres du rapport v3 (Lpropre, MIDI de référence ASAP) ;
- `c1`    : BWV 858 (B02), op. 10/1 (B03), op. 14/2 (B04), T01-T03 sous smartphone fort, grande salle,
  piano droit et codec YouTube 128 ;
- `c2`    : les 8 enregistrements réels ;
- `bvu`   : les 11 autres extraits du banc B (vus par DuET), audio propre : non-régression.
Beat This! et Explore This! ont tous deux été entraînés sur des données qui comprennent ASAP : sur
les groupes `nonvu`, `c1` et `bvu`, leurs temps sont optimistes (aucune œuvre n'est « non vue » pour eux).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ASAP, DATA, RESULTS, ROOT, RUNS, load_json, save_json  # noqa: E402

V4 = DATA / "bench_v4"
V4RUNS = V4 / "runs"
PY = ROOT / ".venv" / "bin" / "python"
C1R, C2R = RUNS / "p2s_c1", RUNS / "p2s_c2"
GBASE = DATA / "bench_global" / "runs" / "base" / "Lpropre"
C1_CONDS = ["phone_heavy", "reverb_hall", "upright", "codec_yt128"]
C1_IDS = ["B02_Bach_Fugue_bwv_858", "B03_Beethoven_Piano_Sonatas_5-1", "B04_Beethoven_Piano_Sonatas_10-1",
          "T01_Schubert_Impromptu_op.90_D.899_1", "T02_Debussy_Images_Book_1_1_Reflets_dans_lEau",
          "T03_Rachmaninoff_Preludes_op_23_4"]
UNSEEN_30 = ["B04_Beethoven_Piano_Sonatas_10-1"] + C1_IDS[3:]
GROUPS = ("nonvu", "c1", "c2", "bvu")


# ============================================================================ vérité
def _b_meta(iid: str) -> dict:
    for p in (DATA / "bench" / "B" / iid / "meta.json",
              DATA / "bench_c" / "Btest" / "B" / iid.replace("T0", "B0") / "meta.json"):
        if p.exists():
            return load_json(p)
    # T01-T03 : dossiers Btest numérotés B01-B03
    raise FileNotFoundError(iid)


def _truth_b(m: dict) -> list[float]:
    """Premiers temps (s) de l'extrait B : annotations ASAP (le dernier = fin de l'extrait)."""
    return [float(x) for x in m.get("downbeats", [])[:-1]]


def _truth_lpropre(m: dict) -> list[float]:
    ann = json.loads((ASAP / "asap_annotations.json").read_text())[m["asap_perf"]]
    return [float(x) for x in ann["performance_downbeats"] if 0 <= float(x) < m["t_end"] - 0.05]


def _truth_c2(d: Path) -> list[float]:
    """Barres de la partition de référence ramenées dans le temps de l'enregistrement : chaque note
    de ref_score.musicxml est appariée (même ordre) à sa note de ref_aligned.mid (alignement DTW)."""
    import music21 as m21
    import pretty_midi
    s = m21.converter.parse(str(d / "ref_score.musicxml"))
    st = s.stripTies()
    offs = sorted((float(n.getOffsetInHierarchy(st)), int(p.midi)) for n in st.flatten().notes
                  for p in n.pitches)
    al = sorted((n.start, n.pitch) for n in pretty_midi.PrettyMIDI(str(d / "ref_aligned.mid")).instruments[0].notes)
    if len(offs) != len(al):
        return []
    o = np.array([x[0] for x in offs])
    t = np.array([x[0] for x in al])
    uo, idx = np.unique(o, return_index=True)
    bars = [float(mm.offset) for mm in s.parts[0].getElementsByClass("Measure")]
    return [float(x) for x in np.interp(bars, uo, t[idx])]


# ============================================================================ éléments
def items(groups=GROUPS) -> list[dict]:
    """Liste des cas évalués (avec chemins « avant » et vérité)."""
    out = []
    bmeta = {}

    def bm(iid):
        if iid not in bmeta:
            bmeta[iid] = _b_meta(iid)
        return bmeta[iid]

    def c1item(group, cond, iid):
        d = C1R / cond / "B" / iid
        m = bm(iid)
        return {"group": group, "cond": cond, "id": iid, "avant": str(d), "audio": str(d / "audio.wav"),
                "perf_midi": str(d / "performance.mid"), "ref_score": m["ref_score"],
                "truth_db": _truth_b(m), "meta": {k: m.get(k) for k in ("n_measures", "time_signature",
                                                                       "key_sharps", "pickup")}}
    if "nonvu" in groups:
        for iid in UNSEEN_30:
            out.append(c1item("nonvu", "clean", iid))
        man = json.loads((DATA / "bench_global" / "manifest.json").read_text())
        for it in man["Lpropre"]:
            d = GBASE / it["id"]
            out.append({"group": "nonvu", "cond": "long", "id": it["id"], "avant": str(d),
                        "audio": it["audio"], "perf_midi": it["perf_midi"], "ref_score": it["ref_score"],
                        "truth_db": _truth_lpropre(it),
                        "meta": {k: it.get(k) for k in ("n_measures", "time_signature", "key_sharps", "pickup")}})
    if "c1" in groups:
        for cond in C1_CONDS:
            for iid in C1_IDS:
                out.append(c1item("c1", cond, iid))
    if "c2" in groups:
        for d in sorted(C2R.iterdir()):
            cd = DATA / "bench_c" / "C2" / d.name
            m = load_json(cd / "meta.json")
            out.append({"group": "c2", "cond": "reel", "id": d.name, "avant": str(d),
                        "audio": str(d / "audio.wav"), "perf_midi": str(d / "performance.mid"),
                        "ref_score": m["ref_score"], "truth_db": _truth_c2(cd),
                        "meta": {k: m.get(k) for k in ("n_measures", "time_signature", "key_sharps", "pickup")}})
    if "bvu" in groups:
        for d in sorted((C1R / "clean" / "B").iterdir()):
            if d.name.startswith("B") and d.name not in UNSEEN_30:
                out.append(c1item("bvu", "clean", d.name))
    return out


def key(it) -> str:
    return f"{it['group']}/{it['cond']}/{it['id']}"


# ============================================================================ diagnostic
def _et_cached(it) -> dict:
    from piano2score import meter_robust as M
    p = V4 / "explore" / it["cond"] / f"{it['id']}.json"
    if p.exists():
        return load_json(p)
    r = M.track_explore(Path(it["audio"]))
    save_json(p, r)
    return r


def _beats_per_bar(ts: str) -> int:
    n, d = (int(x) for x in ts.split("/"))
    return n // 3 if d == 8 and n in (6, 9, 12) else n


def _fm(est, ref, tol=0.1) -> float:
    """F-mesure barres / premiers temps de référence (appariement glouton, tolérance en s)."""
    est, ref = np.asarray(est, float), np.asarray(ref, float)
    if len(est) == 0 or len(ref) == 0:
        return 0.0
    used, hit = set(), 0
    for r in ref:
        d = np.abs(est - r)
        j = int(np.argmin(d))
        if d[j] <= tol and j not in used:
            used.add(j)
            hit += 1
    return 0.0 if hit == 0 else 2 * hit / (len(est) + len(ref))


def diag(groups=GROUPS) -> None:
    import pandas as pd
    from duet.midi import read_performance_midi
    from piano2score import globalan as ga
    from piano2score import meter
    rows = []
    for it in items(groups):
        d = Path(it["avant"])
        r = load_json(d / "run.json", {}) or {}
        mi = ((r.get("steps") or {}).get("score") or {}).get("meter") or {}
        bt = load_json(d / "beats.json")
        et = _et_cached(it)
        data = read_performance_midi(it["perf_midi"])
        a_bt = meter.analyse(d / "duet", data["ref_onset"], bt)
        a_et = meter.analyse(d / "duet", data["ref_onset"], et)
        tdb = np.asarray(it["truth_db"])
        ts = it["meta"]["time_signature"] or "4/4"
        tbar = float(np.median(np.diff(tdb))) if len(tdb) > 2 else None
        tbeat = tbar / _beats_per_bar(ts) if tbar else None
        row = {"group": it["group"], "cond": it["cond"], "id": it["id"][:28], "ts": ts,
               "duet_meter": a_bt.get("duet_meter"), "duet_bar_s": a_bt.get("bar_seconds"),
               "truth_bar_s": round(tbar, 3) if tbar else None, "truth_beat_s": round(tbeat, 3) if tbeat else None,
               "actions": ",".join(mi.get("actions") or [])}
        if tbar and a_bt.get("bar_seconds"):
            row["duet_bar_ratio"] = round(a_bt["bar_seconds"] / tbar, 3)
        for name, a, info in (("bt", a_bt, bt), ("et", a_et, et)):
            row[f"{name}_ratio"] = a.get("ratio")
            row[f"{name}_reg"] = a.get("beat_regularity")
            row[f"{name}_beat_s"] = a.get("beat_seconds")
            if tbeat and a.get("beat_seconds"):
                lv = a["beat_seconds"] / tbeat
                row[f"{name}_beat_level"] = round(lv, 2)
            dbs = np.asarray(info["downbeats"])
            if len(dbs) > 2 and tbar:
                row[f"{name}_bar_level"] = round(float(np.median(np.diff(dbs))) / tbar, 2)
            row[f"{name}_dbF"] = round(_fm(dbs, tdb), 3) if len(tdb) else None
        # barres DuET (premier passage) contre la vérité
        try:
            bts, _, _ = ga.duet_bars_seconds(d / "duet", data["ref_onset"])
            row["duet_dbF"] = round(_fm(bts, tdb), 3) if len(tdb) else None
        except Exception:  # noqa: BLE001
            row["duet_dbF"] = None
        rows.append(row)
        print(" ".join(f"{k}={v}" for k, v in row.items() if k in (
            "group", "cond", "id", "duet_bar_ratio", "bt_beat_level", "et_beat_level", "bt_ratio", "et_ratio",
            "bt_dbF", "et_dbF", "duet_dbF")), flush=True)
    df = pd.DataFrame(rows)
    RESULTS.mkdir(parents=True, exist_ok=True)
    df.to_csv(RESULTS / "meter_v4_diag.csv", index=False)
    print(f"-> {RESULTS / 'meter_v4_diag.csv'}")


# ============================================================================ exécution
RUNNER = ROOT / "bench" / "v4_runner.py"


def out_dir(it) -> Path:
    return V4RUNS / it["group"] / it["cond"] / it["id"]


def run(groups=GROUPS, force: bool = False, workers: int = 2) -> None:
    from concurrent.futures import ThreadPoolExecutor
    env = {**os.environ, "P2S_THREADS": "2", "P2S_DUET_THREADS": "1", "P2S_BEAT_THREADS": "2"}

    def one(it):
        out = out_dir(it)
        done = out / "bench_run.json"
        if done.exists() and (out / "score.musicxml").exists() and not force:
            return
        out.mkdir(parents=True, exist_ok=True)
        cmd = ["nice", str(PY), str(RUNNER), it["audio"], it["perf_midi"], str(out), "--robust"]
        t = time.perf_counter()
        with open(out / "log.txt", "w") as log:
            rc = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env).returncode
        save_json(done, {"returncode": rc, "wall_s": round(time.perf_counter() - t, 2), "cmd": cmd})
        print(f"[v4] {key(it)} rc={rc} {time.perf_counter() - t:.0f} s", flush=True)
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, items(groups)))


# ============================================================================ évaluation
def _cached(est: Path, tag: str, fn):
    cache = est.parent / f"eval_{tag}.json"
    if cache.exists() and cache.stat().st_mtime >= est.stat().st_mtime:
        return json.loads(cache.read_text())
    res = fn()
    save_json(cache, res)
    return res


def _guarded(fn, mem_gb: float = 6.0, timeout: int = 1800) -> dict:
    from global_eval import _guarded as g
    return g(fn, mem_gb, timeout)


def muster_metrics(est, ref) -> dict:
    import metrics
    return metrics.muster(est, ref)


def _bar_times_out(d: Path, perf_midi: str) -> list[float] | None:
    """Temps joués (s) des barres de la partition sortie (dossier DuET final, barres finales)."""
    r = load_json(d / "run.json", {}) or {}
    sc = (r.get("steps") or {}).get("score") or {}
    mi = sc.get("meter") or {}
    rb = (mi.get("robust") or {}).get("bars_s")
    if rb is not None:
        return rb
    try:
        from duet.midi import read_performance_midi
        from piano2score import globalan as ga
        from piano2score import meter
        from piano2score.score import _load_score_npz
        final = Path(sc.get("duet_dir") or (d / "duet"))
        f = float(mi.get("f_used") or 1.0)
        mid = mi.get("final_mid") or perf_midi
        if final.name == "stretch" and not mi.get("f_used"):      # exécutions v2 : clés absentes
            f = float((mi.get("stretch") or {}).get("factor") or 1.0)
            mid = str(final.parent / "performance.stretched.mid")
        data = read_performance_midi(mid)
        bars = None
        if mi.get("regroup"):
            s = meter.regroup_score(_load_score_npz(final), mi["regroup"])
            bars = (s.bar_starts, s.meters)
        t, _, _ = ga.duet_bars_seconds(final, data["ref_onset"], scale=f, bars=bars)
        return [float(x) for x in t]
    except Exception:  # noqa: BLE001
        return None


def _same_xml(a: Path, b: Path) -> bool:
    """Même partition (hors titre, date et logiciel d'encodage)."""
    import re
    pat = re.compile(r"<(work-title|movement-title|encoding-date|software|creator)[^>]*>.*?</\1>")
    return pat.sub("", a.read_text(encoding="utf-8")) == pat.sub("", b.read_text(encoding="utf-8"))


def evaluate(groups=GROUPS) -> None:
    import pandas as pd
    import metrics
    rows = []
    refp = {}
    for it in items(groups):
        if it["ref_score"] not in refp:
            refp[it["ref_score"]] = _cached(Path(it["ref_score"]), "refpres",
                                            lambda: metrics.presentation(it["ref_score"], it["meta"]))
        rp = refp[it["ref_score"]]
        prev = None
        for variant, d in (("avant", Path(it["avant"])), ("apres", out_dir(it))):
            est = d / "score.musicxml"
            if not est.exists():
                continue
            if variant == "apres" and prev is not None and _same_xml(est, Path(it["avant"]) / "score.musicxml"):
                row = {**prev, "variant": "apres", "identical": True}
                r = load_json(d / "run.json", {}) or {}
                mi = (((r.get("steps") or {}).get("score") or {}).get("meter") or {})
                rb = mi.get("robust") or {}
                row["level_status"] = (rb.get("level") or {}).get("status")
                row["phase_status"] = (rb.get("phase") or {}).get("status")
                rows.append(row)
                continue
            print(f"  éval {variant} {key(it)}", flush=True)
            row = {"group": it["group"], "cond": it["cond"], "id": it["id"], "variant": variant,
                   "ref_measures": it["meta"]["n_measures"], "ref_ts": rp.get("time_signature")}
            row.update(_cached(est, "omrned", lambda: _guarded(lambda: metrics.omr_ned(est, it["ref_score"]))))
            row.update(_cached(est, "mv2h", lambda: metrics.mv2h(est, it["ref_score"], timeout=600)))
            row.update(_cached(est, "muster", lambda: _guarded(lambda: muster_metrics(est, it["ref_score"]),
                                                               3.0, 600)))
            ref_meta = {**it["meta"], "time_signature": rp["time_signature"], "key_sharps": rp["key_sharps"]}
            pres = _cached(est, "pres", lambda: metrics.presentation(est, ref_meta))
            row["out_measures"] = pres.get("n_measures")
            row["out_ts"] = pres.get("time_signature")
            row["ts_ok"] = bool(pres.get("ts_ok"))
            row["measures_ok"] = abs((pres.get("measure_ratio") or 0) - 1) <= 0.10
            bt = (load_json(d / "eval_bartimes.json", {}) or {}).get("bars_s")
            row["dbF"] = round(_fm(bt, it["truth_db"]), 3) if bt and it["truth_db"] else None
            r = load_json(d / "run.json", {}) or {}
            mi = (((r.get("steps") or {}).get("score") or {}).get("meter") or {})
            row["actions"] = ",".join(mi.get("actions") or [])
            rb = mi.get("robust") or {}
            row["level_status"] = (rb.get("level") or {}).get("status")
            row["phase_status"] = (rb.get("phase") or {}).get("status")
            rows.append(row)
            prev = row
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / "meter_v4_eval.csv", index=False)
    print(f"{len(df)} lignes -> {RESULTS / 'meter_v4_eval.csv'}")


def bars(groups=GROUPS) -> None:
    """Temps des barres des partitions sorties (environnement .venv : piano2score + DuET)."""
    for it in items(groups):
        for d in (Path(it["avant"]), out_dir(it)):
            if (d / "score.musicxml").exists():
                save_json(d / "eval_bartimes.json", {"bars_s": _bar_times_out(d, it["perf_midi"])})


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "diag"
    args = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
    gs = tuple(args.get("--groups", ",".join(GROUPS)).split(","))
    if cmd == "diag":
        diag(gs)
    elif cmd == "run":
        run(gs, force="--force" in sys.argv, workers=int(args.get("--workers", "2")))
    elif cmd == "bars":
        bars(gs)
    elif cmd == "eval":
        evaluate(gs)
    elif cmd == "report":
        import meter_v4_report
        meter_v4_report.main()
