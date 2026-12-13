# musicaltime-2026 — Coordonnée de temps musical apprise pour la transcription audio → partition

| Champ | Valeur |
|---|---|
| Référence | Min-Hsing Wang, Tsung-Ren Huang (National Taiwan University). *A Learned Musical-Time Coordinate for Piano Audio-to-Score Transcription*. arXiv:2610.29928, oct. 2026. |
| Lien | https://arxiv.org/abs/2610.29928 · code https://github.com/bloggerwang1217/MusicTimeA2S |
| Lecture | intégrale |
| Thème | audio → partition ; phase de mesure ; segmentation en mesures |
| Pertinence | 2 |

## 1. Problème
Les modèles A2S de bout en bout perdent le fil métrique sur des pièces entières ; la segmentation en mesures dépend
d'un suiveur externe (Beat This!).

## 2. Méthode
- Le modèle apprend une **coordonnée continue de temps musical** (phase dans la mesure, encodage de Fourier) supervisée
  par les premiers temps, et s'en sert pour **s'auto-segmenter en mesures** puis décoder chaque mesure.
- 23,4 M paramètres ; frontal hFT gelé.

## 3. Données et licences
**Entraîné uniquement sur du synthétique** (HumSyn / MuseSyn rendus avec VirtuosoNet) ; évalué sur ASAP réel.

## 4. Résultats chiffrés
ASAP pièces entières (74 enregistrements) : F-mètre 0,318 vs 0,143 pour Piano-A2S + Beat This! ; OMR-NED 85,4 vs
84,0 (comparable, légèrement moins bon). Les ablations « sans coordonnée » dégradent le mètre.

## 5. Code, poids, licences
Code **MIT** (LICENSE vérifié) ; points de contrôle (3 graines, ablations) en Release GitHub, **sous CC BY-NC-SA 4.0** (LICENSE, vérifié le 13/12/2026 ; exigent mamba-ssm CUDA) ; poids VirtuosoNet
téléchargés par script.

## 6. Limites avouées
OMR-NED encore élevé (≈ 85 %) ; synthétique seulement ; piano classique.

## 7. Applicable à piano2score
- Étape 2-3 : idée d'une **variable de phase de mesure** prédite conjointement, utilisable comme contrainte de décodage
  (choix 3/4 vs 4/4, 6/8 vs 9/8) dans notre règle `meter` : on peut calculer une phase à partir des activations Beat This!
  et tester chaque hypothèse de chiffrage par cohérence de phase.
- Confirme qu'un A2S entraîné en synthétique pur transfère au réel (pertinent pour nos licences).

## 8. Effort estimé
Réutilisation de l'idée dans nos règles : 3-5 j. Réutilisation du modèle : faible intérêt (OMR-NED > nôtre).
