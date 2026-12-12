# piano2score — démonstrateur

Enregistrement de piano solo (URL YouTube ou fichier local) → MIDI de jeu → partition MusicXML → PDF.

```
URL ─ yt-dlp (+ Deno, yt-dlp-ejs) ─┐
                                   ├─ ffmpeg → audio.wav (mono 44,1 kHz)
fichier local (mp3/wav/mp4/ogg…) ──┘
   → Transkun V2 (pip transkun 2.0.1)            → performance.mid
   → DuET (Wayne42/DuET, Hugging Face)           → score.musicxml + review.json
     [repli : quantification simple + music21]
   → retouches de présentation (titre, crédits)
   → Verovio → SVG → cairosvg → PDF multi-pages  → score.pdf (+ score-page1.png)
```

Rapport détaillé (temps mesurés, qualité observée, limites, licences) : `docs/pipeline-rapport.md`.

## Installation (Linux, CPU)

Prérequis : `uv`, `ffmpeg` sur le PATH, accès réseau à PyPI, GitHub et Hugging Face.

```bash
cd piano2score
uv venv -p 3.13 .venv                       # 3.11+ convient aussi
# PyTorch CPU uniquement (évite ~3 Go de dépendances CUDA)
uv pip install -p .venv/bin/python --torch-backend cpu torch torchaudio
# DuET n'est pas sur PyPI : clone dans third_party/ (ignoré par git)
git clone --depth 1 https://github.com/wei-zeng98/DuET third_party/DuET
uv pip install -p .venv/bin/python --torch-backend cpu -e third_party/DuET -e .
```

Les poids Transkun sont dans la wheel `transkun`. Les poids DuET (428 Mo)
sont téléchargés depuis Hugging Face au premier appel et mis en cache (`~/.cache/huggingface`).
Deno est installé dans le venv par le paquet PyPI `deno` ; `yt-dlp[default]` apporte `yt-dlp-ejs`.

## Utilisation

```bash
# chaîne complète
.venv/bin/p2s "https://www.youtube.com/watch?v=..." -o out/ma_piece
.venv/bin/p2s enregistrement.mp3 -o out/ma_piece

# arrêter après une étape
.venv/bin/p2s enregistrement.wav -o out/x --stage midi     # audio.wav + performance.mid
.venv/bin/p2s enregistrement.wav -o out/x --stage score    # + score.musicxml + review.json

# partir d'un MIDI de jeu existant (pas d'ingestion ni de transcription audio)
.venv/bin/p2s --midi performance.mid -o out/x
.venv/bin/p2s performance.mid -o out/x                     # équivalent

# options supplémentaires
--backend auto|duet|music21   # défaut auto : DuET, puis repli music21 si DuET échoue
--device cpu|cuda
```

API Python :

```python
from piano2score.pipeline import run
res = run("enregistrement.mp3", "out/ma_piece", stage="pdf", midi=None)
res["files"], res["timings"]
```

Variables d'environnement : `P2S_THREADS` (fils PyTorch pour Transkun ; défaut : cœurs laissés
libres par la charge), `P2S_DUET_THREADS` (défaut 1, plus rapide pour le décodage autorégressif),
`P2S_DUET_MODEL` (dépôt HF ou dossier local des poids DuET,
défaut `Wayne42/DuET`), `HF_HUB_OFFLINE=1` pour travailler hors ligne une fois les poids en cache.

### Fichiers produits (dossier `-o`)

| Fichier | Contenu |
|---|---|
| `audio.wav` | WAV PCM 16 bits mono 44,1 kHz (absent avec `--midi`) |
| `performance.mid` | MIDI de jeu (Transkun : notes, vélocités, pédale) |
| `score.musicxml` | Partition (DuET « readable engraving » ou repli music21) |
| `score.pdf` | Partition gravée par Verovio, A4, multi-pages |
| `score-page1.png` | Aperçu de la 1re page |
| `review.json` | Liste JSON des passages incertains signalés par DuET (liste vide sinon) |
| `timings.json` | Secondes par étape : `ingest`, `transcribe`, `score`, `engrave`, `total`, `audio_duration`, `rtf_total` (`null` = étape sautée) |
| `source.json`, `run.json` | Métadonnées de la source et résumé complet de l'exécution |
| `duet/` | Sorties brutes de DuET (`notes.json`, `score.npz`, `frames.csv`, `score.mid`, `report.json`…) |

## Limites connues

- **YouTube depuis un serveur** : depuis une IP de datacenter, YouTube répond « Sign in to confirm
  you're not a bot » (HTTP 429 puis refus). Il faut des cookies (`--cookies`) ou un fournisseur de
  PO token, non intégrés ici. Les fichiers locaux et les URL directes (ex. Wikimedia Commons)
  fonctionnent. Les CGU de YouTube interdisent le téléchargement : en production, l'envoi de fichier
  doit rester la voie principale.
- **Licences** : les poids DuET sont sous **CC BY-NC 4.0** (non commercial) ; les poids Transkun
  sont entraînés sur MAESTRO (CC BY-NC-SA). Démonstrateur uniquement, pas d'usage commercial en l'état.
- **Qualité** : DuET plafonne autour de 11 % d'erreur MUSTER sur le classique ; mesures, mains et
  rythme demandent une relecture (voir `review.json` et le rapport).
- **Vitesse (CPU, 4 cœurs)** : environ 0,8× le temps réel sur machine libre (Transkun ≈ 0,5×,
  DuET ≈ 0,3×) ; nettement plus lent si d'autres calculs se partagent les cœurs.
- Le repli music21 (tempo global, grille à la double croche, mains séparées au do 4) donne une
  partition jouable mais rythmiquement grossière : c'est un filet de sécurité, pas une alternative.
