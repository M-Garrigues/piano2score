# pianoa2s-2024 — Piano-A2S : transcription audio → partition à décodage hiérarchique

| Champ | Valeur |
|---|---|
| Référence | Wei Zeng, Xian He, Ye Wang (NUS). *End-to-End Real-World Polyphonic Piano Audio-to-Score Transcription with Hierarchical Decoding*. IJCAI 2024 (NV : le PDF arXiv ne porte pas la mention). arXiv:2405.13527. |
| Lien | https://arxiv.org/abs/2405.13527 · code https://github.com/wei-zeng98/piano-a2s |
| Lecture | intégrale |
| Thème | audio → partition ; données synthétiques avec rendu expressif |
| Pertinence | 2 |

## 1. Problème
Transcrire de l'audio réel de piano en partition **kern sans passer par le MIDI, malgré le peu de données appariées.

## 2. Méthode
Encodeur sur VQT (16 kHz, 60 bins/octave) ; décodeur hiérarchique : niveau mesure puis niveau notes ; pré-entraînement
sur partitions synthétisées par **rendu expressif (EPR, VirtuosoNet)** puis affinage sur ASAP.

## 3. Données et licences
MuseSyn / HumSyn (partitions **kern synthétisées), ASAP (CC BY-NC-SA).

## 4. Résultats chiffrés
T2-T3 (MV2H) : le pré-entraînement EPR bat le rendu « partition plate » avant et après affinage ; T4 : robuste aux
changements de banque de sons. Dans Rubato T2 : Beat This! → Piano-A2S OMR-NED 86,6 (ASAP), 77,8 avec premiers temps
oracle.

## 5. Code, poids, licences
Code **Apache-2.0** (LICENSE vérifié) ; poids : non vérifiés.

## 6. Limites avouées
Extraits courts ; pièces entières nécessitent une segmentation externe en mesures.

## 7. Applicable à piano2score
Étape données : confirme l'intérêt du **rendu expressif** de partitions libres pour le pré-entraînement. Peu utile
comme composant (OMR-NED ≈ 87 % vs 42 % pour notre chaîne sur le banc B, banc non comparable).

## 8. Effort estimé
Aucun en intégration ; reprise de la recette EPR dans la piste données synthétiques.
