"""Interface en ligne de commande : p2s <url_ou_fichier> -o <dossier> [--stage …] [--midi …]."""

from __future__ import annotations

import argparse
import json
import sys

from . import STAGES


def main(argv: list[str] | None = None) -> int:
    from .polish import RULES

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
    g = ap.add_argument_group("métadonnées")
    g.add_argument("--title", help="titre (défaut : titre YouTube via oEmbed, sinon nom de fichier nettoyé)")
    g.add_argument("--subtitle", help="sous-titre")
    g.add_argument("--composer", help="compositeur")
    g.add_argument("--arranger", help="arrangeur (affiché « Arr. … »)")
    g.add_argument("--meta-url", help="URL YouTube dont on lit titre et chaîne (oEmbed) et, si "
                                      "possible, les chapitres, quand la source est un fichier local")
    ap.add_argument("--lang", choices=("fr", "en"), default="fr",
                    help="langue des textes imprimés sur la partition (pied de page, sommaire) : fr (défaut) ou en")
    ap.add_argument("--chapters", help="fichier de chapitres : une ligne « m:ss Titre - Compositeur »")
    ap.add_argument("--disable-rules", default="",
                    help=f"règles de gravure à désactiver, séparées par des virgules : {', '.join(RULES)}")
    ap.add_argument("--global-analysis", action="store_true",
                    help="mesure et armure décidées sur le morceau entier (ou chaque chapitre) : "
                         "hypothèses de mesure notées sur toute la pièce (Beat This! + accents), "
                         "DuET relancé avec le chiffrage gagnant ; armure de référence globale. "
                         "Désactivé par défaut")
    ap.add_argument("--meter-robust", action=argparse.BooleanOptionalAction, default=True,
                    help="règle de mesure v4 : second suiveur de temps Explore This! "
                         "(poids MIT téléchargés au 1er appel, 78 Mo), vote avec abstention sur le "
                         "niveau de pulsation et le regroupement, phase du premier temps (levée). "
                         "Activé par défaut ; --no-meter-robust pour la règle v2")
    ap.add_argument("--pse-key", action="store_true",
                    help="armure globale estimée par PSE (spelling.py) à la place de l'armure "
                         "principale de DuET. Désactivé par défaut ; la règle `spelling` "
                         "(ré-orthographe des notes) reste active sauf --disable-rules spelling")
    ap.add_argument("--key-authors", action=argparse.BooleanOptionalAction, default=True,
                    help="réglage d'armure des auteurs de DuET (key_switch=20, key_model_cost=0,025) : "
                         "meilleur sur les œuvres non vues, perd BWV 862 sur le banc B. Activé par défaut (banc E) ; --no-key-authors")
    ap.add_argument("--transcribe-backend", choices=("auto", "torch", "onnx", "onnx-int8"), default="auto",
                    help="moteur audio -> MIDI : auto (défaut : onnx si les modèles sont exportés, sinon torch), torch (référence), onnx (onnxruntime fp32, "
                         "même sortie à la tolérance flottante près) ou onnx-int8 (quantifié). "
                         "Modèles : scripts/export_transkun_onnx.py")
    ap.add_argument("--duet-backend", choices=("auto", "torch", "onnx"), default=None,
                    help="calcul de DuET (MIDI -> partition) : auto (défaut : onnx si exporté, sinon torch), torch (référence) ou onnx "
                         "(onnxruntime, jetons et MusicXML identiques sur le banc B). "
                         "Modèles : scripts/export_duet_onnx.py ; variable P2S_DUET_BACKEND")
    args = ap.parse_args(argv)
    if not args.source and not args.midi:
        ap.error("donner une source (URL ou fichier) ou --midi")
    disabled = [r.strip() for r in args.disable_rules.split(",") if r.strip()]

    from .pipeline import run

    try:
        res = run(args.source or args.midi, args.out, stage=args.stage, midi=args.midi,
                  backend=args.backend, device=args.device, title=args.title,
                  subtitle=args.subtitle, composer=args.composer, arranger=args.arranger,
                  meta_url=args.meta_url, chapters=args.chapters, disabled_rules=disabled,
                  **({"global_analysis": True} if args.global_analysis else {}),
                  meter_robust=args.meter_robust, pse_key=args.pse_key,
                  key_authors=args.key_authors, transcribe_backend=args.transcribe_backend,
                  duet_backend=args.duet_backend, lang=args.lang)
    except Exception as exc:  # noqa: BLE001
        print(f"p2s : échec : {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    sc = res["steps"].get("score", {})
    summary = {"title": res.get("title"), "files": res["files"], "timings": res["timings"],
               "score_backend": sc.get("backend"),
               "chapters": len(sc.get("chapters", [])) or None}
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
