# yourmt3plus-2024 — YourMT3+ : transcription multi-instrument avec augmentation croisée de pistes

| Champ | Valeur |
|---|---|
| Référence | Sungkyun Chang, Emmanouil Benetos, Holger Kirchhoff, Simon Dixon. *YourMT3+: Multi-Instrument Music Transcription with Enhanced Transformer Architectures and Cross-Dataset Stem Augmentation*. IEEE MLSP 2024. arXiv:2407.04822. |
| Lien | https://arxiv.org/abs/2407.04822 · code https://github.com/mimbres/YourMT3 |
| Lecture | partielle (T1-T3, §4) |
| Thème | axe fondation : multi-instrument |
| Pertinence | 2 |

## 1. Problème
Améliorer MT3 (encodeur, décodeur multicanal, mélange d'experts) et la quantité de données via des mélanges
synthétiques de pistes de jeux différents.

## 2. Méthode
Encodeur PerceiverTF + mélange d'experts, décodeur multicanal ; augmentation croisée de pistes (« stems ») entre jeux ;
décalage de hauteur par vocodeur de phase.

## 3. Données et licences
10 jeux (MAESTRO, MAPS, Slakh, URMP, MusicNet, GuitarSet, ENST, MIR-ST500…).

## 4. Résultats chiffrés
T2, attaque F1 piano : **MAESTRO v3 96,98** (YPTF.MoE+M, sans décalage de hauteur) vs **97,44 pour le meilleur
spécialiste piano** cité en T2 et 98,32 pour Transkun V2 (fiche `transkun-2024`) ; MAPS non vu 87,88 vs 88,40 (Edwards,
spécialiste avec augmentation). Le décalage de hauteur aide certains instruments et en dégrade d'autres (§4.3).

## 5. Code, poids, licences
Code **GPL-3.0** (LICENSE vérifié) ; poids sur HF (non vérifiés).

## 6. Limites avouées
Chant nettement sous les spécialistes ; erreurs d'attaque > 50 ms.

## 7. Applicable à piano2score
Axe fondation : confirme MT3 — le meilleur modèle multi-instrument reste **à 0,5-1,3 point sous les spécialistes
piano** en attaque. Licence GPL problématique.

## 8. Effort estimé
—
