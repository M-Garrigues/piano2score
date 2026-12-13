"""Banc C1 — audio dégradé avec vérité exacte.

Reprend les extraits des bancs A (10 × 60 s, MIDI de référence MAESTRO) et B (12 × ≈ 30 s, partition ASAP),
leur applique les conditions de `degrade.CONDITIONS` (graines fixes) et mesure la chute de F1 notes (A et B)
et d'OMR-NED / MV2H / vérifications de présentation (B) par type et intensité de dégradation.

Données : data/bench_c/C1/<condition>/<A|B>/<id>/{audio.wav, ref.mid, meta.json} (hors git) ;
sorties : data/bench_runs/p2s_c1/<condition>/<A|B>/<id>/ ; résultats : bench/results/bench_C1.csv.
Sommes de contrôle des audios générés : bench/results/c1_audio_sha256.csv (reproductibilité).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import degrade  # noqa: E402
from common import BENCH_DATA, DATA, RESULTS, RUNS, load_json, save_json  # noqa: E402

C1_DATA = DATA / "bench_c" / "C1"
C1_RUNS = RUNS / "p2s_c1"
UPRIGHT_SFZ = DATA / "c_assets" / "upright-piano-KW" / "UprightPianoKW-20220221.sfz"
UPRIGHT_GIT = "https://github.com/freepats/upright-piano-KW.git"
UPRIGHT_COMMIT = "570f6c60ed2eff67accad3b85d5b452e57a3ad28"
WORKERS = int(os.environ.get("BENCH_C_WORKERS", "2"))

# Œuvres du jeu de TEST de DuET (= œuvres de test de MIDI2ScoreTransformer) avec audio MAESTRO test/val
# (docs/recherche/04-duet-lecture.md §2.5) : 11 des 12 extraits du banc B sont dans l'entraînement de DuET ;
# ces trois extraits (et B04, Beethoven op. 14/2) donnent une lecture C1 sans fuite côté partition.
EXTRA_B_PERFS = [
    "Schubert/Impromptu_op.90_D.899/1/Duepree08M.mid",
    "Debussy/Images_Book_1/1_Reflets_dans_lEau/Kleisen11M.mid",
    "Rachmaninoff/Preludes_op_23/4/ChenGuang12M.mid",
]
DUET_TEST_IDS = {"B04_Beethoven_Piano_Sonatas_10-1"}  # complété par les extraits T*


def with_duet_test(manifest: dict) -> dict:
    """Ajoute au manifeste B les extraits « test DuET » (préparés comme le banc B, dans data/bench_c/Btest)."""
    import prepare
    old_perfs, old_data = prepare.BENCH_B_PERFS, prepare.BENCH_DATA
    try:
        prepare.BENCH_B_PERFS = EXTRA_B_PERFS
        prepare.BENCH_DATA = DATA / "bench_c" / "Btest"
        extra = prepare.prepare_b()
    finally:
        prepare.BENCH_B_PERFS, prepare.BENCH_DATA = old_perfs, old_data
    extra = [{**it, "id": "T" + it["id"][1:]} for it in extra]
    DUET_TEST_IDS.update(it["id"] for it in extra)
    return {**manifest, "B": manifest["B"] + extra}


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def ensure_upright() -> None:
    if UPRIGHT_SFZ.exists():
        return
    import subprocess
    d = UPRIGHT_SFZ.parent
    d.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "clone", "-q", UPRIGHT_GIT, str(d)], check=True)
    subprocess.run(["git", "-C", str(d), "checkout", "-q", UPRIGHT_COMMIT], check=True)


def conditions(sel: str | None = None) -> list[str]:
    names = list(degrade.CONDITIONS)
    if sel:
        want = sel.split(",")
        names = [c for c in names if c in want]
    return names


def _items(manifest) -> list[tuple[str, dict, str]]:
    """(banc, extrait, MIDI de référence aligné sur l'audio propre)."""
    return ([("A", it, it["ref_midi"]) for it in manifest["A"]] +
            [("B", it, it["ref_perf_midi"]) for it in manifest["B"]])


def prepare(manifest, sel: str | None = None) -> dict:
    ensure_upright()
    manifest = with_duet_test(manifest)
    out = {}
    rows = []
    for cond in conditions(sel):
        out[cond] = {"A": [], "B": []}
        for bench, it, ref in _items(manifest):
            d = C1_DATA / cond / bench / it["id"]
            mj = d / "meta.json"
            if not mj.exists():
                d.mkdir(parents=True, exist_ok=True)
                y, factor = degrade.apply(cond, Path(it["audio"]), Path(ref), it["id"], UPRIGHT_SFZ)
                sf.write(d / "audio.wav", y, degrade.SR, subtype="PCM_16")
                degrade.scale_midi(Path(ref), d / "ref.mid", factor)
                meta = {"id": it["id"], "bench": bench, "condition": cond, "time_factor": factor,
                        "audio": str(d / "audio.wav"), "ref_midi": str(d / "ref.mid"),
                        "duration": len(y) / degrade.SR, "sha256": _sha256(d / "audio.wav"),
                        "src_audio": it["audio"]}
                if bench == "B":
                    meta.update(ref_score=it["ref_score"])
                save_json(mj, meta)
                print(f"[C1] {cond} {bench} {it['id']} (×{factor:.4f})", flush=True)
            meta = load_json(mj)
            out[cond][bench].append(meta)
            rows.append({"condition": cond, "bench": bench, "id": it["id"], "sha256": meta["sha256"]})
    save_json(C1_DATA / "manifest.json", out)
    pd.DataFrame(rows).to_csv(RESULTS / "c1_audio_sha256.csv", index=False)
    save_json(RESULTS / "c1_conditions.json", {"ffmpeg": degrade.ffmpeg_version(),
                                               "upright_sfz": f"{UPRIGHT_GIT}@{UPRIGHT_COMMIT}",
                                               "conditions": degrade.describe()})
    return out


def run(c1m: dict, force: bool = False) -> None:
    from systems import p2s_available, run_p2s
    ok, msg = p2s_available()
    if not ok:
        print("[p2s] indisponible :", msg[-300:]); return
    jobs = []
    for cond, benches in c1m.items():
        for it in benches["B"]:
            jobs.append((it["audio"], C1_RUNS / cond / "B" / it["id"], None, "score.pdf"))
        for it in benches["A"]:
            jobs.append((it["audio"], C1_RUNS / cond / "A" / it["id"], "midi", "performance.mid"))
    print(f"[C1] {len(jobs)} exécutions p2s, {WORKERS} en parallèle", flush=True)
    with ThreadPoolExecutor(WORKERS) as ex:
        futs = [ex.submit(run_p2s, a, o, stage=s, expect=e, force=force) for a, o, s, e in jobs]
        for f in as_completed(futs):
            f.result()


# ------------------------------------------------------------------------- évaluation
def _eval_one(args):
    import evaluate
    import metrics
    cond, bench, it, ref_pres_b = args
    d = C1_RUNS / cond / bench / it["id"]
    row = {"condition": cond, "type": degrade.CONDITIONS[cond]["type"], "level": degrade.CONDITIONS[cond]["level"],
           "bench": bench, "id": it["id"], "duet_test": it["id"] in DUET_TEST_IDS}
    br = load_json(d / "bench_run.json", {}) or {}
    row["wall_s"] = br.get("wall_s")
    pm = d / "performance.mid"
    if pm.exists():
        nm = evaluate._cached(pm, "notes", lambda: metrics.note_metrics(it["ref_midi"], pm))
        row.update({f"notes_{k}": v for k, v in nm.items()})
    if bench == "B":
        est = d / "score.musicxml"
        if not est.exists():
            row["status"] = "absent"; return row
        row.update(evaluate._cached(est, "omrned", lambda: metrics.omr_ned(est, it["ref_score"])))
        row.update(evaluate._cached(est, "mv2h", lambda: metrics.mv2h(est, it["ref_score"])))
        rp = ref_pres_b[it["id"]]
        src = it["src_meta"]
        ref_meta = {**src, "time_signature": rp["time_signature"], "key_sharps": rp["key_sharps"]}
        pres = evaluate._cached(est, "pres", lambda: metrics.presentation(est, ref_meta))
        sc = metrics.presentation_score(pres, rp)
        row.update({f"chk_{k}": v for k, v in sc["checks"].items()})
        row["checks_passed"] = sc["checks_passed"]
        row["checks_total"] = sc["checks_total"]
        row["out_measures"] = pres.get("n_measures")
        row["out_ts"] = pres.get("time_signature")
        row["out_key"] = pres.get("key_sharps")
        rv = load_json(d / "review.json")
        if isinstance(rv, list):
            row["review_points"] = len(rv)
            row["review_meter_points"] = sum(1 for x in rv if x.get("kind") == "meter")
    row["status"] = "ok" if pm.exists() else "absent"
    return row


def evaluate_c1(manifest, c1m: dict, procs: int | None = None) -> pd.DataFrame:
    import metrics
    manifest = with_duet_test(manifest)
    ref_pres = load_json(RESULTS / "ref_presentation.json") or {}
    for it in manifest["B"]:
        if it["id"] not in ref_pres:
            ref_pres[it["id"]] = metrics.presentation(it["ref_score"], it)
    srcb = {it["id"]: it for it in manifest["B"]}
    jobs = []
    for cond, benches in c1m.items():
        for bench in ("A", "B"):
            for it in benches[bench]:
                it = {**it, "src_meta": srcb.get(it["id"], {})}
                jobs.append((cond, bench, it, ref_pres))
    rows = []
    with ProcessPoolExecutor(procs or int(os.environ.get("BENCH_C_EVAL_PROCS", "3"))) as ex:
        for r in ex.map(_eval_one, jobs):
            rows.append(r)
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / "bench_C1.csv", index=False)
    print(f"[C1] {len(df)} lignes -> {RESULTS / 'bench_C1.csv'}")
    return df
