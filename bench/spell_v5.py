"""v5 : orthographe des altérations et armure (ré-orthographe PSE, `spelling.py`).

    .venv/bin/python bench/spell_v5.py run [--groups=nonvu,c2,bvu] [--workers=2]   # DuET + keycfg
    .venv/bin/python bench/spell_v5.py apply [--force] # variantes PSE (post-traitement du MusicXML)
    .venv-bench/bin/python bench/spell_v5.py eval     # orthographe, armure, OMR-NED, MV2H, MUSTER
    .venv-bench/bin/python bench/spell_v5.py report   # bench/results/spell_v5_*.md / .csv

Mêmes entrées que le rapport v4 (`meter_v4.items`) : groupes `nonvu` (œuvres du test de DuET :
op. 14/2 et T01-T03 en 30 s, 10 extraits longs propres), `c2` (8 enregistrements réels), `bvu`
(11 extraits vus du banc B, contrôle). Variantes :
- `base`       : chaîne par défaut actuelle (mesure v4) = sorties `data/bench_v4/runs/` (« après » v4) ;
- `keycfg`     : + configuration d'armure des auteurs de DuET (DuET relancé, même MIDI et audio) ;
- `pse`        : base + ré-orthographe PSE (armure globale PSE, notes ré-épelées) ;
- `pse_notes`  : base + ré-orthographe PSE des notes seulement (armure de DuET gardée) ;
- `keycfg_pse` : keycfg + ré-orthographe PSE ;
- `keycfg_pse_notes` : keycfg + ré-orthographe PSE des notes seulement.
P2S_THREADS=2, P2S_DUET_THREADS=1, P2S_BEAT_THREADS=2.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA, RESULTS, ROOT, load_json, save_json  # noqa: E402
import meter_v4 as v4  # noqa: E402

V5 = DATA / "bench_v5" / "runs"
PY = ROOT / ".venv" / "bin" / "python"
RUNNER = Path(__file__).resolve().parent / "v5_runner.py"
GROUPS = ("nonvu", "c2", "bvu")
VARIANTS = ("base", "keycfg", "pse", "pse_notes", "keycfg_pse", "keycfg_pse_notes")
# variante PSE -> (variante source, options de spelling.respell_file)
PSE_VARIANTS = {"pse": ("base", {"keys": True}), "pse_notes": ("base", {"keys": False}),
                "keycfg_pse": ("keycfg", {"keys": True}),
                "keycfg_pse_notes": ("keycfg", {"keys": False})}


def items(groups=GROUPS):
    return v4.items(groups)


def vdir(variant: str, it) -> Path:
    if variant == "base":
        return Path(v4.out_dir(it))
    return V5 / variant / it["group"] / it["cond"] / it["id"]


def run(groups=GROUPS, workers: int = 2, variant: str = "keycfg", ids=None) -> None:
    from concurrent.futures import ThreadPoolExecutor
    env = {**os.environ, "P2S_THREADS": "2", "P2S_DUET_THREADS": "1", "P2S_BEAT_THREADS": "2"}

    def one(it):
        out = V5 / variant / it["group"] / it["cond"] / it["id"]
        if (out / "bench_run.json").exists() and (out / "score.musicxml").exists():
            return
        out.mkdir(parents=True, exist_ok=True)
        cmd = ["nice", str(PY), str(RUNNER), it["audio"], it["perf_midi"], str(out)]
        if variant.startswith("keycfg"):
            cmd.append("--keycfg")
        t = time.perf_counter()
        with open(out / "log.txt", "w") as log:
            rc = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env).returncode
        save_json(out / "bench_run.json", {"returncode": rc, "wall_s": round(time.perf_counter() - t, 2),
                                           "cmd": cmd})
        print(f"[v5] {variant} {v4.key(it)} rc={rc} {time.perf_counter() - t:.0f} s", flush=True)
    its = [it for it in items(groups) if not ids or it["id"] in ids]
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, its))


def apply(groups=GROUPS, force: bool = False) -> None:
    """Variantes PSE : post-traitement du MusicXML de la variante source (environnement .venv)."""
    from piano2score import spelling
    for it in items(groups):
        for var, (srcv, kw) in PSE_VARIANTS.items():
            src = vdir(srcv, it) / "score.musicxml"
            if not src.exists():
                continue
            out = vdir(var, it)
            out.mkdir(parents=True, exist_ok=True)
            dst = out / "score.musicxml"
            if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime and not force:
                continue
            t = time.perf_counter()
            info = spelling.respell_file(src, dst, **kw)
            info["seconds"] = round(time.perf_counter() - t, 3)
            save_json(out / "spell.json", info)
            print(f"[pse] {var} {v4.key(it)} {info.get('duet_key')} -> {info.get('key')} "
                  f"({info.get('global_key')}) réépelées {info.get('respelled')}", flush=True)


def _norm(p: Path) -> str:
    import re
    pat = re.compile(r"<(work-title|movement-title|encoding-date|software|creator)[^>]*>.*?</\1>")
    return pat.sub("", p.read_text(encoding="utf-8"))


def evaluate(groups=GROUPS, workers: int = 3, heavy: bool = True) -> None:
    import pandas as pd
    from concurrent.futures import ThreadPoolExecutor
    import metrics

    def one(it):
        rp = v4._cached(Path(it["ref_score"]), "refpres", lambda: metrics.presentation(it["ref_score"], it["meta"]))
        ref_meta = {**it["meta"], "time_signature": rp["time_signature"], "key_sharps": rp["key_sharps"]}
        rows, seen = [], {}
        for var in VARIANTS:
            d = vdir(var, it)
            est = d / "score.musicxml"
            if not est.exists():
                continue
            h = _norm(est)
            if h in seen:
                rows.append({**seen[h], "variant": var, "same_as": seen[h]["variant"]})
                continue
            row = {"group": it["group"], "cond": it["cond"], "id": it["id"], "variant": var,
                   "ref_key": rp["key_sharps"]}
            pres = v4._cached(est, "pres", lambda: metrics.presentation(est, ref_meta))
            row["out_key"] = pres.get("key_sharps")
            row["key_ok"] = bool(pres.get("key_ok"))
            row["n_key_changes"] = pres.get("n_key_changes")
            row.update(v4._cached(est, "spell", lambda: metrics.spelling(est, it["ref_score"])))
            if heavy:
                row.update(v4._cached(est, "omrned", lambda: v4._guarded(
                    lambda: metrics.omr_ned(est, it["ref_score"]))))
                row.update(v4._cached(est, "mv2h", lambda: metrics.mv2h(est, it["ref_score"], timeout=600)))
                row.update(v4._cached(est, "muster", lambda: v4._guarded(
                    lambda: v4.muster_metrics(est, it["ref_score"]), 3.0, 600)))
            row.pop("omr_detail", None)
            sp = load_json(d / "spell.json", {}) or {}
            row["pse_global"] = sp.get("global_key")
            seen[h] = row
            rows.append(row)
            print(f"  éval {var} {v4.key(it)} key={row['out_key']} spell={row.get('spell_acc')}", flush=True)
        return rows
    with ThreadPoolExecutor(workers) as ex:
        allrows = [r for rs in ex.map(one, items(groups)) for r in rs]
    df = pd.DataFrame(allrows)
    df.to_csv(RESULTS / "spell_v5_eval.csv", index=False)
    print(f"{len(df)} lignes -> {RESULTS / 'spell_v5_eval.csv'}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    args = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
    gs = tuple(args.get("--groups", ",".join(GROUPS)).split(","))
    if cmd == "run":
        run(gs, int(args.get("--workers", "2")), args.get("--variant", "keycfg"),
            set(args["--ids"].split(",")) if "--ids" in args else None)
    elif cmd == "apply":
        apply(gs, force="--force" in sys.argv)
    elif cmd == "eval":
        evaluate(gs, int(args.get("--workers", "3")), "--light" not in sys.argv)
    elif cmd == "report":
        import spell_v5_report
        spell_v5_report.main()
