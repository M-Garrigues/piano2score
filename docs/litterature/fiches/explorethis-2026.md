# explorethis-2026 — Explore This! : temps et premiers temps à partir d'une grille de tatums apprise

| Champ | Valeur |
|---|---|
| Référence | Robert Kihlborg, André Holzapfel (KTH). *Explore This! Beat and Downbeat Tracking from a Learned Tatum Grid*. arXiv:2610.14817, oct. 2026. |
| Lien | https://arxiv.org/abs/2610.14817 · code https://github.com/CPJKU/explore_this |
| Lecture | partielle (méthode, T1-T4) |
| Thème | suivi de temps ; mètre |
| Pertinence | 2 |

## 1. Problème
Les suiveurs sans DBN (Beat This!) ont une mauvaise continuité ; les DBN imposent tempo et mètre fixes.

## 2. Méthode
Prédire d'abord une **grille de tatums**, puis regrouper en temps et premiers temps via un « bar pointer »
différentiable (TB ≤ 4 tatums par temps, TD ≤ 7 temps par mesure, 280 états) ; inférence par seuil ou Viterbi.

## 3. Données et licences
Même collection que Beat This! (validation croisée 8 plis, ASAP inclus) ; GTZAN en test.

## 4. Résultats chiffrés
Continuité (CMLt) meilleure que les systèmes sans DBN ; F1 comparable à Beat This! ; chute pour tous sur les
mesures non 4/4 et changeantes (T3). Valeurs ASAP non reportées ici (extraction ambiguë).

## 5. Code, poids, licences
Code **et poids MIT** (vérifié ; poids final0-2 et fold0-7, 78 Mo, cloud.cp.jku.at). Intégré en option `--meter-robust` (v4, `bench/results/rapport-v4.md`).

## 6. Limites avouées
Nombre de temps par mesure borné ; mètres changeants difficiles.

## 7. Applicable à piano2score
Étape 2 / règle `meter` : le décodage structuré « tatum → temps → mesure » donne explicitement le nombre de temps par
mesure (3 vs 4), donc une réponse directe à 3/4 lu 4/4 ; à tester en remplacement de nos heuristiques sur les
activations Beat This!.

## 8. Effort estimé
3-5 j.
