"""Parité Transkun PyTorch / ONNX (fp32, int8) sur le banc A (10 x 60 s).

gen  (.venv)       : P2S_THREADS=4 .venv/bin/python bench/phase1_parity.py gen torch onnx onnx-int8
eval (.venv-bench) : .venv-bench/bin/python bench/phase1_parity.py eval
Sorties : data/phase1/parity/<variante>/<pièce>.mid, times.json ; bench/results/phase1_parity.csv
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "data/bench/A"
OUT = ROOT / "data/phase1/parity"


def gen(variants):
    sys.path.insert(0, str(ROOT / "src"))
    from piano2score import transcribe
    from piano2score.fast import transkun_onnx
    for v in variants:
        d = OUT / v
        d.mkdir(parents=True, exist_ok=True)
        times = {}
        t = time.perf_counter()
        if v == "torch":
            transcribe.load_model()
        else:
            transkun_onnx.run  # noqa
        load = time.perf_counter() - t
        for p in sorted(A.iterdir()):
            t = time.perf_counter()
            if v == "torch":
                transcribe.run(p / "audio.wav", d / f"{p.name}.mid")
            else:
                transkun_onnx.run(p / "audio.wav", d / f"{p.name}.mid", int8=v.endswith("int8"),
                                  batch=int(__import__("os").environ.get("P2S_ONNX_BATCH", "1")))
            times[p.name] = round(time.perf_counter() - t, 3)
            print(v, p.name, times[p.name], flush=True)
        (d / "times.json").write_text(json.dumps({"load_s": round(load, 3), "pieces": times}, indent=1))


def exact(a, b):
    import pretty_midi
    na = sorted((n.pitch, n.start, n.end, n.velocity) for n in pretty_midi.PrettyMIDI(str(a)).instruments[0].notes)
    nb = sorted((n.pitch, n.start, n.end, n.velocity) for n in pretty_midi.PrettyMIDI(str(b)).instruments[0].notes)
    same = sum(1 for x, y in zip(na, nb) if x[0] == y[0] and abs(x[1] - y[1]) < 1e-3
               and abs(x[2] - y[2]) < 1e-3 and x[3] == y[3])
    return len(na), len(nb), same


def evaluate():
    import csv
    sys.path.insert(0, str(ROOT / "bench"))
    from metrics import note_metrics
    rows = []
    for d in sorted(OUT.iterdir()):
        if not d.is_dir() or d.name == "torch":
            continue
        tv = json.loads((d / "times.json").read_text())["pieces"]
        tt = json.loads((OUT / "torch/times.json").read_text())["pieces"]
        for p in sorted(A.iterdir()):
            est, ref = d / f"{p.name}.mid", OUT / "torch" / f"{p.name}.mid"
            if not est.exists():
                continue
            vs = note_metrics(ref, est)
            gt = note_metrics(p / "ref.mid", est)
            gt0 = note_metrics(p / "ref.mid", ref)
            n_t, n_v, same = exact(ref, est)
            rows.append({"variant": d.name, "piece": p.name, "n_torch": n_t, "n_var": n_v,
                         "identical": same, "agree_onset_f1": round(vs["onset_f1"], 5),
                         "agree_onoff_f1": round(vs["onoff_f1"], 5),
                         "agree_onoffvel_f1": round(vs["onoffvel_f1"], 5),
                         "gt_onset_f1_torch": round(gt0["onset_f1"], 4), "gt_onset_f1_var": round(gt["onset_f1"], 4),
                         "gt_onoff_f1_torch": round(gt0["onoff_f1"], 4), "gt_onoff_f1_var": round(gt["onoff_f1"], 4),
                         "s_torch": tt[p.name], "s_var": tv[p.name]})
    out = ROOT / "bench/results/phase1_parity.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    import statistics as st
    for v in sorted({r["variant"] for r in rows}):
        rr = [r for r in rows if r["variant"] == v]
        m = lambda k: round(st.mean(r[k] for r in rr), 5)  # noqa
        print(v, "identiques", sum(r["identical"] for r in rr), "/", sum(r["n_torch"] for r in rr),
              "accord F1 on/onoff/vel", m("agree_onset_f1"), m("agree_onoff_f1"), m("agree_onoffvel_f1"),
              "| GT onset torch/var", m("gt_onset_f1_torch"), m("gt_onset_f1_var"),
              "onoff", m("gt_onoff_f1_torch"), m("gt_onoff_f1_var"),
              "| s/600s audio torch/var", round(sum(r["s_torch"] for r in rr), 1), round(sum(r["s_var"] for r in rr), 1))


if __name__ == "__main__":
    gen(sys.argv[2:]) if sys.argv[1] == "gen" else evaluate()
