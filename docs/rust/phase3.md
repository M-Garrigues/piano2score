# Phase 3 : DuET hors PyTorch (ONNX Runtime, Python et Rust)

Machine de dev (4 cœurs Xeon Sapphire Rapids, 15 Go, sans GPU). **Toutes les mesures de temps ont été
faites sous charge** : un autre agent calculait en `nice -n 19` (charge moyenne 3,5 à 5,5). On donne
le minimum de 2 passes. Scripts : `scripts/export_duet_onnx.py`, `scripts/quantize_duet_onnx.py`,
`bench/phase3_duet_parity.py`, `bench/phase3_rust_parity.py` ; sorties : `data/phase3/`.

## 1. Méthode : choix ONNX plutôt que candle

DuET = encodeur (8 blocs de fusion trames <-> notes, RoPE continue et temps/hauteur) + décodeur de
8 blocs (self-attention causale, cross-attention alternée sur les flux « note » et « trame »)
+ 11 têtes (une par champ du jeton composé), génération gloutonne contrainte note par note, fenêtres
de 32 s + 8 s d'historique imposé en préfixe. Choix : **export ONNX**, car le seul risque était le
cache KV, et il se règle en sortant la boucle du graphe. Candle aurait obligé à réécrire les RoPE,
les masques et la SDPA à la main, avec un risque de parité plus grand et sans gain de vitesse
attendu : le pas de décodage est limité par la mémoire, pas par le calcul (§3).

- `duet_encoder.onnx` (303 Mo, entrées de `build_window`, longueurs dynamiques) produit les K/V de
  cross-attention déjà tournés pour les 8 blocs (`ck0..7`, `cv0..7`), les masques de mémoire et les
  têtes de gravure (probabilités de temps, phase).
- `duet_decoder_step.onnx` (126 Mo) calcule un pas : plongements, 8 × `DecoderBlock.step`,
  `final_norm`, 11 têtes concaténées. Le cache self-attention est **explicite** : `past_k{j}`,
  `past_v{j}` [1, i, 8, 64] en entrée (rangés temps d'abord, donc une tranche `[:i]` d'un tampon
  préalloué est contiguë et passée sans copie), nouvelles clés `new_k`/`new_v` [8, 1, 8, 64] en
  sortie. Deux pièges corrigés après profilage : K/V empilés en un seul tenseur (ORT les re-découpait
  à chaque pas : 64 Mo copiés par pas) et poids `in_proj` découpé dans le graphe (Split à chaque pas).
- Hors graphe, en numpy (`src/piano2score/fast/duet_onnx.py`) puis en Rust : boucle gloutonne,
  `constrain` (argmax par champ, mesure >= ancre, longueur de mesure, position < longueur,
  durée nulle réservée aux appoggiatures ; premier indice en cas d'égalité, comme `torch.argmax`).
- Gain gratuit : la passe « gravure » de DuET (`predict_engraving_frames`) ré-encodait toutes les
  fenêtres ; les sorties d'encodeur sont mises en cache par fenêtre (sans les K/V, 65 Mo/fenêtre).
- Python : `DuETOnnx` hérite de `duet.DuET` et ne remplace que `model` et `predict_engraving_frames` ;
  fenêtres, assemblage, gravure lisible et nos règles sont inchangés. La contrainte modifiée par
  `globalan.constrained_decoding` reste prise en charge (logits convertis en tenseurs).

## 2. Parité

Référence : `DuET.transcribe` PyTorch (gravure par défaut) sur les 12 extraits du banc B
(`ref_perf.mid`, ≈ 30 s, une fenêtre chacun) et sur T108 (MIDI Transkun de 108 s de Chopin
op. 10 n° 12, 4 fenêtres, 337 notes d'historique en préfixe).

| Variante | jetons identiques | MusicXML identique (hors date) | trames de gravure |
|---|---|---|---|
| ONNX fp32, Python | **5700 / 5700** (13 pièces) | **13 / 13** | max \|d\| 3e-5 |
| Rust `p2s-duet` (jetons, assemblage, trames ; MusicXML par la gravure Python de DuET) | **5700 / 5700** | **13 / 13** (assemblage identique 13/13) | max \|d\| 3e-5 |
| ONNX, décodeur int8 dynamique | 5550 / 5700 (B03 : 148/219 notes changent, B09 : 2) | 12 / 13 | — |
| ONNX, optimisations de graphe « basic » | identique (T108) | identique | — |

- Écarts flottants (ordre des réductions ORT vs PyTorch) : < 3e-5 sur les probabilités de gravure,
  aucun argmax changé sur 5700 notes × 11 champs, aucune égalité rencontrée.
- int8 : le décodage glouton propage le premier écart (B03 diverge en début d'extrait). OMR-NED du
  MusicXML brut de DuET contre la partition de référence, B03 : 0,752 (fp32) -> 0,667 (int8) ;
  identique sur les 11 autres extraits (MusicXML identiques, B09 compris). Changement de sortie, pas
  une perte mesurée, mais pas de parité : **option expérimentale seulement**.
- Test Rust : `cargo test --release -p p2s-duet` (B02, B07, B11 contre `data/phase3/torch_r1`).

## 3. Vitesse et mémoire (DuET seul sur T108, 1 passage, modèles chargés)

| Moteur | fils (enc. / déc.) | temps (s) | pic RSS | remarque |
|---|---|---:|---:|---|
| PyTorch (défaut actuel) | 4 / 1 | 118,5 | 1,10 Go | ≈ 50-57 s sur machine libre (phase 1) : la charge pénalise surtout l'encodeur torch à 4 fils |
| ONNX Python | 4 / 1 | 44,0 | 1,69 Go | |
| ONNX Python | 4 / 2 | **34,9** | 1,69 Go | défaut du moteur ONNX (`P2S_DUET_ONNX_THREADS`) |
| ONNX Python | 4 / 4 | 60,4 | 1,68 Go | sur-souscription (machine partagée) |
| ONNX Python, graphe « basic » | 4 / 2 | 39,9 | 1,69 Go | « all » (défaut) meilleur |
| ONNX Python, décodeur int8 | 4 / 2 | 24,5 | 1,60 Go | pas de parité (§2) |
| Rust `p2s-duet` (processus complet) | 4 / 1 | 43,4 | 1,40 Go | |
| Rust `p2s-duet` | 4 / 2 | **33,5** | 1,40 Go | chargement 1,2 s |
| Rust `p2s-duet` | 4 / 4 | 50,2 | 1,40 Go | |

- Sur le banc B (12 × 30 s, une passe, charge 3-5) : PyTorch 320 s, ONNX Python 109 s (décodeur
  1 fil), Rust 72 s (décodeur 2 fils).
- Profil Rust T108 (charge 3) : encodeur 12,9 s (4 fenêtres de 2000 trames, 3,2 s chacune), décodeur
  20,8 s (1851 pas, 11,2 ms/pas). L'encodeur est le prochain poste (attention pleine sur 2000 trames).
- Le pas de décodeur coûte ≈ 10 ms à 2 fils (≈ 17 ms à 1 fil) : il lit les 30 M de paramètres
  du décodeur (120 Mo fp32) et les K/V de cross-attention (65 Mo) à chaque note. C'est la bande
  passante mémoire qui borne, d'où le gain de l'int8 (poids 4× plus petits) et le peu d'écart
  Python / Rust (la boucle hôte pèse < 5 %). Le gain vient surtout de l'encodeur ONNX et du cache
  des sorties d'encodeur (plus de seconde passe d'encodage pour la gravure).
- Mémoire : +700 Mo de sessions ORT (430 Mo de poids + pré-empaquetage) et ≈ 0,6 Go d'activations
  de l'encodeur (attention sur 2001 trames). `P2S_DUET_ORT_PREPACK=0` : -150 Mo, décodeur 12 % plus
  lent ; arène désactivée : sans effet notable.

## 4. Intégration

- Python : `p2s --duet-backend onnx` (API `pipeline.run(..., duet_backend="onnx")`, variable
  `P2S_DUET_BACKEND`) ; **défaut inchangé (`torch`)**. Le moteur utilisé est écrit dans
  `run.json` (`steps.score.duet_backend`). Réglages : `P2S_DUET_ENCODE_THREADS` (4),
  `P2S_DUET_ONNX_THREADS` (2), `P2S_DUET_ORT_OPT`, `P2S_DUET_DECODER=duet_decoder_step.int8.onnx`
  (expérimental). Modèles : `scripts/export_duet_onnx.py data/models/onnx` (≈ 30 s).
- Chaîne complète T108 (`p2s T108.wav --stage score`, audio -> MusicXML final, règles comprises) :
  même MIDI, **MusicXML final et review.json identiques** entre `--duet-backend torch` et `onnx` ;
  étape partition 168,4 s -> 36,4 s, total 249 s -> 115 s (RTF 2,31 -> 1,06), une passe sous charge
  4-6 (l'étape partition PyTorch en souffre plus que les autres ; ≈ 63 s sur machine libre en phase 1).
- Rust : crate `rust/crates/p2s-duet` (lecture MIDI comme mido, fenêtres et piano-roll comme
  `build_window`, encodeur + décodeur ONNX via `ort`, boucle gloutonne, `constrain`, assemblage
  des mesures, trames de gravure) ; binaire `p2s-duet perf.mid dossier [...] [--dec-threads 2]`
  qui écrit `notes.json` (même format que DuET), `score.json`, `frames.json`, `report.json`.

```bash
cd rust && cargo build --release -p p2s-duet
ORT_DYLIB_PATH=$PWD/../.venv/lib/python3.13/site-packages/onnxruntime/capi/libonnxruntime.so.1.32.0 \
  target/release/p2s-duet ../data/bench/B/B02_Bach_Fugue_bwv_858/ref_perf.mid /tmp/b02 --models ../data/models/onnx
```

## 5. Ce qui reste

- **Gravure lisible de DuET** (`duet/readable`, 4 252 lignes : quantification, voix, mains, grille,
  orthographe, armure, mesure, mise en page, écriture MusicXML, points à relire) : encore en Python ;
  le Rust s'arrête aux jetons assemblés et aux trames. C'est la frontière de la phase 4.
- Basculer le défaut sur `onnx` : parité démontrée sur B + T108 ; à décider (proposé).
- Non testé avec `onnx` : l'analyse globale (`--global-analysis`, décodage contraint de
  `globalan.py`, pris en charge dans le code mais sans test de parité) et le découpage en chapitres.
- Rust `p2s-duet` pas encore appelé par la chaîne Python (sous-processus à brancher en phase 4).
- Vitesse : pré-remplissage des 8 s d'historique en une passe groupée (18 % des pas sur T108) et
  K/V en bf16/int8 : les deux changent l'ordre des calculs, donc à valider jeton par jeton ;
  quantification int8 étalonnée du décodeur si l'on accepte une sortie différente (§2).
- Le chemin Python ONNX importe encore torch (paquet `duet` : `build_window`, tenseurs d'interface) ;
  un service sans PyTorch passe par le binaire Rust.
- Poids DuET CC BY-NC : usage non commercial seulement (inchangé).

## 6. Phase 4 : règles de partition et gravure en Rust (estimation)

| Bloc | Python | Effort |
|---|---|---|
| Gravure lisible DuET (Score -> MusicXML : quantification, voix, mains, orthographe, armure, mise en page) | 4 252 lignes | 1,5-2 sem. |
| Nos règles (mesure v4 + Beat This!/Explore This!, armure, spelling PSE, polish, analyse globale) | ≈ 3 400 lignes | 2-3 sem. |
| Modèle de partition minimal + lecture/écriture MusicXML (quick-xml) | — | inclus ci-dessus |
| Gravure Verovio + svg2pdf (faisabilité faite en phase 1) | 278 lignes | 2-3 j |
| **Total** | | **4-5 sem.** |

L'oracle est désormais simple : jetons Rust identiques à PyTorch, donc chaque module porté doit
rendre le MusicXML du banc B **octet pour octet** (hors date), règle par règle.

## Décision du 17/12/2026 : DuET ONNX par défaut

`--duet-backend auto` (défaut) : DuET ONNX si `data/models/onnx/duet_encoder.onnx` existe (`scripts/export_duet_onnx.py`),
sinon PyTorch. Vérification complémentaire : medley Mass Effect (8 min 45, 8 chapitres) → MusicXML complet et
8 chapitres identiques à la sortie PyTorch (v4) ; étape partition 135 s → 92 s (machine chargée).
