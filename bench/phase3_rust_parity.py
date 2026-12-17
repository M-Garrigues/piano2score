"""Phase 3 : parité de p2s-duet (Rust) avec DuET PyTorch.

  .venv/bin/python bench/phase3_rust_parity.py REF RUST [noms...]
REF : dossier produit par `phase3_duet_parity.py run torch` ; RUST : dossiers `p2s-duet`
(notes.json, score.json, frames.json). Compare jetons, assemblage, trames de gravure, puis
écrit le MusicXML avec la gravure lisible de DuET (Python) et le compare à REF (hors date).
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase3_duet_parity import inputs  # noqa: E402


def main(ref, rust, names):
    from duet.engraving import COLUMNS, write_readable_musicxml
    from duet.midi import read_performance_midi
    from duet.score import Score

    ref, rust = Path(ref), Path(rust)
    mids = dict(inputs())
    ok = 0
    for name in names:
        a, b = ref / name, rust / name
        ra = json.loads((a / "notes.json").read_text())
        rb = json.loads((b / "notes.json").read_text())
        same_tok = ra == rb
        z = np.load(a / "score.npz")
        s = json.loads((b / "score.json").read_text())
        same_sc = (np.array_equal(z["notes"], np.array(s["notes"])) and np.array_equal(z["bar_starts"], s["bar_starts"])
                   and np.array_equal(z["bar_lengths"], s["bar_lengths"]) and list(z["meters"]) == s["meters"]
                   and np.array_equal(z["voices"], s["voices"]) and np.array_equal(z["keys"], s["keys"]))
        fa = pd.read_csv(a / "frames.csv").to_numpy()
        fb = np.array(json.loads((b / "frames.json").read_text()))
        dfr = np.abs(fa - fb).max() if fa.shape == fb.shape else float("inf")
        sc = Score(np.array(s["notes"]), np.array(s["bar_starts"]), np.array(s["bar_lengths"]), s["meters"],
                   np.array(s["voices"]), np.array(s["keys"]))
        sc.note_order = np.arange(len(s["notes"]))
        data = read_performance_midi(mids[name])
        frames = pd.DataFrame(fb, columns=COLUMNS.split(","))
        write_readable_musicxml(sc, data, frames, b / "score.musicxml", title=name)
        x = [re.sub(r"<encoding-date>[^<]*</encoding-date>", "", (d / "score.musicxml").read_text()) for d in (a, b)]
        same_xml = x[0] == x[1]
        ok += same_tok and same_xml
        print(f"{name}: jetons {'identiques' if same_tok else 'DIFFÉRENTS'} ({len(ra)} notes), assemblage "
              f"{'identique' if same_sc else 'DIFFÉRENT'}, trames max|d|={dfr:.1e}, MusicXML "
              f"{'identique' if same_xml else 'DIFFÉRENT'}")
    print(f"{ok}/{len(names)} identiques")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
