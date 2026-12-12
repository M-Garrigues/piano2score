"""Calcul des métriques des bancs A, B et D à partir des sorties des systèmes.

Écrit bench/results/bench_A.csv, bench_B.csv, bench_D.csv et bench/results/resultats.json.
Les évaluations coûteuses (MV2H, OMR-NED) sont mises en cache dans eval_<niveau>.json à côté
de chaque sortie (invalidé si la sortie est plus récente).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import metrics  # noqa: E402
from common import RESULTS, RUNS, load_json, save_json  # noqa: E402

# (système, niveau, dossier des sorties) pour le banc B
B_RUNS = [
    ("p2s", "audio", "B"),            # chaîne complète audio -> partition (niveau ii)
    ("rubato", "audio", "B"),         # Rubato audio -> partition
    ("p2s", "midi_ref", "B_refmidi"),  # MIDI de jeu de référence -> partition (niveau i)
    ("naive_m21", "midi_ref", "B_refmidi"),  # import MIDI quantifié naïf (niveau i)
    # sorties du banc v1 (commit cfb4bef, avant les règles de gravure ; copiées dans data/bench_runs/p2s_v1),
    # gardée pour le tableau avant / après (bench/compare_v2.py)
    ("p2s_v1", "audio", "B"),
    ("p2s_v1", "midi_ref", "B_refmidi"),
    # chaîne actuelle, une règle désactivée, ou les trois (p2s_base = commit 8f1d586)
    # (bench/ablation_v2.py ; absent = ignoré)
    ("p2s_base", "audio", "B"),
    ("p2s_base", "midi_ref", "B_refmidi"),
    ("p2s_sans_meter", "audio", "B"),
    ("p2s_sans_modulation", "audio", "B"),
    ("p2s_sans_enharmonic", "audio", "B"),
]


def _cached(est: Path, tag: str, fn):
    cache = est.parent / f"eval_{tag}.json"
    if cache.exists() and cache.stat().st_mtime >= est.stat().st_mtime:
        return json.loads(cache.read_text())
    res = fn()
    save_json(cache, res)
    return res


def eval_a(manifest) -> pd.DataFrame:
    rows = []
    for system in ("p2s", "rubato"):
        for it in manifest["A"]:
            est = RUNS / system / "A" / it["id"] / "performance.mid"
            row = {"system": system, "id": it["id"], "title": it["title"]}
            if not est.exists():
                rows.append({**row, "status": "absent"}); continue
            row.update(_cached(est, "notes", lambda: metrics.note_metrics(it["ref_midi"], est)))
            row["status"] = "ok"
            rows.append(row)
    return pd.DataFrame(rows)


def eval_b(manifest) -> pd.DataFrame:
    rows = []
    ref_pres = {}
    for it in manifest["B"]:
        ref_pres[it["id"]] = metrics.presentation(it["ref_score"], it)
    for system, level, sub in B_RUNS:
        for it in manifest["B"]:
            d = RUNS / system / sub / it["id"]
            est = d / "score.musicxml"
            row = {"system": system, "level": level, "id": it["id"],
                   "ref_ts": ref_pres[it["id"]]["time_signature"], "ref_key": ref_pres[it["id"]]["key_sharps"],
                   "ref_measures": it["n_measures"]}
            if not est.exists():
                if not d.parent.exists():
                    continue
                rows.append({**row, "status": "absent"}); continue
            row["status"] = "ok"
            p2s_run = load_json(d / "run.json", {}) or {}
            if system.startswith("p2s"):
                row["score_backend"] = (p2s_run.get("steps", {}).get("score", {}) or {}).get("backend")
            print(f"  éval B {system}/{level} {it['id']}", flush=True)
            row.update(_cached(est, "omrned", lambda: metrics.omr_ned(est, it["ref_score"])))
            row.update(_cached(est, "mv2h", lambda: metrics.mv2h(est, it["ref_score"])))
            rp = ref_pres[it["id"]]
            ref_meta = {**it, "time_signature": rp["time_signature"], "key_sharps": rp["key_sharps"]}
            pres = _cached(est, "pres", lambda: metrics.presentation(est, ref_meta))
            row.update({f"pres_{k}": v for k, v in pres.items()})
            sc = metrics.presentation_score(pres, ref_pres[it["id"]])
            row.update({f"chk_{k}": v for k, v in sc["checks"].items()})
            row["checks_passed"] = sc["checks_passed"]; row["checks_total"] = sc["checks_total"]
            # notes (audio -> MIDI) sur les extraits du banc B
            if level == "audio":
                pm = d / "performance.mid"
                if pm.exists():
                    nm = _cached(pm, "notes", lambda: metrics.note_metrics(it["ref_perf_midi"], pm))
                    row.update({f"notes_{k}": v for k, v in nm.items()})
            rows.append(row)
    df = pd.DataFrame(rows)
    save_json(RESULTS / "ref_presentation.json", ref_pres)
    return df


def eval_d(manifest) -> pd.DataFrame:
    rows = []
    for bench, items in (("A", manifest["A"]), ("B", manifest["B"])):
        for it in items:
            dur = it["duration"]
            # notre chaîne
            for sub, lvl in ((bench, "audio"),) + ((("B_refmidi", "midi_ref"),) if bench == "B" else ()):
                d = RUNS / "p2s" / sub / it["id"]
                br, tj = load_json(d / "bench_run.json"), load_json(d / "timings.json")
                if not br:
                    continue
                row = {"system": "p2s", "bench": bench, "level": lvl, "id": it["id"], "audio_s": dur,
                       "wall_s": br.get("wall_s"), "peak_rss_mb": br.get("peak_rss_mb_children_max"),
                       "ok": br.get("returncode") == 0}
                for k in ("ingest", "transcribe", "beats", "score", "engrave", "total"):
                    v = (tj or {}).get(k)
                    row[f"{k}_s"] = v
                    row[f"rtf_{k}"] = (v / dur) if isinstance(v, (int, float)) else None
                row["rtf_wall"] = (row["wall_s"] / dur) if row["wall_s"] else None
                rows.append(row)
            # Rubato
            for mode in (("score", "midi") if bench == "B" else ("midi",)):
                d = RUNS / "rubato" / bench / it["id"]
                r = load_json(d / f"run_{mode}.json")
                if not r:
                    continue
                rows.append({"system": f"rubato_{mode}", "bench": bench, "level": "audio", "id": it["id"],
                             "audio_s": dur, "wall_s": r["wall_s"], "rtf_wall": r["wall_s"] / dur,
                             "peak_rss_mb": r.get("peak_rss_mb_children_max"),
                             "ok": r.get("returncode") == 0 and r.get("ok")})
    # banc D « au calme » (run.py systems --systems timing)
    for tj in sorted((RUNS / "timing").glob("T*.json")):
        t = load_json(tj); iid = tj.stem; dur = t["audio_s"]
        p = t.get("p2s") or {}
        tim = load_json(RUNS / "timing" / "p2s" / iid / "timings.json") or {}
        row = {"system": "p2s", "bench": "T", "level": "audio", "id": iid, "audio_s": dur,
               "wall_s": p.get("wall_s"), "rtf_wall": (p.get("wall_s") or 0) / dur,
               "peak_rss_mb": p.get("peak_rss_mb_children_max"), "ok": p.get("returncode") == 0}
        for k in ("ingest", "transcribe", "beats", "score", "engrave", "total"):
            v = tim.get(k)
            row[f"{k}_s"] = v
            row[f"rtf_{k}"] = (v / dur) if isinstance(v, (int, float)) else None
        rows.append(row)
        r = t.get("rubato_score") or {}
        rows.append({"system": "rubato_score", "bench": "T", "level": "audio", "id": iid, "audio_s": dur,
                     "wall_s": r.get("wall_s"), "rtf_wall": (r.get("wall_s") or 0) / dur,
                     "peak_rss_mb": r.get("peak_rss_mb_children_max"), "ok": r.get("returncode") == 0})
    return pd.DataFrame(rows)


def main(manifest) -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    a = eval_a(manifest); a.to_csv(RESULTS / "bench_A.csv", index=False)
    b = eval_b(manifest); b.to_csv(RESULTS / "bench_B.csv", index=False)
    d = eval_d(manifest); d.to_csv(RESULTS / "bench_D.csv", index=False)
    print(f"résultats : {len(a)} lignes A, {len(b)} lignes B, {len(d)} lignes D -> {RESULTS}")
