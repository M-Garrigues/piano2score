# Rapport — démonstrateur de chaîne piano2score (déc. 2026)

Code : `src/piano2score/` (CLI `p2s`, API `piano2score.pipeline.run`). Installation et usage : `README.md`.

## 1. Résumé

- **La chaîne choisie fonctionne de bout en bout sur CPU** : ffmpeg → Transkun V2 → DuET → Verovio → PDF.
  Aucun plan B n'a été nécessaire pour DuET : il s'installe et tourne sur Python 3.13 + PyTorch CPU.
- **Partitions obtenues : lisibles et proches de l'original sur les passages réguliers.** Sur deux préludes
  de Chopin, l'armure, le chiffrage, le nombre de mesures et la séparation des mains sont justes. Les
  passages libres (ornements, cadences, fins de pièce) restent à relire (voir §4).
- **YouTube ne marche pas depuis cette machine** : YouTube y répond « Sign in to confirm you're not a bot »
  (blocage d'IP de datacenter). L'ingestion par URL a été validée avec une URL directe (archive.org), et
  l'ingestion de fichier avec un fichier local.
- **Vitesse** : sur une machine libre, environ 1,5 min pour 110 s d'audio (Transkun 57 s, DuET 32 s). Pendant
  les essais, la machine était partagée avec le banc d'essai (charge 8 à 11 sur 4 cœurs) : il a fallu adapter
  le nombre de fils, sans quoi les temps étaient multipliés par 5 à 15 (§3).
- Il existe un **repli music21** (`--backend music21`, ou automatique si DuET échoue). Testé, il produit un PDF,
  mais de qualité nettement inférieure (§4.3).

## 2. Chaîne effectivement implémentée

| Étape | Module | Brique | Détails |
|---|---|---|---|
| Ingestion | `ingest.py` | yt-dlp 2026.12.06 (+ yt-dlp-ejs 0.9.0, Deno 2.9.9 installé par le paquet PyPI `deno`), ffmpeg 6.1.1 | URL : `bestaudio` sans ré-encodage, puis ffmpeg → `audio.wav` PCM 16 bits mono 44,1 kHz. Fichier local : ffmpeg directement (mp3, ogg, wav, mp4…) |
| Audio → MIDI | `transcribe.py` | Transkun 2.0.1, checkpoint « 2.0 » livré dans la wheel | Appel par l'API Python (la CLI `transkun` est cassée en 3.13, §5). Fils PyTorch adaptés à la charge |
| MIDI → partition | `score.py` | DuET (code `wei-zeng98/DuET` au commit `ba5a214`, poids `Wayne42/DuET` révision `27e1ed4`, « duet-epoch83-v1 », 428 Mo) | API `DuET.transcribe` avec le titre ; fenêtres de 32 s avec 8 s de contexte ; gravure « readable » intégrée (le rapport indique la version 1.3.1, le README de DuET annonce 1.3.2). Sorties brutes conservées dans `duet/` |
| Retouches | `score.py:polish_musicxml` | regex sur le MusicXML | Titre (nom de la vidéo ou du fichier), crédit lisible, nom de partie « Piano » masqué. Les notes ne sont pas modifiées : DuET fait déjà armure, orthographe, accords et mains |
| Repli | `score.py:_run_music21` | music21 10.5 + pretty_midi | Tempo global par autocorrélation, grille à la double croche, mains séparées au do 4, tonalité par Krumhansl (pondérée par les durées) |
| Gravure | `engrave.py` | Verovio 6.4.1 → SVG ; cairosvg 2.9.1 → PDF par page ; pypdf 7.3 pour la fusion | A4, `scale` 40, sauts de système automatiques, n° de page. Police Leipzig extraite de Verovio pour cairo (§5) |

Fichiers produits : `audio.wav`, `performance.mid`, `score.musicxml`, `score.pdf`, `score-page1.png`,
`review.json` (liste des points incertains de DuET), `timings.json`, `source.json`, `run.json`, `duet/`.

## 3. Temps mesurés

Machine : 4 vCPU, 15 Go, sans GPU. **Attention, la plupart des mesures ont été prises pendant que le banc
d'essai faisait tourner Rubato et d'autres instances de `p2s` en parallèle.** La charge moyenne était de 8 à 11.

| Essai | Audio | Ingest | Transcribe | Score (DuET) | Engrave | Total | Conditions |
|---|---|---|---|---|---|---|---|
| Fichier local (Chopin op. 28 n° 4, Ilić) | 109,8 s | 0,3 s | **56,6 s** | **32 s** (CLI, chargement compris) | 0,04 s (rendu SVG) | ≈ 1,5 min | Début de session, machine peu chargée, 4 fils |
| idem, `p2s` complet | 109,8 s | 0,3 s | 448 s | 42,2 s | 1,4 s | 492 s (RTF 4,5) | Charge ≈ 8, Transkun sur 4 fils (sur-souscription) |
| URL archive.org (Chopin op. 28 n° 6, Musopen) | 108,2 s | 4,5 s | 665 s | 41,9 s | 1,2 s | 713 s (RTF 6,6) | Charge ≈ 10, Transkun sur 4 fils |
| Fichier local, `--stage midi` | 109,8 s | 0,9 s | **127,6 s** | — | — | 128,7 s | Charge ≈ 9,5, **Transkun sur 1 fil** (adaptation automatique) |
| Repli music21 (`--midi`) | 108,8 s | — | — | 8,8 s | 2,6 s | 11,5 s | Charge élevée |

Constats :
- **La sur-souscription des cœurs est catastrophique pour PyTorch sur CPU.** Avec 4 fils sur une machine déjà
  occupée, DuET n'avait pas fini la 1re de ses 4 fenêtres après plus de 10 min ; avec 1 fil, il termine en 45 s.
  DuET est autorégressif et enchaîne de petites multiplications de matrices, si bien que le parallélisme lui
  apporte peu. Réglages par défaut retenus : DuET sur **1 fil** (`P2S_DUET_THREADS`) ; Transkun sur
  « cœurs − charge moyenne », au minimum 1 (`P2S_THREADS` pour forcer). Gain mesuré sur Transkun sous charge :
  448 s → 128 s.
- Sur une machine libre, on reste **sous la cible « 5 min pour 5 min d'audio »**, à RTF ≈ 0,8 : Transkun ≈ 0,5×
  le temps réel, DuET ≈ 0,3×. La gravure est négligeable (≈ 1 s, dont l'essentiel en cairosvg).
- Le MIDI produit par Transkun n'est pas identique au bit près entre 1 et 4 fils : l'ordre des sommes en
  virgule flottante change, ce qui provoque de petites différences de décodage. Il faut en tenir compte dans le banc d'essai (fixer `P2S_THREADS`).
- Le premier appel de DuET télécharge 428 Mo depuis Hugging Face (≈ 6 s ici). Le chargement des modèles est
  compté dans les temps ci-dessus. Un service gardant les modèles en mémoire gagnerait quelques secondes.

## 4. Qualité observée des partitions

Les aperçus et les PDF se trouvent dans `out/` (non versionné) :
`out/chopin_local/score.pdf` (2 pages), `out/chopin_local/score-page1.png`, `out/chopin_local/page-2.png`,
`out/chopin_p6_url/score.pdf` (1 page), `out/chopin_p6_url/score-page1.png`,
`out/chopin_fallback/score-page1.png` (repli).

### 4.1 Chopin, Prélude op. 28 n° 4 en mi mineur (fichier local, enregistrement Ivan Ilić, Wikimedia Commons, CC BY 3.0)

Ce qui est juste :
- armure de mi mineur (1 dièse) et chiffrage en 4/4 avec levée de 3 temps ;
- **25 mesures plus la levée**, comme l'original : la mise en mesure tient sur toute la pièce, sans dérive
  entre les fenêtres de 32 s ;
- mains correctes : la mélodie (si–do, puis la–si…) est à la main droite, les accords répétés en croches à la
  main gauche, et le texte est très proche de la partition originale sur les mesures 1 à 11 et 13 à 15 ;
- indication de tempo (♩ = 59), *rit.* final, point d'orgue sur l'accord final, nuance *p*, pédale.

Problèmes concrets :
- **levée** : le si de la levée est écrit en noire pointée, avec un groupe croche + double croche peu naturel ;
- **mesures 12 et 16 à 18** (passage orné et sommet expressif) : triolets, groupes de triples croches et
  silences au milieu des figures, donc difficile à lire. Mesure 12, l'accord de la main gauche est suivi de
  silences, alors que l'original le tient ;
- **altérations** : dans les accords chromatiques de la main gauche, l'orthographe hésite entre mi♭ et ré♯,
  sol♯ et la♭. DuET signale lui-même **12 doutes d'orthographe** dans `review.json` (mesures 3, 6, 12, 14 à 17),
  plus 2 notes déplacées (mesures 11 et 19), 1 figure ternaire ou binaire (mesure 12) et 1 temps à 5–7 notes
  (mesure 16) ;
- mesure 23 : la main droite n'a qu'une pause, à vérifier ;
- présentation : la ligne de pédale de Verovio apparaît sous la 1re mesure de la main gauche et ressemble à un
  crochet de n-olet.

### 4.2 Chopin, Prélude op. 28 n° 6 en si mineur (URL archive.org, collection Musopen, CC0)

Ce qui est juste :
- si mineur (2 dièses), **3/4**, 26 mesures (comme l'original) ;
- **séparation des mains remarquable** : la mélodie à la main gauche, en clé de fa, et les croches répétées de
  la main droite sont bien placées, ce qui est un cas difficile pour une séparation naïve par hauteur ;
- rythme correct sur la quasi-totalité des mesures régulières.

Problèmes concrets :
- **fin de pièce** : les deux dernières mesures contiennent une blanche liée puis des silences, au lieu de
  l'accord final tenu avec point d'orgue ;
- mesures 7 et 8 : appoggiatures et petites notes inventées à partir d'arpèges ou d'un rubato, et pause
  intercalée à la main droite ;
- tempo « ♩ = 43 » inséré à la mesure 16, et nombreux *rit.* / *a tempo* : ils reflètent l'interprétation,
  pas le texte. C'est exact mais bruyant pour un lecteur ;
- les voix de la main droite mélangent les hampes haut et bas d'une mesure à l'autre ;
- `review.json` : 4 points. Deux « passages parallèles » : la main droite des mesures 1 et 12 a les mêmes notes que les mesures 9 et 13, mais pas le même rythme, et DuET propose de les aligner. Deux orthographes : la♯ ou si♭ aux mesures 16 et 19–20, mi♯ ou fa à la mesure 8.

### 4.3 Repli music21 (même MIDI que 4.1)

Le PDF sort et l'armure est juste après correction (mi mineur). En revanche, le tempo est estimé au double
(♩ = 126), les mesures ne correspondent à rien, la mélodie tenue est coupée par les accords suivants (une seule
voix par main) et des demi-soupirs sont partout. **On ne peut pas le présenter à un utilisateur** : c'est
seulement un filet de sécurité pour que la chaîne ne s'arrête pas. Si DuET devenait inutilisable (licence),
il faudrait le remplacer par PM2S ou par Beat This! + un modèle de partition, pas par ce repli.

### 4.4 Appréciation d'ensemble

Pour une pièce lente et régulière, la partition DuET + Verovio est **déjà jouable telle quelle**, avec
quelques corrections locales. C'est nettement mieux que la « quantification + règles » habituelle. Les erreurs
restantes se concentrent sur les passages rubato ou ornés, les fins de pièce et l'orthographe des accords
chromatiques. Ce sont justement les endroits que `review.json` signale en grande partie, ce qui confirme
l'intérêt d'une interface de relecture ciblée. Ces impressions reposent sur deux pièces lentes : il reste à
tester des pièces rapides (valses, études) et de la pop.

## 5. Échecs d'installation et contournements

| Problème | Cause | Contournement |
|---|---|---|
| `uv pip install torch` installe ~3 Go de bibliothèques CUDA (torch 2.15+cu132), même avec `--index-url` CPU en index principal | PyPI, en index secondaire, propose une version plus récente | `uv pip install --torch-backend cpu torch torchaudio` → torch 2.15.0+cpu |
| CLI `transkun` : `ModuleNotFoundError: No module named 'pkg_resources'` | `transcribe.py` de Transkun 2.0.1 importe `pkg_resources`, absent des setuptools récents et de Python 3.13 | Appel direct de l'API (`moduleconf` + `TransKun.transcribe`) dans `transcribe.py`, comme le fait DuET |
| PDF : « NO GLYPH » à la place de la noire du métronome | Verovio embarque sa police musicale en WOFF2 dans un `@font-face`, que cairosvg ignore | Extraction de Leipzig en OTF (fontTools + brotli) dans `~/.cache/piano2score/fonts`, déclarée à fontconfig via `FONTCONFIG_FILE` |
| DuET ou Transkun 5 à 15× plus lents | Sur-souscription OpenMP (4 fils sur des cœurs déjà occupés) | 1 fil pour DuET ; fils de Transkun adaptés à la charge ; variables `P2S_THREADS` et `P2S_DUET_THREADS` |
| **YouTube** : `WARNING: [youtube] 2WfaotSK3mI: Unable to download webpage: HTTP Error 429: Too Many Requests`, puis `ERROR: [youtube] 2WfaotSK3mI: Sign in to confirm you're not a bot. Use --cookies-from-browser or --cookies for the authentication.` | IP de datacenter bloquée. Le JS a pourtant été résolu (Deno et EJS fonctionnent, clients `tv`/`visionos` utilisés automatiquement) | **Non contourné.** Cookies, autres clients et plugin PO token n'ont pas été essayés dans cette session. Validation faite avec une URL directe (archive.org) et un fichier local |
| Wikimedia Commons : `HTTP Error 429: Too many requests` sur le 2e fichier (Gymnopédie n° 1 de Satie) | Limitation de débit par IP de upload.wikimedia.org | Essai Satie abandonné, remplacé par le Prélude n° 6 de Chopin sur archive.org (Musopen, CC0) |
| DuET | — | **Aucun problème** : `pip install -e third_party/DuET` sur Python 3.13 ; poids publics, sans authentification HF |

`partitura` est installé dans le venv mais n'est pas utilisé au final : DuET fait déjà les corrections
qu'on aurait demandées à partitura.

## 6. Licences des briques utilisées

| Brique | Rôle | Licence code | Poids / données | Conséquence |
|---|---|---|---|---|
| yt-dlp, yt-dlp-ejs | Téléchargement | Unlicense (EJS : Unlicense / MIT / ISC) | — | Les CGU de YouTube interdisent le téléchargement |
| Deno (paquet PyPI `deno`) | Runtime JS pour yt-dlp | MIT | — | OK |
| FFmpeg 6.1.1 (Ubuntu) | Décodage | Build `--enable-gpl` → GPL (LGPL si build adapté) | — | Appel en processus externe, pas de liaison |
| Transkun 2.0.1 | Audio → MIDI | MIT | Poids dans la wheel, entraînés sur MAESTRO (CC BY-NC-SA) | Zone grise pour un usage commercial |
| PyTorch | Inférence | BSD-3 | — | OK |
| **DuET** | MIDI → partition | MIT | **CC BY-NC 4.0** ; entraîné sur ASAP (NC-SA) et Gangqinpu | **Usage commercial interdit** sans accord des auteurs ; attribution obligatoire |
| music21 | Repli | BSD-3 | — | OK |
| pretty_midi | Lecture MIDI (repli) | MIT | — | OK |
| Verovio 6.4.1 | Gravure SVG | LGPL-3.0 ; police Leipzig sous SIL OFL | — | OK en bibliothèque |
| cairosvg 2.9 | SVG → PDF/PNG | LGPL-3.0 | — | OK |
| pypdf, fontTools, brotli | Fusion PDF, police | BSD-3, MIT, MIT | — | OK |
| Enregistrements de test | — | Ilić op. 28/4 : CC BY 3.0 (Wikimedia Commons) ; Musopen op. 28/6 : CC0 (archive.org) | — | Œuvres du domaine public |

## 7. Suites proposées

1. Brancher `review.json` sur une interface de relecture (DuET fournit déjà les modifications candidates).
2. Ingestion YouTube : worker isolé avec cookies ou plugin PO token (bgutil), ou n'accepter que l'envoi de fichier.
3. Retouches de présentation ciblées : supprimer les changements de tempo internes et les *rit.* sauf option,
   forcer l'accord final tenu, harmoniser l'orthographe des accords chromatiques sur toute la mesure.
4. Tester des pièces rapides et de la pop (point fort annoncé de DuET), puis comparer avec Rubato via le banc
   d'essai (`bench/`).
5. Licences : contacter les auteurs de DuET pour les poids, ou prévoir un réentraînement sur données libres
   avant tout usage commercial.
