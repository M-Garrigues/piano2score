# edwards-2024 — Analyse de la robustesse de la transcription de piano par les données

| Champ | Valeur |
|---|---|
| Référence | Drew Edwards, Simon Dixon, Emmanouil Benetos, Akira Maezawa, Yuta Kusaka. *A Data-Driven Analysis of Robust Automatic Piano Transcription*. IEEE Signal Processing Letters 2024 (NV). arXiv:2402.01424. |
| Lien | https://arxiv.org/abs/2402.01424 · données https://zenodo.org/records/10082144 · matériel https://github.com/almostimplemented/piano-capture |
| Lecture | intégrale |
| Thème | robustesse AMT ; augmentation |
| Pertinence | 3 (enregistrements YouTube = notre entrée) |

## 1. Problème
Les modèles entraînés sur MAESTRO (un seul piano, une seule salle) chutent sur d'autres pianos et enregistrements.

## 2. Méthode
(1) **MAESTRO ré-interprété** : tout MAESTRO rejoué sur un Yamaha C6X Disklavier et réenregistré ; (2) chaîne
d'augmentation (fig. 1) : égaliseur aléatoire 7 bandes (−10 à +5 dB), bruit de fond (65 extraits, SNR 17,5-25 dB),
décalage de hauteur ±10 cents, second égaliseur, réverbération (14 réponses impulsionnelles) ; (3) rendu Pianoteq.

## 3. Données et licences
MAESTRO (CC BY-NC-SA) et sa version ré-enregistrée sur Zenodo (licence non vérifiée, dérivée NC).

## 4. Résultats chiffrés
MAPS (non vu à l'entraînement) : **attaque F1 88,4** (état de l'art annoncé alors). T2 : ablations par augmentation
(bruit, égaliseur, hauteur, réverbération) : chaque élément contribue.

## 5. Code, poids, licences
Pipeline d'augmentation basé sur `audiomentations` (MIT) ; poids : non vérifiés.

## 6. Limites avouées
Une seule architecture étudiée ; MAPS a ses propres désalignements.

## 7. Applicable à piano2score
Étape 1 : si nous réentraînons ou affinons Transkun, reprendre cette chaîne d'augmentation ; mesurer la robustesse
sur un banc YouTube (bruit, salle, piano droit).

## 8. Effort estimé
Affinage Transkun avec augmentation : 1-2 semaines GPU.
