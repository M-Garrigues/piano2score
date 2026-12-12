"""Chemins et constantes partagés par le banc d'essai piano2score."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "bench"
RESULTS = BENCH / "results"
DATA = ROOT / "data"
MAESTRO = DATA / "maestro"
ASAP = DATA / "asap"
BENCH_DATA = DATA / "bench"          # extraits préparés (audio, MIDI, MusicXML de référence)
RUNS = DATA / "bench_runs"           # sorties des systèmes (lourdes, hors git)
TOOLS = DATA / "tools"

MAESTRO_URL = "https://storage.googleapis.com/magentadata/datasets/maestro/v3.0.0/"
P2S = ROOT / ".venv" / "bin" / "p2s"
RUBATO_BIN = ROOT / ".venv-rubato" / "bin"
RUBATO_CKPT = DATA / "rubato" / "rubato.ckpt"
MV2H_DIR = TOOLS / "MV2H"

# Banc A : nombre d'extraits et durée (s)
BENCH_A_N = 10
BENCH_A_SECONDS = 60.0
BENCH_A_COMPOSERS = [
    "Frédéric Chopin", "Ludwig van Beethoven", "Franz Schubert", "Franz Liszt",
    "Johann Sebastian Bach", "Domenico Scarlatti", "Sergei Rachmaninoff",
    "Claude Debussy", "Wolfgang Amadeus Mozart", "Joseph Haydn",
]

# Banc B : 12 œuvres ASAP dont l'audio est dans le split test de MAESTRO v3
# (une interprétation par œuvre). Clé = chemin de la performance MIDI ASAP.
BENCH_B_PERFS = [
    "Bach/Prelude/bwv_862/Song04M.mid",
    "Bach/Fugue/bwv_858/VuV01M.mid",
    "Beethoven/Piano_Sonatas/5-1/Colafelice02M.mid",
    "Beethoven/Piano_Sonatas/10-1/Hou02M.mid",
    "Beethoven/Piano_Sonatas/16-1/BuiJL02M.mid",
    "Chopin/Etudes_op_10/12/Bult-ItoS04M.mid",
    "Chopin/Polonaises/53/Chon08M.mid",
    "Debussy/Pour_le_Piano/1/MunA12M.mid",
    "Liszt/Concert_Etude_S145/2/Lu03M.mid",
    "Rachmaninoff/Preludes_op_23/6/Nikiforov14M.mid",
    "Schubert/Impromptu_op.90_D.899/4_no_repeat/Huang10M.mid",
    "Schumann/Toccata/DupreeF13M.mid",
]
# Durée visée des extraits du banc B (s) : on coupe à la barre de mesure
# la plus proche sans dépasser BENCH_B_MAX_SECONDS.
BENCH_B_TARGET_SECONDS = 30.0
BENCH_B_MAX_SECONDS = 38.0


def slug(path: str) -> str:
    return path.replace(".mid", "").replace("/", "__").replace(" ", "_")


def load_json(p: Path, default=None):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return default


def save_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=float))
