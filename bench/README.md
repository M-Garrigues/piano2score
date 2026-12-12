# Banc d'essai qualité — piano2score

Mesure, dans l'ordre de priorité : 1) la qualité de transcription des notes, 2) la qualité de la
partition (contenu et présentation), 3) la vitesse. Protocole : `docs/recherche/03-existant-ingestion-evaluation.md` §3.4.
Résultats commentés : [`results/rapport.md`](results/rapport.md) (v1) et [`results/rapport-v2.md`](results/rapport-v2.md)
(v2 : mesure et armure, avant / après) ; tableaux bruts : `results/tableaux.md`, `results/*.csv`,
`results/avant_apres_v2.md` ; chiffres d'origine de la v1 : `results/v1/`.

| Banc | Données | Systèmes | Métriques |
|---|---|---|---|
| A — notes | MAESTRO v3, split test : 60 premières s de 10 pièces (un compositeur chacune) | `p2s --stage midi`, Rubato (mode `midi`) | `mir_eval` F1 attaque, attaque+fin, attaque+fin+vélocité |
| B — partition | 12 œuvres ASAP dont l'audio est dans le split test MAESTRO ; extraits ≈ 30 s coupés sur une barre de mesure (annotations ASAP) | niveau ii (audio) : `p2s`, Rubato (mode `score`) ; niveau i (MIDI de jeu de référence) : `p2s --midi`, import MIDI naïf music21 | OMR-NED (`musicdiff`), MV2H (Java, non aligné), 10 vérifications de présentation, F1 notes sur l'extrait |
| D — vitesse | exécutions des bancs A et B | idem | RTF par étape (`timings.json`), temps total du processus, pic de RSS |
| C — vidéos réelles | _à faire_ | | |

## Installation (une fois)

```bash
cd /home/user/piano2score
uv venv -p 3.11 .venv-bench
VIRTUAL_ENV=.venv-bench uv pip install mir_eval remotezip pretty_midi music21 musicdiff partitura psutil pandas numpy soundfile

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
- **MUSTER** : non intégré — l'outil de référence (binaires C++ de Nakamura) n'est pas distribué sur PyPI/GitHub
  sous une forme installable ici ; MV2H couvre les mêmes aspects (voix, valeurs, métrique).
- **Vérifications de présentation** (`metrics.presentation`) : chiffrage et armure dominants corrects, nombre de mesures
  à ±10 %, deux portées, part de n-olets et de notes ≤ triple croche pas plus de 5 points au-dessus de la référence,
  altérations cohérentes avec l'armure, notes dans une portée plausible, accords jouables (≤ 19 demi-tons par
  portée), silences par mesure ≤ 2 × référence.

## Licences

MAESTRO, ASAP et (n)ASAP sont en CC BY-NC-SA 4.0 : les données restent dans `data/` (ignoré par git), ne sont ni
redistribuées ni utilisées pour entraîner. Rubato est sous AGPL-3.0 (code et poids) : utilisé ici seulement comme
référence de mesure, dans un venv séparé, sans lien avec le code de la chaîne.
