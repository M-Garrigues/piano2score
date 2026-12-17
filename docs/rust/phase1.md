# Phase 1 Rust / ONNX : chaîne plus rapide, base Rust

Mesures sur la machine de dev (4 cœurs, 15 Go, sans GPU, machine libre), `P2S_THREADS=4`.
Pièce de profil : `data/phase1/T108.wav` = 108 premières secondes de Chopin op. 10 n° 12 (MAESTRO).
Scripts : `bench/phase1_profile.py`, `bench/phase1_parity.py`, `bench/phase1_rust_parity.py`,
`bench/phase1_int8_explore.py` ; tableau brut : `bench/results/phase1_parity.csv`.

## 1. Profil avant (PyTorch, sortie par défaut)

Chaîne complète sur T108, modèles déjà chargés (cProfile, `data/phase1/prof_torch_detail/`), une
passe, machine libre :

| Étape | s | RTF | Détail |
|---|---:|---:|---|
| ingestion | 0,2 | 0,002 | |
| transcription (Transkun, 4 fils) | 41,5 | 0,38 | réseau ≈ 90 %, semi-CRF ≈ 10 % |
| temps (Beat This! + Explore This!) | 5,1 | 0,05 | Beat This! 2,6 s |
| partition | 80,0 | 0,74 | **DuET 73,1** (encodeur 19,6, génération pas à pas 44,3 = 14 808 pas, modèle de gravure 10,0) ; spelling 6,6 ; reste < 1 |
| gravure | 5,5 | 0,05 | cairosvg (SVG -> PDF) 4,4 |
| **total** | **132,3** | **1,22** | pic RSS 1,97 Go (tous modèles en mémoire) |

Démarrage à froid (cache disque chaud) : 5,7 s = imports 3,9 s (torch 0,7 ; music21 + partitura
+ verovio 3,2) + poids 1,8 s (Transkun 0,3, Beat This! 0,2, Explore This! 0,1, DuET 1,2).
Les ≈ 50 s mesurées avant venaient du cache disque froid (1,6 Go de venv à lire), pas du calcul.
CLI `p2s` en sous-processus : 150,8 s mur (RTF 1,39), pic 1,46 Go.

Conclusion : DuET est désormais le premier poste (55 %), Transkun le second (31 %).

## 2. Transkun en ONNX + semi-CRF hors PyTorch

Un export communautaire existe (Hugging Face `TuesdayCrowd/transkun-onnx`, même découpage :
réseau en ONNX, frontal mel et Viterbi hors graphe) ; non utilisé : export refait ici à partir des
poids de la roue pip pour en maîtriser la parité (`scripts/export_transkun_onnx.py`, 30 lignes utiles).

- `transkun_core.onnx` (49 Mo) : features [B, 691, 229, 6] -> S [B, 90, 691, 691] (scores
  d'intervalle) + ctx [B, 90, 691, 256] ; `transkun_heads.onnx` (3,3 Mo) : vélocité, décalages fins.
- Frontal (6 fenêtres apprises, rFFT, mel, log) et semi-CRF (Viterbi arrière + retour arrière
  forcé) réécrits en numpy (`src/piano2score/fast/transkun_onnx.py`) puis en Rust.
- Constat utile : la programmation dynamique du semi-CRF ne dépend pas du segment précédent ;
  seul le retour arrière (position de départ forcée) est séquentiel. Le réseau du segment k+1
  tourne donc pendant le décodage du segment k.
- Option `p2s --transcribe-backend onnx|onnx-int8` (API : `pipeline.run(..., transcribe_backend=)`),
  défaut inchangé (`torch`). Modèles dans `data/models/onnx` (`P2S_ONNX_DIR`).

Banc A (MAESTRO test, 10 × 60 s), accord avec le MIDI PyTorch et F1 vs vérité terrain :

| Variante | notes identiques (±1 ms, même vélocité) | accord F1 attaque / attaque+fin | F1 vérité attaque / attaque+fin | temps banc A (600 s audio) | RTF |
|---|---|---|---|---:|---:|
| PyTorch (référence) | — | — | 0,9862 / 0,9232 | 237 s | 0,40 |
| ONNX fp32 (Python) | **5936 / 5936** | **1,0000 / 1,0000** | 0,9862 / 0,9232 | 188 s | 0,31 |
| ONNX int8 (couches du transformeur) | 125 / 5936 | 0,9970 / 0,9554 | 0,9842 / 0,8992 | 151 s | 0,25 |
| ONNX fp32, pas 12 s (exp.) | 0 (décalage de grille) | 0,9962 / 0,9616 | 0,9861 / **0,9329** | 103 s | 0,17 |
| ONNX fp32, pas 10 s (exp.) | 23 | 0,9957 / 0,9602 | 0,9869 / 0,9308 | 139 s | 0,23 |
| **Rust fp32** | **5936 / 5936** | **1,0000 / 1,0000** | 0,9862 / 0,9232 | 103 s | 0,17 |
| Rust fp32, pas 12 s (exp.) | 0 (même sortie que Python pas 12) | 0,9962 / 0,9616 | 0,9861 / 0,9329 | 87 s* | 0,15 |
| Rust int8 + pas 12 s | 0 | 0,9944 / 0,9230 | 0,9850 / 0,8984 | 49 s | 0,08 |

Temps Rust : processus complet (10 lancements, chargement compris). *mesuré juste après un
redémarrage de la machine (cache disque froid) ; sur T108 le pas de 12 s donne 12,5 s contre
18,8 s en fp32. Mesures banc A en une passe, machine libre.

- fp32 : parité exacte (le Viterbi rend les mêmes chemins, les écarts flottants < 1e-4 ne changent
  aucun argmax). Gain Python 1,26× seulement : le réseau domine (1,1-1,2 s par segment de 16 s
  sur 4 fils, contre ≈ 1,3 s en PyTorch) ; le reste vient du recouvrement réseau / décodage.
- int8 dynamique : tout quantifier fait chuter le F1 d'attaques à 0,83 (projections d'entrée,
  plongements de position et scorer sensibles). Quantifier seulement les 6 couches (attention + FFN)
  garde les attaques (-0,2 pt) mais perd 2,4 pts sur les fins : **non recommandé** tant qu'un
  étalonnage (quantification statique avec données MAESTRO, ou QAT) n'est pas fait.
- Découpage : segments 16 s avec pas de 8 s = chaque instant calculé deux fois. Un pas de 12 s
  divise le calcul par ≈ 1,5 et ne dégrade rien sur le banc A (fins même +1 pt) ; la sortie change
  (grille de trames décalée) : option expérimentale `P2S_TK_HOP_S` / `--hop-s`, à valider sur B/C
  avant d'en faire le défaut. Segments en parallèle : aucun gain à 4 cœurs (onnxruntime passe
  déjà linéairement de 1 à 4 fils : 4,0 -> 1,1 s par segment ; 2×2 fils : 1,06 s).
- Transcription seule de T108 en Python : PyTorch 35,1 s / 1,33 Go ; ONNX 20,7 s / 1,52 Go.
- Mémoire : `enable_mem_pattern=False` (même vitesse, -300 Mo) ; activations du réseau ≈ 0,9 Go
  par segment (attention sur 691 trames × 115 bandes), intrinsèque au modèle.

## 3. Temps (Beat This!, Explore This!) et DuET

- **Beat This!** : export ONNX trivial (`scripts/export_beats_onnx.py`, 79 Mo, T dynamique) ;
  temps et premiers temps **identiques** sur T108, même vitesse (2,6 s). Gain nul en Python ; utile
  seulement pour sortir PyTorch du service. `small0` (2 M paramètres, `P2S_BEAT_MODEL=small0`) non
  mesuré : l'étape ne pèse que 4 % du total.
- **Explore This!** : le réseau (pré-grille) s'exporte comme Beat This!, mais la grille / sous-grille
  (masques dépendant des données, Viterbi) doit être réécrite en numpy/Rust : effort S-M pour 2,5 s
  (2 %). Non fait.
- **DuET** : export ONNX faisable mais pas « raisonnable » dans cette phase : encodeur (longueur
  variable) + pas de décodeur avec cache KV (self et cross, 2 flux de mémoire, rotary), têtes
  multiples, contraintes de décodage (`constrain`) et modèle de gravure séparé, le tout appelé
  4 fois (passes mesure) : ≈ 3-5 jours avec tests de parité. Gain attendu : la génération coûte
  3 ms par pas en PyTorch (surcoût Python dominant) ; ≈ 0,5-1 ms en ONNX Runtime ou en Rust natif
  (candle) -> DuET 73 s -> 25-35 s. Gain immédiat livré : `P2S_DUET_ENCODE_THREADS=4` (encodeur
  sur 4 fils, décodage sur 1) : DuET 59,7 -> 49,7 s, **MusicXML identique octet pour octet** ;
  désactivé par défaut (valider sur machine partagée, cf. sur-souscription notée dans `score.py`).

## 4. Base Rust (`rust/`)

Workspace cargo : `p2s-transkun` (bibliothèque + binaire `p2s-transcribe`) et `p2s-engrave`
(vérification Verovio, hors membres par défaut car il compile Verovio en C++).

- Audio : symphonia (WAV, FLAC, OGG, MP3…) ; repli ffmpeg en sous-processus si la fréquence n'est
  pas 44,1 kHz. Frontal identique (realfft, rayon), ONNX via `ort` 2.0.0-rc.15 en chargement
  dynamique (`ORT_DYLIB_PATH` ; la `libonnxruntime.so` de la roue Python convient), semi-CRF
  parallèle par hauteur, têtes, fusion des segments, écriture MIDI (midly) comme pretty_midi.
- **Parité** : MIDI identiques note à note (±1 ms, même vélocité) au MIDI PyTorch sur A01, A05, A08
  et T108 (1514 notes), puis sur les 10 pièces du banc A (5936 / 5936).
- Vitesse T108 (minimum de 2-3 passes) : 18,8 s (RTF 0,17) fp32 ; 12,5 s (0,12) pas 12 s ;
  8,8 s (0,08) int8 + pas 12 s ; chargement 0,2 s ; pic 1,05 Go (0,98 Go int8). Passes répétées
  sous charge partielle (load 1,3-3,6, second agent) : +5 à +15 %. Profil : frontal 0,4 s, réseau 11,3 s, semi-CRF 0,8 s (A01, 60 s).
- Verovio depuis Rust : crate `verovio` 0.3.6 (Verovio 6.2.1 compilé depuis les sources, LGPL,
  10 min de compilation, binaire 23 Mo) : `p2s-engrave score.musicxml dir` rend T108 en 4 pages SVG
  en 0,18 s et un PDF (svg2pdf, sans cairo) en 0,34 s au total, contre 5,5 s pour la gravure
  Python actuelle (options et polices non alignées : faisabilité seulement, pas de parité visuelle).

```bash
cd rust && cargo build --release
ORT_DYLIB_PATH=$PWD/../.venv/lib/python3.13/site-packages/onnxruntime/capi/libonnxruntime.so.1.32.0 \
  target/release/p2s-transcribe audio.wav sortie.mid --models ../data/models/onnx [--int8] [--hop-s 12]
```

## 5. Profil après

T108, `--transcribe-backend onnx` + `P2S_DUET_ENCODE_THREADS=4`, modèles chargés, minimum de
2 passes (machine libre ; `data/phase1/prof_onnx_detail2/`). Sortie MIDI identique ; MusicXML
identique sur la passe DuET testée.

| Étape | avant (s) | après (s) | gain |
|---|---:|---:|---|
| transcription | 41,5 | 23,4 | ONNX + recouvrement réseau / décodage |
| temps | 5,1 | 4,6 | (bruit) |
| partition | 80,0 | 63,2 | encodeur DuET 19,6 -> 5,9 |
| gravure | 5,5 | 5,3 | |
| **total** | **132,3 (RTF 1,22)** | **96,8 (RTF 0,90)** | ×1,37, sortie inchangée |
| pic RSS (en processus) | 1,97 Go | 2,18 Go | arène onnxruntime + PyTorch encore chargé pour DuET |

Démarrage à froid après redémarrage de la machine (cache disque vide) : 36,4 s, puis 3,8 s à chaud
(sans les 0,3 s de chargement de Transkun PyTorch). Avec la transcription Rust (18,8 s) et le pas
de 12 s (12,5 s), la partie audio -> MIDI tombe à RTF 0,12-0,17 ; le total Python restant est
alors dominé par DuET (≈ 57 s, RTF 0,52).

## 6. Ce qui reste en Python et pourquoi

- **DuET** (73 s, 55 %) : PyTorch ; voir §3. Poids CC BY-NC.
- **Règles de post-traitement** (mesure v4, spelling/PSE, modulation, enharmonic, polish) : music21
  et partitura manipulent l'arbre MusicXML ; ≈ 4 500 lignes de Python, 8 s par pièce dont spelling
  6,6 s. Portage Rust = réécrire un modèle de partition minimal (mesures, voix, hauteurs
  orthographiées) + lecture/écriture MusicXML (quick-xml) : effort L, à faire règle par règle avec
  le banc B comme test de non-régression.
- **Gravure** : Verovio est appelable depuis Rust (§4) ; cairosvg (4,4 s) serait remplacé par
  svg2pdf (crate `verovio`, option `pdf`).
- **Ingestion YouTube** : yt-dlp (Python) ; côté service, accepter un fichier envoyé, ffmpeg sinon.

## 7. Architecture cible proposée (API serverless)

- **Conteneur** (Lambda image conteneur ≤ 10 Go, ou Cloud Run / Fly Machines) plutôt que zip
  Lambda (250 Mo) : binaire Rust + `libonnxruntime.so` (≈ 20 Mo) + poids ONNX (Transkun 52 Mo fp32,
  Beat This! 79 Mo, Explore This! ≈ 80 Mo) ; tant que DuET reste en PyTorch, un second conteneur
  Python (≈ 1,5 Go d'image) derrière une file.
- **Mémoire** : 2 Go suffisent à Transkun Rust (pic 1,06 Go) ; 3 Go avec DuET. Sur Lambda le CPU
  suit la mémoire (≈ 1 vCPU / 1,77 Go) : prendre 4-6 Go pour avoir 3-4 vCPU.
- **Temps** : pièce de 3 min ≈ 30 s de transcription Rust (4 vCPU) + 60-90 s DuET = sous la
  limite Lambda de 15 min, mais au-delà d'une réponse HTTP synchrone (API Gateway 29 s) :
  API asynchrone (POST -> id de tâche, file SQS, résultat en S3, sondage ou webhook).
- **Démarrage à froid** : Rust + ORT ≈ 0,5 s + lecture des poids (≈ 0,2 s depuis l'image) ;
  le conteneur Python actuel ≈ 6 s (cache chaud) à 50 s (cache froid). Garder DuET « chaud »
  (concurrence provisionnée ou instance minimale) ou le porter (phase 3).
- **Licences** : code Transkun MIT, mais poids entraînés sur MAESTRO (CC BY-NC-SA 4.0) ; poids
  DuET CC BY-NC ; Beat This! et Explore This! MIT ; Verovio LGPL-3.0 (lien dynamique ou service :
  pas d'obligation de publier le code du service) ; onnxruntime MIT. **Usage non commercial
  seulement** tant que Transkun et DuET ne sont pas ré-entraînés sur des données libres.

## 8. Plan des phases suivantes

| Phase | Contenu | Effort |
|---|---|---|
| 2 | Service Rust « audio -> MIDI + temps » : Beat This! ONNX + post-traitement minimal en Rust, Explore This! (réseau ONNX + grille en Rust), API HTTP asynchrone (axum), conteneur, déploiement de test | 1-2 sem. |
| 2b | Valider le pas de 12 s sur bancs B et C, puis le passer par défaut ; quantification statique étalonnée (int8) de Transkun | 2-3 j |
| 3 | DuET hors PyTorch : export encodeur + pas de décodeur avec cache KV (ONNX) ou portage candle ; parité MusicXML sur banc B | 1-2 sem. |
| 4 | Règles de partition en Rust (mesure v4, spelling PSE, armure, polish) sur un modèle de partition minimal + MusicXML ; banc B en non-régression ; gravure Verovio + svg2pdf | 3-5 sem. |
| 5 | Durcissement : limites de durée, files, observabilité, coûts ; licences des poids (ré-entraînement ou accord) avant tout usage commercial | 1-2 sem. |

## 9. Décision du 17/12/2026 : nouveaux défauts

- `--transcribe-backend auto` (défaut) : Transkun ONNX fp32 si `data/models/onnx/transkun_core.onnx` existe
  (régénérer avec `scripts/export_transkun_onnx.py`), sinon PyTorch. Le moteur utilisé est écrit dans `run.json`.
- Encodeur DuET sur min(4, cœurs) fils par défaut ; `P2S_DUET_ENCODE_THREADS=0` revient à l'ancien comportement.
- Vérification : B02 (Bach BWV 858), B07 (Chopin op. 53), B11 (Schubert D899/4), audio complet → MIDI et MusicXML
  identiques entre les nouveaux défauts et l'ancienne voie (PyTorch, encodeur sur 1 fil). Temps non comparables
  (machine chargée par un autre calcul).
