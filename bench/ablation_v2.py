"""Variantes « une règle désactivée » de la chaîne actuelle sur le banc B (niveau audio).

Réutilise le MIDI de jeu de l'exécution `p2s` (même transcription) et l'audio de l'extrait
(temps Beat This!) : `p2s <audio> --midi <perf.mid> --disable-rules <règle> --stage score`.
Sorties : data/bench_runs/p2s_sans_<règle>/B/<extrait>/. Évaluées par `run.py eval`.

    .venv-bench/bin/python bench/ablation_v2.py [meter,modulation,enharmonic,base]

Variante `base` : les trois règles désactivées (meter, modulation, enharmonic), c'est-à-dire la
chaîne du commit 8f1d586 (gravure v1 comprise) sur le même MIDI : référence « avant » exacte.
Sortie : data/bench_runs/p2s_base/B/<extrait>/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import systems  # noqa: E402,F401  (fixe P2S_THREADS / P2S_DUET_THREADS)
from common import BENCH_DATA, RUNS  # noqa: E402
from systems import run_p2s  # noqa: E402
from timed import run_timed  # noqa: E402

RULES = ("meter", "modulation", "enharmonic")


def main() -> None:
    rules = sys.argv[1].split(",") if len(sys.argv) > 1 else list(RULES)
    man = json.loads((BENCH_DATA / "manifest.json").read_text())
    for rule in rules:
        for it in man["B"]:
            perf = RUNS / "p2s" / "B" / it["id"] / "performance.mid"
            name = "p2s_base" if rule == "base" else f"p2s_sans_{rule}"
            dis = ",".join(RULES) if rule == "base" else rule
            out = RUNS / name / "B" / it["id"]
            if (out / "score.musicxml").exists():
                continue
            out.mkdir(parents=True, exist_ok=True)
            print(f"[sans {rule}] {it['id']}", flush=True)
            cmd = [str(systems.P2S), it["audio"], "--midi", str(perf), "-o", str(out),
                   "--stage", "score", "--disable-rules", dis]
            r = run_timed(cmd, timeout=systems.P2S_TIMEOUT, log_path=str(out / "log.txt"))
            r.update(cmd=cmd, ok=(out / "score.musicxml").exists())
            systems.save_json(out / systems.RUN_FILE, r)
        if rule == "base":   # aussi depuis le MIDI de jeu de référence (niveau i)
            for it in man["B"]:
                out = RUNS / "p2s_base" / "B_refmidi" / it["id"]
                if (out / "score.musicxml").exists():
                    continue
                out.mkdir(parents=True, exist_ok=True)
                print(f"[base, MIDI réf] {it['id']}", flush=True)
                cmd = [str(systems.P2S), "--midi", it["ref_perf_midi"], "-o", str(out),
                       "--stage", "score", "--disable-rules", ",".join(RULES)]
                r = run_timed(cmd, timeout=systems.P2S_TIMEOUT, log_path=str(out / "log.txt"))
                r.update(cmd=cmd, ok=(out / "score.musicxml").exists())
                systems.save_json(out / systems.RUN_FILE, r)


if __name__ == "__main__":
    main()
