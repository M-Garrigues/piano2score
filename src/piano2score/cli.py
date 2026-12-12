"""Interface en ligne de commande : p2s <url_ou_fichier> -o <dossier> [--stage …] [--midi …]."""

from __future__ import annotations

import argparse
import json
import sys

from . import STAGES


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="p2s",
        description="Enregistrement de piano (URL YouTube ou fichier) -> MIDI -> partition -> PDF")
    ap.add_argument("source", nargs="?", default=None,
                    help="URL (YouTube…) ou fichier local audio/vidéo (mp3, wav, mp4, ogg…). "
                         "Facultatif si --midi est donné.")
    ap.add_argument("-o", "--out", required=True, help="dossier de sortie")
    ap.add_argument("--stage", choices=STAGES, default="pdf",
                    help="arrêter la chaîne après cette étape (défaut : pdf)")
    ap.add_argument("--midi", default=None,
                    help="MIDI de jeu existant : saute l'ingestion et la transcription audio")
    ap.add_argument("--backend", choices=("auto", "duet", "music21"), default="auto",
                    help="moteur MIDI -> partition (défaut : auto = DuET, repli music21)")
    ap.add_argument("--device", default="cpu", help="cpu (défaut) ou cuda")
    args = ap.parse_args(argv)
    if not args.source and not args.midi:
        ap.error("donner une source (URL ou fichier) ou --midi")

    from .pipeline import run

    try:
        res = run(args.source or args.midi, args.out, stage=args.stage, midi=args.midi,
                  backend=args.backend, device=args.device)
    except Exception as exc:  # noqa: BLE001
        print(f"p2s : échec : {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    summary = {"files": res["files"], "timings": res["timings"],
               "score_backend": res["steps"].get("score", {}).get("backend")}
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
