# Rapport v4 — Décision de mesure robuste et phase du premier temps (`--meter-robust`)

Date : 13/12/2026. Code : `src/piano2score/meter_robust.py` (nouveau), `score.py` (`_meter_pass_robust`),
`pipeline.py`, `cli.py`, `beats.py`. Banc : `bench/meter_v4.py` (`diag | run | bars | eval | report`),
`bench/v4_runner.py`, `bench/meter_v4_report.py`, MUSTER ajouté à `bench/metrics.py`. Tableaux par extrait :
`meter_v4_avant_apres.md` ; données : `meter_v4_eval.csv`, `meter_v4_diag.csv`. Option **désactivée par
défaut** ; sans elle la sortie est identique octet pour octet (vérifié sur BWV 858 propre). Méthode :
`docs/pipeline-rapport.md` §12. `P2S_THREADS=2`, `P2S_DUET_THREADS=1`, `P2S_BEAT_THREADS=2`.

## 1. Diagnostic : pourquoi la décision bascule

`meter_v4_diag.csv` compare, sur 57 cas, la partition DuET du premier passage, Beat This! (BT) et
Explore This! (ET) aux premiers temps de référence (ASAP, ou partition alignée par DTW pour C2).

- **BWV 858** : DuET écrit **toujours** la croche jouée en noire (0,526 s, 14 mesures au lieu de 7), propre
  ou dégradé. La correction v2 ne dépend que du niveau choisi par BT : temps de 1,04 s (r = 2,0, correction)
  en propre, codecs et désaccord −25 c (5 conditions sur 12) ; temps de 0,52 s (r = 1,0) sous smartphone,
  réverbération, piano droit, désaccord +30 c. **Ce n'est pas une marge proche d'un seuil** : r vaut 2,0 ou
  1,0 (seuil 1,35), avec une régularité de 0,9-1,0 dans les deux états (BT est sûr de lui dans les deux
  cas). C'est un **saut de niveau métrique du suiveur** ; une hystérésis sur r n'y peut rien. ET garde le bon
  niveau dans 6 des 9 conditions testées (propre, codec, smartphone léger, salon, piano droit, +30 c) mais
  saute lui aussi sous smartphone fort, grande salle et combinaison. Sur un rendu synthétique du MIDI
  transcrit, BT et ET sont parfaitement stables… au niveau de la croche (celui de DuET) : le niveau noté
  n'est pas lisible dans les notes seules. BT et ET ont été entraînés sur ASAP, qui contient cette fugue : le
  succès en propre est peut-être appris par cœur.
- **Doctor Gradus** (C2) : nombre de mesures et niveau justes (BT/ET r ≈ 0,99), mais DuET a « perdu » une
  croche au début (1re note de la main droite posée avec la basse) : toutes les barres sont en retard d'une
  croche (0,21 s), puis d'un nouveau décalage à la mesure 11. F des barres DuET contre la référence : 0,00.
- **Accord BT / ET / DuET** (niveau du temps juste à ±15 %, BT / ET) : œuvres non vues 0,86 / 0,79 ;
  C1 0,62 / 0,58 ; B vu 0,82 / 0,91. Durée de mesure juste : BT 0,57 / ET 0,64 (non vues), 0,46 / 0,54 (C1),
  0,73 / 0,82 (B vu). Les deux suiveurs se trompent souvent, **mais pas en même temps** : d'où le vote.

## 2. Ce qui change (`--meter-robust`)

1. **Second suiveur Explore This!** (§3) sur l'audio, à côté de Beat This!.
2. **Niveau de pulsation par vote avec abstention** : chaque suiveur fiable (≥ 8 temps, régularité ≥ 0,6)
   vote « garder » ou « étirer ×1/r », pondéré par sa régularité ; on n'étire que si le poids « étirer » dépasse
   le poids « garder » de 0,5 et que les propositions concordent ; sinon la partition de DuET est gardée et un
   point `meter` haute priorité donne l'alternative. Le facteur est ramené au rapport simple le plus proche
   (1/2, 2/3, 3/2, 2…) s'il en est à ±6 % : la sortie ne dépend plus du bruit des suiveurs.
3. **Regroupement 2/4 ↔ 4/4** : demandé par un suiveur, sans veto d'un suiveur fiable dont les mesures
   s'accordent déjà avec DuET.
4. **Phase du premier temps** (nouveau) : décalages des barres à la croche près ; note = accord (F) des barres
   avec les premiers temps des deux suiveurs + accent des notes DuET sur la barre (basse, accord, durée,
   vélocité). Les barres ne bougent (1re mesure en levée) que si un gain dépasse sa marge (F +0,25 ou accent
   +1 écart-type) sans que l'autre indice baisse. Sinon point `meter` basse priorité.

## 3. Explore This! et MusicTimeA2S : faisabilité

| | Explore This! (CPJKU, commit 066c36e) | MusicTimeA2S (commit f08f8ea) |
|---|---|---|
| Licence | code **et poids MIT** (README) | code MIT, **poids CC BY-NC-SA 4.0** (LICENSE) — la fiche disait MIT |
| Installation CPU | dépendances déjà là (fork de Beat This!) ; `pip install -e --no-deps` ; poids 78 Mo (cloud.cp.jku.at) | Python 3.12.13 + poetry, roues **mamba-ssm CUDA** (cu124), frontal hFT (Sony) à convertir |
| Coût | ≈ 1,9 s pour 30 s d'audio (2 fils), ≈ 0,5 j d'intégration | modèle A2S complet (remplacerait Transkun + DuET), OMR-NED 85 % sur ASAP |
| Décision | **intégré** (option) | **non intégré** : > 1 j, licence NC, CUDA ; idée de phase reprise (§2.4) |

ET publie aussi 8 modèles de validation croisée (`fold0-7`) : avec le fichier de plis de Beat This!, ils
permettraient une évaluation sans fuite sur ASAP (non fait).

## 4. Résultats avant / après (mêmes entrées ; avant = chaîne par défaut)

| Groupe | n | OMR-NED ↓ | MV2H ↑ | MUSTER ↓ | F barres ↑ | Chiffrage | Mesures ±10 % | OMR-NED mieux / pire (±0,05) |
|---|---|---|---|---|---|---|---|---|
| **Non vues par DuET** (B04, T01-T03, 10 Lpropre) | 14 | 0,592 → 0,591 | 0,836 → 0,840 | 15,5 → 15,1 ¹ | 0,44 → 0,55 | 9 → 9 | 9 → 9 | 0 / 0 |
| C1 (6 œuvres × 4 conditions) | 24 | 0,697 → **0,639** | 0,832 → 0,848 | 13,6 → 13,6 | 0,51 → 0,57 | 10 → 12 | 10 → 12 | 4 / 1 |
| C2 (8 enregistrements réels) | 8 | 0,513 → **0,432** | 0,845 → 0,855 | 15,6 → 15,6 | 0,66 → 0,75 | 5 → 6 | 4 → 5 | 2 / 0 |
| B vu (11, propre, contrôle) | 11 | 0,419 → 0,389 | 0,901 → 0,905 | 10,3 → 10,4 | 0,80 → 0,86 | 10 → 10 | 9 → 9 | 1 / 0 |

¹ n = 13 (MUSTER échoue sur une sortie). **Stabilité C1** (même nombre de mesures et chiffrage qu'en audio
propre) : 10/24 → 12/24. MUSTER bouge peu : il aligne note à note et ignore les barres de mesure.

Cas qui changent (détail : `meter_v4_avant_apres.md`) :
- **vote sur le niveau** : BWV 858 piano droit 0,836 → **0,210** (7 mesures ; ET vote, BT abstenu) ;
  op. 14/2 (non vue) grande salle 0,877 → **0,473**, smartphone fort 0,850 → 0,723, codec 128 0,711 → 0,424
  (BT non fiable, ET vote) ; Nocturne B108 (C2) regroupé en 4/4 : 0,508 → **0,242** (8 mesures, réf. 8).
  BWV 858 reste faux sous smartphone fort et grande salle : **les deux suiveurs** y prennent la croche.
- **phase** : *Doctor Gradus* 0,900 → **0,512** (levée de 3,5 noires) ; Rachmaninov op. 23/6 (B vu)
  0,693 → 0,381 ; Bach BWV 846 (non vue) 0,888 → 0,861 ; op. 14/2 grande salle (avec l'étirement) ;
  op. 14/2 long (P01) : barres identiques à la levée déjà trouvée par la gravure DuET.
  **Une régression** : op. 14/2 piano droit, décalage d'une croche à tort, 0,735 → 0,836.
- **Œuvres non vues propres** : 12 sur 14 inchangées ; op. 14/2 30 s 0,402 → 0,421 (même décision, facteur
  0,5079 → 0,5 : DuET est sensible au facteur exact), BWV 846 −0,027.

## 5. Limites

- **Pas de gain net sur les œuvres non vues propres** (OMR-NED identique, MV2H +0,004) : les gains viennent
  de l'audio dégradé, des enregistrements réels et des œuvres vues. n petits (14, 24, 8, 11), un passage.
- BT et ET ont tous deux vu ASAP : les groupes non vu / C1 / B vu sont optimistes pour eux ; C2 l'est moins.
- Réglages : seuils de vote et de phase fixés avant l'évaluation, **sauf** le pas de phase (croche), choisi
  après avoir vu le décalage de *Doctor Gradus* (C2) ; la règle d'acceptation du second passage a été corrigée
  après BWV 858 piano droit (vue ; erreur de logique : comparer les suiveurs qui ont voté) ; l'arrondi du facteur
  à un rapport simple a été ajouté après op. 14/2 (non vue, propre). Aucun seuil réglé sur les chiffres finaux.
- La phase suppose une mesure constante (≥ 90 % des mesures) et un décalage unique ; le second glissement
  de *Gradus* (mesure 11) n'est pas corrigé. Le décalage d'une demi-mesure appliqué par la gravure DuET
  (`half_bar_shift`, 1 cas sur 300 en C1, hors de cet échantillon) n'est pas pris en compte.
- « F barres » (tolérance 0,1 s) est approché : barres converties en secondes par les notes, vérité C2 par DTW.
- Coût : ET ≈ 1,9 s par extrait de 30 s (+ chargement), regravure si la phase bouge (≈ 1-2 s) ; +78 Mo.

## 6. Recommandation

- **Garder `--meter-robust` désactivé par défaut** (règle : pas de gain net sur les œuvres non vues). Le
  **recommander** pour les prises réelles ou dégradées (smartphone, salle, piano droit) : C1 −0,058 et C2
  −0,081 d'OMR-NED, une seule régression sur 57 cas.
- Avant bascule par défaut : évaluer sur davantage d'enregistrements réels d'œuvres non vues (C2 complet
  quand Commons répond) et sur ASAP avec les modèles `fold` d'Explore This! / Beat This! (sans fuite) ;
  restreindre la phase aux cas où les deux suiveurs placent les premiers temps au même endroit.
