"""Phase 3 : parité et vitesse de DuET PyTorch / ONNX (Python) / Rust sur le banc B et T108.

  run     : .venv/bin/python bench/phase3_duet_parity.py run torch|onnx OUT [--threads N]
            transcrit chaque MIDI (DuET.transcribe, configuration de gravure par défaut) dans
            OUT/<nom>/, écrit OUT/times.json (temps par pièce, pas de décodeur, pic RSS).
  compare : .venv/bin/python bench/phase3_duet_parity.py compare REF OUT
            jetons (notes.json), frames.csv, score.musicxml (sans <encoding-date>).
"""
import json
import os
import re
import resource
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def inputs():
    items = [(p.name[:3], p / "ref_perf.mid") for p in sorted((ROOT / "data/bench/B").iterdir())
             if (p / "ref_perf.mid").exists()]
    items.append(("T108", ROOT / "data/phase1/run_torch/performance.mid"))
    only = os.environ.get("P3_ONLY")
    return [x for x in items if not only or x[0] in only.split(",")]


def run(backend, out, threads=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    if backend == "torch":
        from piano2score import score
        model = score._load_duet("cpu")
        steps = None
    else:
        from piano2score.fast import duet_onnx
        model = duet_onnx.load(dec_threads=threads) if threads else duet_onnx.load()
    load_s = time.perf_counter() - t0
    times = {"load_s": round(load_s, 2), "pieces": {}}
    for name, mid in inputs():
        d = out / name
        if d.exists():
            import shutil
            shutil.rmtree(d)
        s0 = getattr(model.model, "steps", 0)
        t = time.perf_counter()
        model.transcribe(str(mid), str(d), title=name)
        times["pieces"][name] = {"s": round(time.perf_counter() - t, 2),
                                 "steps": getattr(model.model, "steps", 0) - s0}
        print(name, times["pieces"][name], flush=True)
    times["total_s"] = round(sum(v["s"] for v in times["pieces"].values()), 2)
    times["peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    times["load"] = os.getloadavg()
    (out / "times.json").write_text(json.dumps(times, indent=1))
    print(json.dumps({k: v for k, v in times.items() if k != "pieces"}))


def _xml(p):
    return re.sub(r"<encoding-date>[^<]*</encoding-date>", "", Path(p).read_text())


def compare(ref, out):
    ref, out = Path(ref), Path(out)
    tot = {"rows": 0, "rows_diff": 0, "xml_same": 0, "frames_same": 0, "n": 0}
    for name, _ in inputs():
        a, b = ref / name, out / name
        if not (b / "score.musicxml").exists():
            print(name, "absent")
            continue
        ra = {r["input_id"]: r for r in json.loads((a / "notes.json").read_text())}
        rb = {r["input_id"]: r for r in json.loads((b / "notes.json").read_text())}
        diff = [i for i in ra if ra[i]["row"] != rb.get(i, {}).get("row") or ra[i]["bar"] != rb[i]["bar"]]
        fa, fb = (a / "frames.csv").read_text(), (b / "frames.csv").read_text()
        same_xml = _xml(a / "score.musicxml") == _xml(b / "score.musicxml")
        tot["n"] += 1
        tot["rows"] += len(ra)
        tot["rows_diff"] += len(diff)
        tot["xml_same"] += same_xml
        tot["frames_same"] += fa == fb
        extra = ""
        if fa != fb:
            import numpy as np
            import pandas as pd
            x, y = pd.read_csv(a / "frames.csv").to_numpy(), pd.read_csv(b / "frames.csv").to_numpy()
            extra = f" frames max|d|={np.abs(x - y).max():.2e}" if x.shape == y.shape else " frames: forme"
        print(f"{name}: notes {len(ra)}, lignes différentes {len(diff)}, MusicXML "
              f"{'identique' if same_xml else 'DIFFÉRENT'}{extra}")
    print(json.dumps(tot))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        th = int(sys.argv[sys.argv.index("--threads") + 1]) if "--threads" in sys.argv else None
        run(sys.argv[2], sys.argv[3], th)
    else:
        compare(sys.argv[2], sys.argv[3])
