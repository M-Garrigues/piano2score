# piano2score — démonstrateur

Enregistrement de piano solo (URL YouTube ou fichier local) → MIDI de jeu → partition MusicXML → PDF.

```
URL ─ yt-dlp (+ Deno, yt-dlp-ejs) ─┐
                                   ├─ ffmpeg → audio.wav (mono 44,1 kHz)
fichier local (mp3/wav/mp4/ogg…) ──┘
   → Transkun V2 (pip transkun 2.0.1)            → performance.mid
   → Beat This! (pip beat-this, temps et premiers temps sur l'audio) → beats.json
   → DuET (Wayne42/DuET, Hugging Face)           → score.musicxml + review.json
     + contrôle de la mesure par Beat This! (second passage DuET sur le MIDI étiré si
       DuET a doublé ou divisé la pulsation, 2/4 ↔ 4/4) et règles d'armure
     [repli : quantification simple + music21]
   → règles de gravure (polish.py) : métadonnées, 8va/8vb, clés, tempo, nuances,
     pédale, systèmes réguliers
   → Verovio → SVG (+ pied de page) → cairosvg → PDF → score.pdf (+ score-page1.png)
   [chapitres : MIDI découpé par morceau, DuET + gravure par morceau,
    page de titre + sommaire → score.pdf combiné, chapters/NN-titre.pdf]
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
# (installe aussi beat-this, dépendance du paquet)
```

Les poids Transkun sont dans la wheel `transkun`. Les poids DuET (428 Mo)
sont téléchargés depuis Hugging Face au premier appel et mis en cache (`~/.cache/huggingface`).
Le checkpoint Beat This! « final0 » (80 Mo) est téléchargé au premier appel depuis cloud.cp.jku.at
et mis en cache par torch.hub (`~/.cache/torch/hub/checkpoints/beat_this-final0.ckpt`).
Deno est installé dans le venv par le paquet PyPI `deno` ; `yt-dlp[default]` apporte `yt-dlp-ejs`.

Règle de mesure v4 (active par défaut) : Explore This! (MIT, code et poids) n'est pas sur PyPI ;
`git clone --depth 1 https://github.com/CPJKU/explore_this third_party/explore_this && uv pip install
-p .venv/bin/python --no-deps -e third_party/explore_this` (ses dépendances viennent de beat-this). Les
poids « final0 » (78 Mo) sont téléchargés au premier appel depuis cloud.cp.jku.at
(`~/.cache/torch/hub/checkpoints/explore_this-final0.ckpt`, ou `P2S_EXPLORE_CKPT`). Sans le paquet, l'option
retombe sur Beat This! seul (signalé dans `run.json`).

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
# MIDI existant + l'enregistrement dont il vient : l'audio sert aux temps Beat This!
# (contrôle de la mesure) ; il n'est pas retranscrit
.venv/bin/p2s enregistrement.wav --midi performance.mid -o out/x

# métadonnées (sinon : titre et chaîne YouTube via oEmbed, puis nom de fichier nettoyé)
.venv/bin/p2s chopin.mp3 -o out/x --title "Prélude op. 28 n° 4" --composer "Frédéric Chopin"
# textes imprimés en anglais (pied de page, sommaire ; défaut --lang fr)
.venv/bin/p2s chopin.mp3 -o out/x --lang en
# fichier local tiré d'une vidéo : lire titre et chaîne de la vidéo (oEmbed, sans téléchargement)
.venv/bin/p2s video.mp4 -o out/x --meta-url "https://www.youtube.com/watch?v=..." --arranger "Chaîne"

# medley : un PDF par morceau + PDF combiné avec sommaire
.venv/bin/p2s video.mp4 --midi out/v1/performance.mid -o out/v2 --chapters chapitres.txt
#   chapitres.txt : une ligne par morceau, « m:ss Titre - Compositeur », ex.
#   0:00 Leaving Earth (ME3) - Clint Mansell
#   1:24 Reflections (ME2) - Jack Wall
#   Pour une URL YouTube, les chapitres de la vidéo sont lus automatiquement si yt-dlp y accède.

# options supplémentaires
--backend auto|duet|music21   # défaut auto : DuET, puis repli music21 si DuET échoue
--device cpu|cuda
--disable-rules tempo,pedal   # désactiver des règles (metadata, ottava, clefs, tempo,
                              # dynamics, rhythm, pedal, breaks, meter, modulation, enharmonic,
                              # spelling)
#   meter      : contrôle de la mesure par Beat This! (sans elle, Beat This! ne tourne pas)
#   modulation : pas de nouvelle armure pour une modulation passagère
#   enharmonic : armure enharmonique lisible (fa♯ majeur plutôt que sol♭ majeur…)
#   spelling   : ré-orthographe des notes (fa♯ ou sol♭) par PSE réimplémenté (moins d'altérations
#                écrites, tonalités locales) ; hauteurs, liaisons, voix inchangées ; armure de DuET gardée
--pse-key                     # expérimental, désactivé : armure globale PSE à la place de celle de DuET
--no-key-authors              # désactive le réglage d'armure des auteurs de DuET, actif par défaut (key_switch=20,
                              # key_model_cost=0,025) ; voir docs/pipeline-rapport.md §13
--global-analysis             # expérimental, désactivé par défaut : mesure et armure décidées sur
                              # le morceau entier (ou chaque chapitre) ; voir docs/pipeline-rapport.md §11
--transcribe-backend auto        # défaut : Transkun ONNX si exporté (scripts/export_transkun_onnx.py), sinon torch
--no-meter-robust             # revient à la règle de mesure v2 ; par défaut, règle de mesure v4 (second
                              # suiveur Explore This!, vote avec abstention sur la pulsation,
                              # phase du premier temps) ; voir docs/pipeline-rapport.md §12

# indicateurs de lisibilité d'un MusicXML (lignes supplémentaires, tempos, liaisons…)
.venv/bin/python -m piano2score.metrics out/x/score.musicxml
```

API Python :

```python
from piano2score.pipeline import run
res = run("enregistrement.mp3", "out/ma_piece", stage="pdf", midi=None,
          title=None, composer=None, arranger=None, meta_url=None, chapters=None,
          disabled_rules=())
res["files"], res["timings"]
```

Variables d'environnement : `P2S_THREADS` (fils PyTorch pour Transkun ; défaut : cœurs laissés
libres par la charge), `P2S_DUET_THREADS` (défaut 1, plus rapide pour le décodage autorégressif),
`P2S_BEAT_THREADS` (fils de Beat This! ; défaut `P2S_THREADS`, sinon 2), `P2S_BEAT_MODEL`
(checkpoint Beat This!, défaut `final0`),
`P2S_DUET_MODEL` (dépôt HF ou dossier local des poids DuET,
défaut `Wayne42/DuET`), `HF_HUB_OFFLINE=1` pour travailler hors ligne une fois les poids en cache.

### Fichiers produits (dossier `-o`)

| Fichier | Contenu |
|---|---|
| `audio.wav` | WAV PCM 16 bits mono 44,1 kHz (absent avec `--midi`) |
| `performance.mid` | MIDI de jeu (Transkun : notes, vélocités, pédale) |
| `score.musicxml` | Partition (DuET « readable engraving » ou repli music21) |
| `score.pdf` | Partition gravée par Verovio, A4, multi-pages, pied de page et n° de page ; avec chapitres : page de titre + sommaire, puis un morceau par section (nouvelle page, son titre) |
| `score-page1.png` (`score-page2.png`) | Aperçu de la 1re page (avec chapitres : sommaire et 1re page de musique) |
| `review.json` | Liste JSON des passages incertains signalés par DuET (liste vide sinon) ; avec chapitres, chaque point porte `chapter`, et les coupes douteuses sont signalées (`kind: chapter-cut`) ; points `kind: meter` : mesure incertaine ou corrigée (désaccord DuET / Beat This!, durée de mesure suspecte) |
| `beats.json` | Temps et premiers temps (s) estimés par Beat This!, `source` : `audio` ou `midi-synth` (rendu synthétique du MIDI quand il n'y a pas d'audio : signalements seulement, pas de correction) |
| `chapters/` | Avec chapitres : `NN-titre.pdf`, `NN-titre.musicxml`, `NN-titre-page1.png`, `NN-titre.performance.mid`, `duet-NN/` |
| `timings.json` | Secondes par étape : `ingest`, `transcribe`, `beats`, `score`, `engrave`, `total`, `audio_duration`, `rtf_total` (`null` = étape sautée) |
| `source.json`, `run.json` | Métadonnées de la source et résumé complet de l'exécution |
| `duet/` | Sorties brutes de DuET (`notes.json`, `score.npz`, `frames.csv`, `score.mid`, `report.json`…) ; `duet/stretch/` : second passage sur le MIDI étiré (règle `meter`), retenu s'il est indiqué dans `run.json` (`steps.score.duet_dir`) |

## Service web (piano2score.optrail.eu)

Déploiement sur un sous-domaine d'Optrail, sur le modèle de flair (même compte AWS, OpenTofu, Cloudflare,
script de déploiement depuis le poste du fondateur). Détails, dimensionnement mesuré, coûts et check-list :
`docs/deploiement.md` ; contrat d'API : `docs/api.md`.

- `api/` : Lambda Python 3.13 (stdlib + boto3) : accès ouvert sans compte ni email (`AUTH_MODE=open`,
  défaut : identité anonyme dans un cookie signé ; Turnstile et plafonds par cookie, par IP hachée et
  global à chaque création), tâches, URL S3 présignées. Le mode `email` (lien SES, adresses autorisées)
  reste disponible.
- `worker/` : image conteneur Lambda arm64 (`worker/Dockerfile`, modèles ONNX exportés pendant le build) :
  un fichier audio/vidéo (10 min au plus) → PDF, MusicXML, MIDI, aperçu. Essai : `python worker/smoke.py`.
- `web/` : SPA Svelte 5 (PWA), en français et en anglais (`web/src/lib/i18n.svelte.ts` : dictionnaires typés,
  langue détectée par `navigator.languages`, sélecteur FR | EN en pied de page mémorisé en localStorage ; la
  langue part avec la tâche pour les textes du PDF). Tests : `cd web && npm test`.
- `infra/` : OpenTofu. Déploiement : `AWS_PROFILE=optrail scripts/deploy.sh`.
- Tests du service : `uv venv .venv-api && uv pip install -p .venv-api/bin/python -r requirements-dev.txt &&
  .venv-api/bin/pytest -q tests` (AWS simulé par moto, chaîne factice).

Dev local sans AWS : `scripts/dev.sh` (API et worker sur :8787 avec moto, front Vite sur :5173 ; accès direct
sans connexion ; `--real` pour la vraie chaîne du `.venv` ; `--email` pour le mode e-mail, dont le lien de
connexion de `dev@example.org` s'affiche dans le terminal). Captures : `docs/exemples/site/`.

## Limites connues

- **YouTube depuis un serveur** : depuis une IP de datacenter, YouTube répond « Sign in to confirm
  you're not a bot » (HTTP 429 puis refus). Il faut des cookies (`--cookies`) ou un fournisseur de
  PO token, non intégrés ici. Les fichiers locaux et les URL directes (ex. Wikimedia Commons)
  fonctionnent. Les CGU de YouTube interdisent le téléchargement : en production, l'envoi de fichier
  doit rester la voie principale.
- **Licences** : les poids DuET sont sous **CC BY-NC 4.0** (non commercial) ; les poids Transkun
  sont entraînés sur MAESTRO (CC BY-NC-SA). Démonstrateur uniquement, pas d'usage commercial en l'état.
- **Qualité** : DuET plafonne autour de 11 % d'erreur MUSTER sur le classique ; mesures, mains et
  rythme demandent une relecture (voir `review.json` et le rapport). La règle `meter` corrige les
  pulsations doublées quand l'audio est disponible, mais pas un 3/4 lu en 4/4 (Beethoven op. 10/1),
  et le choix 2/4 / 4/4 repose sur une règle de tempo simple (signalé dans `review.json`).
  L'orthographe des notes (règle `spelling`, PSE réimplémenté) atteint ≈ 99 % sur des œuvres non vues
  par DuET ; l'armure reste celle de DuET (11/14 justes sur ces œuvres ; rapport v5).
- **Beat This!** : code MIT ; la licence des poids n'est pas précisée à part (entraînés sur des
  jeux de données de licences diverses) : à vérifier avant tout usage commercial.
- **Vitesse (CPU, 4 cœurs)** : environ 0,8× le temps réel sur machine libre (Transkun ≈ 0,5×,
  DuET ≈ 0,3×) ; nettement plus lent si d'autres calculs se partagent les cœurs.
- Le repli music21 (tempo global, grille à la double croche, mains séparées au do 4) donne une
  partition jouable mais rythmiquement grossière : c'est un filet de sécurité, pas une alternative.
- **Gravure** : la pédale jouée n'est pas affichée (règle `pedal`, désactivable) car Verovio dessine mal
  les changements de pédale. Une figure qui alterne grave et suraigu dans une même main garde ses lignes
  supplémentaires (pas de 8va possible). Le chapitrage suppose des horodatages fiables à ±2 s près.
