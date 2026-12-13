# Banc d'essai — v2 : mesure et armure (12/12/2026)

Objet : corriger les deux principaux défauts mesurés par le banc B de la v1 (`rapport.md`, §4) — le niveau
métrique (mesures doublées, chiffrage faux) et l'armure (enharmonie, modulations passagères) — sans toucher à la
justesse des notes ni à la présentation. Le rapport v1 est conservé tel quel ; ses chiffres et tableaux d'origine
sont dans `v1/` (copies de `bench_*.csv` et `tableaux.md`).

- **Avant** (`p2s_base`) : chaîne du commit 8f1d586 (HEAD avant ce travail, gravure v1 comprise), obtenue en
  désactivant les trois nouvelles règles (`--disable-rules meter,modulation,enharmonic`), **sur le même MIDI de jeu**
  que « après » : l'écart mesuré est celui des seules règles nouvelles.
- `p2s_v1` : sorties du banc v1 (`rapport.md`), produites au commit cfb4bef, **avant** les règles de gravure du
  commit f444386 ; gardées pour mémoire (`data/bench_runs/p2s_v1/`, chiffres identiques à `v1/bench_B.csv`).
- **Après** (`p2s`) : chaîne actuelle = 8f1d586 + Beat This! + règles `meter`, `modulation`, `enharmonic`
  (`docs/pipeline-rapport.md` §10). Banc B relancé en entier (audio et MIDI de référence), `P2S_THREADS=2`,
  `P2S_DUET_THREADS=2`, comme la v1. Banc A non relancé : l'étape audio → MIDI n'a pas changé (F1 des notes sur les
  extraits B identique au millième : 0,990 / 0,938).
- **Ablations** (`p2s_sans_<règle>`) : chaîne actuelle avec une règle désactivée, même MIDI (`bench/ablation_v2.py`).
- Tableau détaillé généré : `avant_apres_v2.md` (`bench/compare_v2.py`) ; tableaux bruts mis à jour :
  `tableaux.md`, `bench_B.csv`, `bench_D.csv`.

## 1. Résumé

| Critère (banc B, chaîne complète depuis l'audio, 12 extraits) | banc v1 (cfb4bef) | avant (8f1d586) | après | Écart avant → après |
|---|---|---|---|---|
| OMR-NED moyen ↓ | 0,550 | 0,541 | **0,418** | −0,123 (−23 %) |
| OMR-NED notes et silences ↓ | 0,523 | 0,523 | **0,394** | −0,129 |
| MV2H moyen ↑ (11 extraits) | 0,862 | 0,862 | **0,900** | +0,038 |
| MV2H métrique ↑ | 0,719 | 0,719 | **0,815** | +0,096 |
| MV2H harmonie ↑ | 0,815 | 0,815 | **0,907** | +0,092 |
| Chiffrage juste | 10/12 | 10/12 | **11/12** | +1 |
| Armure juste | 8/12 | 8/12 | **11/12** | +3 (seuil ≥ 10/12 atteint) |
| Nombre de mesures à ±10 % | 8/12 | 8/12 | **10/12** | +2 |
| Vérifications de présentation /10 | 9,08 | 9,08 | **9,67** | +0,58 |
| F1 attaques / attaque+fin (extraits B) | 0,990 / 0,938 | id. | 0,990 / 0,938 | identique |
| Extraits dont l'OMR-NED se dégrade | | | **1** (Schumann, +0,014) | |

Rubato (référence v1) : OMR-NED 0,513, MV2H 0,805, chiffrage 6/12, armure 8/12 : **la chaîne passe nettement devant
Rubato sur le banc B** (elle était à égalité en v1).

Depuis le MIDI de jeu de référence (niveau i, sans audio, donc sans correction de mesure) : OMR-NED 0,542 → 0,525,
MV2H 0,858 → 0,876, armure 7/12 → 10/12 ; chiffrage et nombre de mesures inchangés (10/12 et 8/12).

## 2. Avant / après par extrait (audio)

| Extrait | OMR-NED avant → après | MV2H | Mesures (réf.) | Chiffrage (réf.) | Armure (réf.) | Ce qui a changé |
|---|---|---|---|---|---|---|
| Bach, Prélude BWV 862 | 0,095 → **0,085** | 0,975 → 0,975 | 18 → 18 (18) | 3/4 (3/4) | −4/−3 → **−4** (−4) | `modulation` : plus de mi♭ m. 9–18 |
| Bach, Fugue BWV 858 | 0,811 → **0,211** | 0,801 → **0,899** | 14 → **7** (7) | 4/4 (4/4) | −6 → **+6** (+6) | `meter` (MIDI ×0,5) + `enharmonic` |
| Beethoven op. 10/1 (5-1) | 0,795 → 0,795 | 0,820 | 14 → 14 (28) | 4/4 (3/4) | −3 | non corrigé ; 2 points `meter` (basse priorité) |
| Beethoven op. 14/2 (10-1) | 0,883 → **0,402** | 0,843 → **0,897** | 23 → **22** (22) | 4/4 → **2/4** (2/4) | +1 | `meter` (MIDI ×0,51 puis 4/4 → 2/4) |
| Beethoven op. 31/1 (16-1) | 0,138 → 0,138 | 0,982 | 36 (36) | 2/4 | +1 | – |
| Chopin op. 10/12 | 0,504 → 0,504 | 0,880 | 16 (16) | 4/4 | −3 | – |
| Chopin Polonaise op. 53 | 0,382 → **0,151** | 0,785 → **0,985** | 16 (16) | 3/4 | +5/−4 → **−4** (−4) | `modulation` : ouverture chromatique |
| Debussy, *Pour le piano* I | 0,439 → 0,439 | 0,862 | 25 (25) | 3/4 | 0 | – |
| Liszt S145/2 | 0,564 → 0,564 | – | 34 (29) | 6/8 | +3 | non corrigé (6/8 ↔ 9/8, aucun signalement) |
| Rachmaninov op. 23/6 | 0,869 → **0,693** | 0,828 → **0,892** | 19 → **9** (9) | 4/4 | −3 | `meter` (MIDI ×0,5) |
| Schubert D899/4 | 0,846 → 0,846 | 0,794 | 19 (19) | 3/4 | +5 (−4) | non corrigé (voir §4) |
| Schumann, Toccata | 0,171 → *0,185* | 0,918 | 30 (30) | 2/4 | 0/−3 → **0** (0) | `modulation` : plus de 3♭ m. 14–17 ; **OMR-NED en hausse** (§4) |

## 3. Effet de chaque règle (ablation, audio, même MIDI de jeu)

| Variante | OMR-NED ↓ | MV2H ↑ | MV2H métrique | MV2H harmonie | Chiffrage | Armure | Mesures ±10 % |
|---|---|---|---|---|---|---|---|
| avant (aucune des trois) | 0,541 | 0,862 | 0,719 | 0,815 | 10/12 | 8/12 | 8/12 |
| après (les trois) | **0,418** | **0,900** | 0,815 | 0,907 | 11/12 | 11/12 | 10/12 |
| sans `meter` | 0,524 | 0,881 | 0,719 | 0,906 | 10/12 | 11/12 | 8/12 |
| sans `modulation` | 0,437 | 0,882 | 0,815 | 0,816 | 11/12 | 9/12 | 10/12 |
| sans `enharmonic` | 0,473 | 0,900 | 0,815 | 0,907 | 11/12 | 10/12 | 10/12 |

**Chaque règle améliore la moyenne** (retirer `meter`, `modulation` ou `enharmonic` coûte +0,106, +0,019 et +0,055
d'OMR-NED) : les trois restent activées par défaut.

## 4. Ce qui reste faux, et régressions

- **Régression 1 — Schumann, Toccata (`modulation`)** : OMR-NED 0,171 → 0,185 (audio), 0,167 → 0,180 (MIDI). L'armure
  est désormais juste partout (do majeur, plus de 3 bémols en m. 14–17), mais dans ces 4 mesures DuET réorthographie
  alors les notes altérées autrement que l'édition (+108 « wrong note » contre −14 altérations et −8 armures fausses
  dans le détail musicdiff). La règle reste bénéfique en moyenne (ablation) ; l'orthographe des notes dans un passage
  modulant sans changement d'armure est un point à reprendre (spellfit de DuET).
- **Régression 2 — Bach BWV 858 depuis le MIDI seul** : OMR-NED 0,810 → 0,834. Sans audio, la mesure reste doublée
  (14 mesures) ; l'armure passe de −6 à +6 (juste), mais sur une partition aux valeurs toutes fausses, la
  réorthographier ajoute des différences (même effet que `whatif_armure.json` en v1 : 0,81 → 0,87).
- **Sans audio, pas de correction de la mesure.** Beat This! sur un rendu synthétique du MIDI s'est montré peu
  fiable (il reproduit l'erreur de pulsation de DuET sur Bach et Rachmaninov, et en invente une sur Chopin op. 10/12) :
  il ne sert qu'à des signalements de basse priorité.
- **Beethoven op. 10/1 (3/4 lu en 4/4)** : Beat This! entend 3 temps par mesure, mais ses temps sont irréguliers sur ce
  début (pauses, fusées), donc jugés peu fiables ; aucun facteur d'étirement essayé (×0,5 ; ×1,5 ; ×1,67 ; ×2) n'amène
  DuET au 3/4. Le désaccord est maintenant **signalé** (2 points `meter`, basse priorité) ; il ne l'était pas.
- **Liszt S145/2** : 34 mesures au lieu de 29 (6/8 → 9/8 non détecté) ; Beat This! est d'accord avec DuET, rien n'est
  signalé.
- **Schubert D899/4 (+5 au lieu de −4)** : ce n'est pas une erreur d'enharmonie. L'équivalent enharmonique de
  5 dièses (sol♯ mineur) est 7 bémols (la♭ mineur) ; l'édition écrit la♭ mineur avec l'armure de la♭ majeur
  (4 bémols) parce que la pièce entière est en la♭ majeur. Sur 30 s entièrement en mineur, aucune règle locale ne
  justifie −4 sans casser d'autres cas (sol♯ mineur à 5 dièses est l'usage courant : Chopin op. 28 n° 12, *La
  Campanella*). Gain potentiel connu : 0,85 → 0,40 (`whatif_armure.json`).
- **Choix 2/4 / 4/4** quand Beat This! compte deux fois moins de temps par mesure que DuET : règle de tempo (2/4 si la
  noire est plus rapide que 84) calée sur 3 cas (Beethoven op. 14/2 à 89 : 2/4 ; Rachmaninov à 77 et Bach à 57 : 4/4).
  Risque de surapprentissage ; chaque cas est signalé (`meter`, priorité moyenne).
- **Signalements `meter`** (audio) : 10 points sur 5 extraits, dont 3 de haute priorité (les trois corrections de
  pulsation appliquées) ; Bach et Rachmaninov portent un point « 2/4 ou 4/4 ? » de priorité moyenne ; Polonaise et
  Beethoven op. 10/1 deux points de basse priorité chacun (temps Beat This! irréguliers). En v1 : aucun.

## 5. Banc D — surcoût de Beat This! (machine au calme, 4 CPU, `P2S_THREADS=2`, `P2S_DUET_THREADS=2`)

| Fichier | Audio | Beat This! | Transkun | DuET (+ gravure DuET) | Total v1 → v2 | RTF v1 → v2 | Pic RSS v1 → v2 |
|---|---|---|---|---|---|---|---|
| Extrait Bach (A05) | 60 s | **4,0 s** (RTF 0,066) | 47,9 → 52,1 s | 15,0 → 15,3 s | 64,6 → 73,2 s | 1,08 → 1,22 | 1,35 → 1,42 Go |
| Chopin op. 10/12 entier | 156 s | **7,2 s** (RTF 0,046) | 96,2 → 104,5 s | 67,0 → 60,4 s | 169,1 → 177,2 s | 1,08 → 1,13 | 1,39 → 1,43 Go |

- Beat This! coûte **4–7 s par fichier** (RTF 0,05–0,07 sur 2 fils ; 0,037 sur 4 fils pour le medley de 8:36),
  plus ≈ 80 Mo de mémoire. Le chargement du modèle est compris.
- L'essentiel de l'écart de total vient de Transkun (+4 à +8 s), étape **inchangée** : c'est la variance de mesure
  d'une machine virtuelle partagée, pas un effet de la v2.
- Le second passage DuET (règle `meter`) ne tourne que sur désaccord (3 extraits B sur 12, 1 chapitre sur 8 du
  medley) : +5 à +8 s sur un extrait de 30 s. Aucun des deux fichiers du banc D ne l'a déclenché.
- Sans audio (`--midi` seul), le rendu synthétique du MIDI ajoute ≈ 2 s (Beat This! : 4,7 s en moyenne sur les
  extraits B contre 2,6 s depuis l'audio).

## 6. Non-régression hors banc

- **Chopin op. 28 n° 4** (`out/chopin_v3`, mêmes options que `out/chopin_v2`) : MusicXML **identique octet pour
  octet** à la v2 (Beat This! d'accord avec DuET ; un point `meter` de basse priorité sur le niveau de la mesure).
- **Medley Mass Effect** (`out/mass_effect_medley_v3`, hors dépôt) : 7 morceaux sur 8 identiques à la v2 ; un seul
  changement, *I Was Lost Without You*, refait par le second passage (MIDI ×0,51) : 21 → 16 mesures. En v2, la seconde
  moitié était écrite en valeurs doublées à ♩ = 58 (21 mesures × 4 temps à ♩ ≈ 60 = 84 s pour 63 s de jeu) ; en v3,
  les arpèges de main gauche sont en doubles croches et la durée écrite correspond au jeu (16 × 4 temps ≈ 64 s).
  Plus juste, mais plus dense à lire ; signalé (haute priorité). Même mise en page (13 pages, sommaire inchangé).
  Temps (`--midi` + audio, machine au calme, Beat This! sur 4 fils) : 217,6 s contre 194,5 s en v2 (Beat This! 18,9 s,
  décodage audio 0,9 s, second passage DuET du chapitre 5 ≈ 4 s).
  4 points `meter` (2 de haute priorité : chapitre 3, pulsation douteuse non corrigée ; chapitre 5, correction).


> *Note ultérieure* : le checkpoint Beat This! `final0` a été entraîné sur des données incluant ASAP, et DuET a vu 11 des 12 pièces du banc B. Les gains de chiffrage ci-dessus sont donc optimistes ; voir `rapport-C.md` (œuvres non vues : OMR-NED 0,573 contre 0,419) et `rapport-v3.md`.
