# Banc d'essai qualité — piano2score

Mesure, dans l'ordre de priorité : 1) la qualité de transcription des notes, 2) la qualité de la
partition (contenu et présentation), 3) la vitesse. Protocole : `docs/recherche/03-existant-ingestion-evaluation.md` §3.4.
Résultats commentés : [`results/rapport.md`](results/rapport.md) (v1), [`results/rapport-v2.md`](results/rapport-v2.md)
(v2 : mesure et armure, avant / après), [`results/rapport-C.md`](results/rapport-C.md) (banc C, conditions réelles) et
[`results/rapport-E.md`](results/rapport-E.md) (banc E, sans fuite : **le chiffre de partition à citer**) ; tableaux bruts : `results/tableaux.md`, `results/*.csv`,
`results/avant_apres_v2.md` ; chiffres d'origine de la v1 : `results/v1/`.

| Banc | Données | Systèmes | Métriques |
|---|---|---|---|
| A — notes | MAESTRO v3, split test : 60 premières s de 10 pièces (un compositeur chacune) | `p2s --stage midi`, Rubato (mode `midi`) | `mir_eval` F1 attaque, attaque+fin, attaque+fin+vélocité |
| B — partition | 12 œuvres ASAP dont l'audio est dans le split test MAESTRO ; extraits ≈ 30 s coupés sur une barre de mesure (annotations ASAP) | niveau ii (audio) : `p2s`, Rubato (mode `score`) ; niveau i (MIDI de jeu de référence) : `p2s --midi`, import MIDI naïf music21 | OMR-NED (`musicdiff`), MV2H (Java, non aligné), 10 vérifications de présentation, F1 notes sur l'extrait |
| D — vitesse | exécutions des bancs A et B | idem | RTF par étape (`timings.json`), temps total du processus, pic de RSS |
| C1 — audio dégradé | extraits A et B + 11 dégradations reproductibles (codecs Opus/AAC, réverbération, micro de téléphone, désaccord, piano droit échantillonné, combinaison) | `p2s` (chaîne complète) | mêmes métriques que A et B, écart apparié à l'audio propre |
| C2 — enregistrements réels | 12 enregistrements acoustiques sous licence libre (Wikimedia Commons, Musopen/archive.org), partitions **kern / PDMX ; manifeste `c2_manifest.json` | `p2s` | OMR-NED, MV2H, vérifications, F1 d'attaques approché (partition alignée par DTW) |
| C3 — évaluation humaine | cas réels sans vérité (medley Mass Effect, local) + étalonnage C2 | `p2s` | grille 1–5 (justesse, rythme, lisibilité, mains, globale), `c3_eval_humaine/` |
| E — sans fuite | 19 extraits de ≈ 60 s (16 œuvres : Bach, Scarlatti, Chopin) d'enregistrements MAESTRO test/validation absents d'ASAP, œuvres absentes d'ASAP et de PERiScoPe avec partition ; partitions **kern libres ; manifeste `e_manifest.json` | `p2s` (défaut), `p2s --key-authors`, Rubato | OMR-NED, MV2H, MUSTER, orthographe, vérifications (chiffrage, armure, nombre de mesures…), F1 de notes ; IC 95 % bootstrap par œuvre |

## Installation (une fois)

```bash
cd /home/user/piano2score
uv venv -p 3.11 .venv-bench
VIRTUAL_ENV=.venv-bench uv pip install mir_eval remotezip pretty_midi music21 musicdiff partitura psutil pandas numpy soundfile \
  librosa tabulate   # les deux derniers : banc C

# MV2H (Java) et données
mkdir -p data/tools && git clone --depth 1 https://github.com/apmcleod/MV2H.git data/tools/MV2H && make -C data/tools/MV2H
git clone --depth 1 https://github.com/CPJKU/asap-dataset.git data/asap
mkdir -p data/maestro && cd data/maestro && \
  curl -O https://storage.googleapis.com/magentadata/datasets/maestro/v3.0.0/maestro-v3.0.0.csv && \
  curl -O https://storage.googleapis.com/magentadata/datasets/maestro/v3.0.0/maestro-v3.0.0-midi.zip && cd ../..

# Rubato (AGPL-3.0), référence de comparaison, dans son propre venv, PyTorch CPU
git clone --depth 1 https://github.com/nctamer/rubato-transcription.git data/rubato-src
uv venv -p 3.11 .venv-rubato
VIRTUAL_ENV=.venv-rubato uv pip install --index-url https://download.pytorch.org/whl/cpu \
  --extra-index-url https://pypi.org/simple torch numpy scipy soundfile
VIRTUAL_ENV=.venv-rubato uv pip install ./data/rubato-src
mkdir -p data/rubato && curl -L -o data/rubato/rubato.ckpt \
  https://github.com/nctamer/rubato-transcription/releases/download/v1/rubato.ckpt   # 816 Mo
```

Notre chaîne est appelée en sous-processus : `.venv/bin/p2s` (contrat : `p2s <fichier> -o <dossier> [--stage midi|score|pdf] [--midi perf.mid]`).

## Lancer

```bash
.venv-bench/bin/python bench/run.py all          # tout, rejouable et idempotent
# ou par étapes :
.venv-bench/bin/python bench/run.py prepare      # ~1,6 Go de WAV MAESTRO extraits par HTTP Range (pas le zip de 108 Go)
.venv-bench/bin/python bench/run.py systems --systems rubato,naive_m21,p2s [--force]
.venv-bench/bin/python bench/run.py eval         # métriques + tableaux
```

- Les exécutions réussies ne sont pas refaites (sauf `--force`) ; les métriques coûteuses sont mises en cache
  (`eval_*.json` à côté de chaque sortie, invalidé si la sortie change). Pour évaluer une nouvelle version de la
  chaîne : `run.py systems --systems p2s --force && run.py eval`.
- Variables : `BENCH_RUBATO_THREADS` (défaut 2), `P2S_THREADS` et `P2S_DUET_THREADS` (fixés à 2 par défaut par
  `systems.py`, pour des mesures reproductibles), `BENCH_P2S_TIMEOUT` (s, défaut 1800).
- Banc D « au calme » : `run.py systems --systems timing` (extrait de 60 s + pièce entière de 156 s, p2s et Rubato),
  à lancer quand la machine n'a pas d'autre charge ; c'est la seule source de chiffres de vitesse à citer.
- Durée indicative (4 CPU) : Rubato ≈ 30 min pour les bancs A+B ; p2s ≈ 1–3 min par extrait ; évaluation ≈ 1 h la
  première fois (MV2H et `musicdiff` lents sur les sorties très fausses ; délai MV2H de 240 s), quelques secondes ensuite (cache).
- Expérience annexe : `bench/whatif_armure.py` (gain d'OMR-NED si l'armure enharmonique était corrigée).
- **v2 (mesure et armure)** : `bench/ablation_v2.py [meter,modulation,enharmonic,base]` exécute la chaîne actuelle
  avec une règle désactivée (`p2s_sans_<règle>`) ou les trois (`p2s_base`, équivalent du commit 8f1d586), sur le MIDI
  de jeu de l'exécution `p2s` ; `run.py eval` les évalue s'ils existent ; `bench/compare_v2.py` écrit
  `results/avant_apres_v2.md`. Les sorties du banc v1 sont gardées dans `data/bench_runs/p2s_v1/` (système `p2s_v1`).
  `p2s` a besoin de `beat-this` dans `.venv` (dépendance du paquet).


- **v4 (mesure robuste, `--meter-robust`)** : `bench/meter_v4.py diag|run|bars|eval|report`
  (diagnostic Beat This!/Explore This!/DuET contre les premiers temps de référence, puis avant/après sur
  les œuvres non vues, C1, C2 et B vu) ; `bars` et `run` dans `.venv`, `eval` et `report` dans
  `.venv-bench`. Sorties : `data/bench_v4/`, `results/meter_v4_*.csv|md`, rapport `results/rapport-v4.md`.
- **v5 (orthographe et armure, PSE réimplémenté)** : `bench/spell_v5.py run|apply|eval|report`
  (`run` : DuET relancé avec le réglage d'armure des auteurs, `bench/v5_runner.py` ; `apply` : variantes PSE
  en post-traitement du MusicXML ; « base » = sorties `data/bench_v4/runs/`, identiques à la chaîne par
  défaut actuelle). Métrique ajoutée : `metrics.spelling` (taux d'orthographe des hauteurs par alignement
  des suites MIDI). Sorties : `data/bench_v5/`, `results/spell_v5_*.csv|md`, rapport `results/rapport-v5.md`.

## Banc C — conditions réelles

Installation supplémentaire : `VIRTUAL_ENV=.venv-bench uv pip install librosa tabulate` (le piano droit
CC0 et les partitions **kern sont clonés automatiquement ; les partitions PDMX sont extraites en flux du
`mxl.tar.gz` de Zenodo, 1,9 Go lus, ≈ 5 Mo gardés).

```bash
.venv-bench/bin/python bench/run.py C                                  # C1 + C2 : préparation, p2s, éval, tableaux
.venv-bench/bin/python bench/run.py C --part c1 --step prepare         # audios dégradés seulement
.venv-bench/bin/python bench/run.py C --part c1 --conditions clean,reverb_hall --step systems
.venv-bench/bin/python bench/run.py C --step report                    # results/tableaux_C.md
.venv-bench/bin/python bench/c2_validate_align.py                      # contrôle de l'alignement C2 sur le banc B
.venv-bench/bin/python bench/c3_kit.py pack --session S01 --avec-references   # session d'évaluation humaine
.venv-bench/bin/python bench/c3_kit.py agrege --session S01
```

- **C1** (`c1.py`, `degrade.py`, `sfz_render.py`) : conditions définies dans `degrade.CONDITIONS` (graines
  dérivées du nom de condition et d'extrait, RI synthétiques, codecs ffmpeg dont la version est consignée dans
  `results/c1_conditions.json`, SHA-256 de chaque audio dans `results/c1_audio_sha256.csv`). Le désaccord est
  une variation de vitesse : le MIDI de référence est recalé du même facteur (vérité exacte). Le « piano droit »
  rejoue le MIDI de référence avec les échantillons FreePats *Upright Piano KW* (CC0). 300 exécutions p2s
  (12 conditions × 25 extraits : 10 A, 12 B et 3 œuvres du test de DuET `T01–T03`, ajoutées contre la fuite
  d'entraînement ; ≈ 1 à 2 min chacune sur 4 CPU, 2 en parallèle, `BENCH_C_WORKERS`).
- **C2** (`c2.py`, manifeste `c2_manifest.json`) : URL, licence, SHA-1 de chaque enregistrement ; dépôt + commit
  ou chemin PDMX + SHA-256 de chaque partition ; réglages d'extrait. L'extrait est découpé sur une barre de
  mesure trouvée par DTW (chromas) entre l'audio et la partition rendue au piano échantillonné, sans passer par
  notre transcription ; validé sur le banc B (`results/c2_validation_alignement.csv`). Wikimedia Commons limite
  le débit (HTTP 429, `Retry-After` 600 s) : `c2.py` attend et réessaie (`BENCH_C2_RETRIES`, 8 par défaut,
  0 pour sauter). Au 13/12/2026, 8 extraits sur 18 évalués ; les 10 autres (Commons) restent au manifeste.
- **C3** (`c3_eval_humaine/`, `c3_kit.py`) : procédure, grille et liste de cas ; les œuvres protégées restent
  en local (`out/`, `data/`), seules les notes agrégées vont dans `results/`.
- Sorties : `data/bench_c/` (audios, références), `data/bench_runs/p2s_c1|p2s_c2/` ; résultats :
  `results/bench_C1.csv`, `results/bench_C2.csv`, `results/tableaux_C.md`.

## Banc E — sans fuite

Les bancs B (11/12 œuvres vues par DuET) et v4 « non vu » (œuvres du test de Beyer, mais présentes avec la
partition ASAP dans PERiScoPe et dans le split *train* de PianoCoRe) surestiment DuET ; Beat This! / Explore This!
(`final0`) ont vu tout ASAP. Le banc E ne garde que de la musique qu'aucun modèle de la chaîne ni Rubato n'a vue.

```bash
.venv-bench/bin/python bench/run.py E                      # check, prepare, systems, eval, report
.venv-bench/bin/python bench/run.py E --step check         # contrôle de fuite -> results/e_proprete.csv
.venv-bench/bin/python bench/run.py E --step systems --systems p2s,p2s_keyauth   # ou rubato
.venv-bench/bin/python bench/run.py E --step eval          # -> results/bench_E.csv, results/tableaux_E.md
```

- **Critères** (détail par modèle dans `rapport-E.md`) : enregistrement du split test (ou validation) de
  MAESTRO v3 → jamais entraîné par Transkun ni Rubato (MAESTRO *train* seulement) ; enregistrement absent
  d'ASAP → absent des données de Beat This! / Explore This! (leur seule source de piano classique MAESTRO) ;
  œuvre absente d'ASAP et sans interprétation **avec partition** dans PERiScoPe v1.0 (métadonnées publiques
  SyMuPe) → absente des données appariées de DuET, hors Gangqinpu (liste non publique : risque résiduel) ;
  partition **kern (pas PDMX, que Rubato a vu en audio synthétique).
- **Préparation** (`bench/e.py`) : MIDI de partition au tempo nominal aligné par DTW (début ancré, fin libre)
  sur le MIDI de jeu MAESTRO ; reprises dépliées si le coût baisse (listes Humdrum `*>[…]` dépliées par
  `humdrum_expand`, music21 n'y arrive pas) ; K mesures pour 45-66 s (cible 60 s) ; fin calée sur l'attaque
  jouée la plus proche de la barre K+1. Contrôles : `note_ratio` (notes jouées / notes de partition) et
  `align_match` (part des notes de partition retrouvées à ±250 ms) dans `results/e_excerpts.csv`.
  Vérité de notes exacte (MIDI Disklavier recadré).
- Exclus (champ `exclude` du manifeste) : BWV 877 prélude (encodage **kern sans portées) et les 5 extraits à partition PDMX (Scarlatti K. 213, Haydn Hob. XVI:20 et XVI:24),
  l'archive mxl de PDMX (Zenodo) répondant HTTP 403 au 17/12/2026. Références **kern « une spine par voix »
  (fugues) ramenées à deux portées par `two_staves`.
- Exécutions : `data/bench_runs/e/{p2s,p2s_keyauth,rubato}/<extrait>/` ; `p2s_keyauth` réutilise le
  `performance.mid` de `p2s` (seule l'armure change). Fils : 1 par défaut (`P2S_THREADS`, `P2S_DUET_THREADS`,
  `BENCH_RUBATO_THREADS`).

## Arborescence

- `bench/` : code (`prepare.py` données, `systems.py` exécution, `metrics.py` métriques, `evaluate.py`, `report.py`, `timed.py`).
- `data/bench/` : extraits préparés (`audio.wav`, `ref*.mid`, `ref_score.musicxml`, `meta.json`, `manifest.json`).
- `data/bench_runs/<système>/<banc>/<extrait>/` : sorties des systèmes + `bench_run.json` (temps, mémoire) + caches d'évaluation.
- `bench/results/` : résultats légers versionnés (CSV, JSON, Markdown).

## Détails de méthode

- **Banc A** : MIDI de référence MAESTRO recadré sur [0, 60 s[ (notes dont l'attaque est dans la fenêtre) ;
  durées prolongées par la pédale de sustain (CC64 ≥ 64), des deux côtés, comme dans l'évaluation usuelle de MAESTRO.
- **Banc B** : l'extrait audio s'arrête 30 ms avant le premier temps de la mesure K+1 (annotations ASAP), la partition
  de référence est recadrée sur les K premières mesures (anacrouse comprise) ; on s'arrête avant toute reprise.
  Le décalage entre MIDI ASAP et audio MAESTRO est recalé sur les attaques (il vaut parfois `start` − 0,5 s).
- **OMR-NED** : `musicdiff` (détail `Default` = tous les symboles), plus une variante « notes et silences seulement ».
- **MV2H** : conversion MusicXML → format texte MV2H par notre code (tempo fictif 120 noires/min, voix = (portée,
  voix MusicXML), hiérarchie métrique tirée du chiffrage, tonalité = armure en majeur), puis `mv2h.Main -a` (DTW).
- **MUSTER** : `metrics.muster()` (enveloppe Python de TimFelixBeyer/amtevaluation, clonée dans
  `data/tools/amtevaluation` et installée dans `.venv-bench` : `uv pip install -p .venv-bench/bin/python
  data/tools/amtevaluation`) ; taux d'erreur en % (`muster_newmean` = hauteur, manquantes, en trop, attaques,
  fins, voix). Utilisé par `meter_v4.py` ; insensible aux barres de mesure (alignement note à note).
- **Vérifications de présentation** (`metrics.presentation`) : chiffrage et armure dominants corrects, nombre de mesures
  à ±10 %, deux portées, part de n-olets et de notes ≤ triple croche pas plus de 5 points au-dessus de la référence,
  altérations cohérentes avec l'armure, notes dans une portée plausible, accords jouables (≤ 19 demi-tons par
  portée), silences par mesure ≤ 2 × référence.

## Licences

Banc C : licences de chaque enregistrement et partition dans `c2_manifest.json` (CC BY-SA, CC0, domaine public ;
partitions **kern de C. S. Sapp en CC BY-NC-SA 4.0, comme ASAP) ; piano droit FreePats CC0 ; rien de tout cela
n'est versionné, seuls les manifestes le sont. Banc E : MAESTRO (CC BY-NC-SA) ; partitions **kern NIFC (CC BY 4.0),
C. S. Sapp et humdrum-tools (usage interne) ; métadonnées PERiScoPe (CC BY-NC-SA) lues pour le contrôle de fuite.


MAESTRO, ASAP et (n)ASAP sont en CC BY-NC-SA 4.0 : les données restent dans `data/` (ignoré par git), ne sont ni
redistribuées ni utilisées pour entraîner. Rubato est sous AGPL-3.0 (code et poids) : utilisé ici seulement comme
référence de mesure, dans un venv séparé, sans lien avec le code de la chaîne.
