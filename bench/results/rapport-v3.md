# Rapport v3 — Analyse globale de la mesure et de l'armure (`--global-analysis`)

Date : 13/12/2026. Objet : défauts n° 1 (mesure / pulsation décidées par fenêtres de 32 s) et n° 3 (armure
incohérente sur la pièce) du rapport v2. Méthode détaillée : `docs/pipeline-rapport.md` §11. Code :
`src/piano2score/globalan.py` (nouveau), `score.py`, `keys.py` (paramètre `protect`), `pipeline.py`, `cli.py`.
Option **désactivée par défaut** ; sans elle, la sortie est identique octet pour octet à la v2 hors titre
(vérifié sur les 12 extraits du banc B).

Scripts : `bench/global_eval.py` (`prepare | run | eval | report`), `bench/global_runner.py`. Tableaux
complets par pièce : `bench/results/global_avant_apres.md` ; données : `bench/results/global_eval.csv`.

## 1. Protocole

« avant » = chaîne par défaut, « après » = `--global-analysis`, **mêmes entrées** (même audio, même MIDI de jeu).
`keycfg` = configuration d'armure des auteurs de DuET (`key_switch=20`, `key_model_cost=0,025`).

| Jeu | Contenu | Statut vis-à-vis de DuET |
|---|---|---|
| **Lpropre** | 10 extraits de 64 à 120 s (MIDI de référence ASAP + audio MAESTRO), œuvres de l'ensemble de test de DuET (Beethoven op. 14/2, Schubert D899/1, Rachmaninov op. 23/4, Bach BWV 846, Chopin Ballade 1, Haydn, Liszt Gondoliera, Mozart K. 332, Schumann Arabeske, Scriabine op. 8/11) | **propres** |
| **Lvu** | 12 extraits ≈ 100 s des œuvres du banc B | vues à l'entraînement (11/12) |
| **Lentier** | Schubert D899/4 entier (274 mesures, 400 s) | vu |
| **B30** | 12 extraits de 30 s du banc B (MIDI Transkun) | vus (11/12) |

Beat This! (`final0`) a lui-même été entraîné sur des données qui recoupent ASAP : ses premiers temps sont
optimistes ici (F1 premiers temps ≈ 0,61-0,65 annoncé sur ASAP propre). Musicdiff dépasse 14 Go sur les plus
longues partitions : OMR-NED manque pour LB08, LB09, LB12 (et LB11 avant) et la pièce entière ; les moyennes
OMR-NED ci-dessous sont **appariées** (mêmes pièces avant/après).

## 2. Résultats

| Jeu | n | OMR-NED avant → après | MV2H avant → après | Chiffrage juste | Mesures ±10 % | Armure juste | Accord d'armure |
|---|---|---|---|---|---|---|---|
| **Lpropre (propres)** | 10 | 0,599 → 0,599 | 0,820 → 0,820 | 6 → 6/10 | 6 → 6/10 | 7 → 7/10 | 0,69 → 0,69 |
| Lvu | 12 (OMR-NED : 8) | 0,474 → 0,448 | 0,885 → 0,882 ¹ | 11 → 12/12 | 9 → 10/12 | 10 → 11/12 | 0,76 → 0,81 |
| Lentier (D899/4) | 1 | n. d. | 0,775 → 0,775 | 1/1 | 274 (274) | +3 → −4 (réf. −4) | 0,27 → 0,68 |
| B30 | 12 | 0,418 → 0,387 | 0,900 → 0,906 | 11 → 12/12 | 10 → 12/12 | 11 → 11/12 | 0,92 → 0,92 |

¹ MV2H de LB03 après manque (délai dépassé) : moyenne sur 10 pièces au lieu de 11.

Actions effectives (toutes sur des œuvres **vues**) :
- **Beethoven op. 10/1** (3/4 lu en 4/4) : DuET relancé en décodage contraint. B30 : 14 → 30 mesures en 3/4
  (réf. 28), OMR-NED 0,795 → 0,596, MV2H 0,820 → 0,887 (métrique 0,34 → 0,67). Lvu : 73 mesures 4/4/3/4
  alternés → 106 en 3/4 (réf. 104), OMR-NED 0,689 → 0,483. Le seuil de perte de grille (10 points) a été relâché
  de 8 à 10 sur cette œuvre : à revalider.
- **Liszt S145/2** (B30) : changements 6/8 ↔ 9/8 de DuET gardés au lieu d'être unifiés : 34 → 29 mesures
  (réf. 29), OMR-NED 0,564 → 0,394. Sur Lvu, la chaîne par défaut les gardait déjà (102 mesures, réf. 107).
- **Schubert D899/4** : pièce entière, accord d'armure 0,27 → 0,68 (la♭ majeur −4 rétabli sur les mesures
  29-274 ; le trio (do♯ mineur, +4 dans l'édition) passe en −4, et l'ouverture en la♭ mineur reste écrite +5 sur 29
  mesures). LB11 (100 s) : +5 → +5 puis −4, accord 0,00 → 0,57.
- **Œuvres propres : aucune action**. Les hypothèses de mesure n'ont jamais battu DuET avec la marge requise
  (redécodages refusés sur Rachmaninov op. 23/4, Ballade 1, Arabeske, Scriabine). Les erreurs de mesure qui y
  restent (6/4 → 2/4, 6/8 → 12/8, 2/4 → 2/8, nombre de mesures ×2) relèvent des facteurs ×2/×0,5 et du
  ternaire → binaire, que la méthode ne tranche pas de façon fiable avec Beat This! (hypothèses N = 2 trop
  souvent fausses sur ces pièces).

Point `meter:global-1` dans `review.json` (priorité haute si relance, moyenne si changements gardés, basse si
une autre mesure est plausible sans marge), avec les notes F/C et la marge.

**Surcoût** : décision de mesure ≈ 0-2 s (Lvu 4 s en moyenne) ; relance de DuET si décidée : 12 s (30 s
d'audio), 47 s (100 s) ; armure : négligeable. Les écarts de temps total entre variantes (±15 s) sont dans le
bruit de la machine partagée.

## 3. Armure : itérations, et configuration des auteurs de DuET

L'armure globale a dû être reprise trois fois, **sur les pièces mêmes de l'évaluation** (risque de
surajustement) :
1. tonalité des profils seuls : 3 extraits sur 12 faux ;
2. référence = armure majoritaire du choix brut de DuET : corrige D899/4 entier (sans protection, la règle v2
   `modulation` remplaçait la♭ majeur par sol♯ mineur puis toute la pièce passait en +3) mais dégradait 3/12
   extraits de 30 s (BWV 862, BWV 858, op. 53) et op. 14/2 (DuET y écrit ré majeur sur 47 mesures sur 63) ;
3. version finale (§11.2) : référence provisoire = brut DuET, protégée seulement si elle n'est pas voisine
   d'une quinte de l'ouverture ; référence finale après les règles v2. Plus aucune régression mesurée.

| Variante | Lpropre armure juste / accord / MV2H harmonie | B30 armure juste / accord | D899/4 entier accord |
|---|---|---|---|
| base | 7/10 / 0,69 / 0,799 | 11/12 / 0,92 | 0,27 |
| global | 7/10 / 0,69 / 0,799 | 11/12 / 0,92 | 0,68 |
| keycfg (auteurs) | **9/10 / 0,89 / 0,948** | 10/12 / 0,83 | 0,27 |
| global + keycfg | 8/10 / 0,79 / 0,848 | 10/12 / 0,83 | 0,68 |

La configuration des auteurs est la meilleure sur les œuvres **propres** (Liszt Gondoliera +3 et Mozart K. 332
−1 retrouvés) mais perd BWV 862 sur B30 (−4 → −3) ; combinée à l'analyse globale, elle perd Mozart (−3 à
nouveau). Elle ne règle pas D899/4.

## 4. Audio dégradé (banc C1, BWV 858 et op. 10/1)

Exécuté avec la version précédente de la règle d'armure (sans effet sur la mesure) dans les conditions
`clean`, `phone_heavy`, `reverb_hall`, `combo_phone_yt`. **L'analyse globale ne stabilise pas la mesure** :
avec un audio dégradé, la meilleure hypothèse devient N4 ou aucune, et rien n'est décidé ; op. 10/1 n'est
corrigé (3/4, 30 mesures, OMR-NED 0,795 → 0,596) que sur l'audio propre. BWV 858 reste à 14 ou 28 mesures
(réf. 7) dans les conditions dégradées, comme sans l'option (OMR-NED 0,82-0,88 identiques). La décision de
mesure sous audio dégradé dépend d'abord de Beat This!.

## 5. Recommandation

- **Ne pas activer `--global-analysis` par défaut.** Gains nets sur les œuvres vues (op. 10/1, S145/2, D899/4),
  aucun effet sur les 10 œuvres propres, aucun effet sous audio dégradé, et des seuils (perte de grille 10
  points, protection d'armure, tolérance du mineur homonyme) calés sur des œuvres vues.
- La garder comme option documentée pour les pièces longues dont la mesure ternaire est mal lue (relance
  signalée en priorité haute dans `review.json`) et pour les pièces entières en mode majeur avec passages en
  mineur homonyme.
- **Armure** : la configuration des auteurs (`key_switch=20`, `key_model_cost=0,025`) est le meilleur candidat
  à un changement de défaut sur données propres (7 → 9/10), à confirmer sur plus d'œuvres propres avant
  bascule (elle perd 1/12 sur B30).

## 6. Limites et suites

- 10 œuvres propres seulement, aucune où la mesure globale ait agi : l'effet positif n'est démontré que sur
  des œuvres vues par DuET (et par Beat This!).
- Pas d'OMR-NED sur la pièce entière (mémoire) ; MV2H harmonie à 0 sur D899/4 pour toutes les variantes.
- Suites : **Explore This!** (MIT ; décodage tatums → temps → mesure) et **MusicTimeA2S** (MIT ; phase de
  mesure apprise) pour remplacer les premiers temps de Beat This! et trancher ×2/×0,5 et binaire/ternaire ;
  **PSE** (orthographe 97,5-99,5 %, armure 79-100 %, sans apprentissage) comme alternative à l'armure de DuET
  + règles, à comparer à `keycfg` sur les œuvres propres.
