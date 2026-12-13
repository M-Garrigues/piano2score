# dualeval-2026 — Double évaluation (notation et écoute) de la transcription

| Champ | Valeur |
|---|---|
| Référence | Ping Wang, Guang Yang, Nazif Can Tamer, Victoria Ebert, Noah A. Smith. *A Dual Evaluation for Music Transcription*. arXiv:2608.04511 (v2 août 2026), soumis à TISMIR. |
| Lien | https://arxiv.org/abs/2608.04511 · code https://github.com/pingw220/AMT-Dual-Eval |
| Lecture | intégrale |
| Thème | métriques de partition ; évaluation humaine ; comparaison de chaînes |
| Pertinence | 3 (protocole d'évaluation à adopter) |

## 1. Problème
Les métriques de partition (OMR-NED, MUSTER) et d'écoute ne racontent pas la même histoire ; aucune n'était validée
contre des humains sur des enregistrements réels.

## 2. Méthode
- 230 enregistrements YouTube (ATEPP, 23 œuvres, 30 interprètes, 6 compositeurs) ; 24 chaînes (AMT × convertisseur).
- Axe **notation** : OMR-NED (musicdiff) contre la partition de référence. Axe **écoute** : similarité de lecture entre
  rendu de la transcription et enregistrement (DTW, TWED, CLEWS, juges AudioLM).
- Étude ABX : 106 participants, 3 180 jugements, scores Bradley-Terry.

## 3. Données et licences
Code MIT, tables CC BY 4.0 ; audio et partitions non redistribués.

## 4. Résultats chiffrés
- Le **convertisseur** détermine l'axe gagnant : M2ST favorise la notation, l'import MuseScore favorise l'écoute.
- **Transkun + M2ST : OMR-NED 86,61, meilleure chaîne modulaire en notation** (l'exemple Aria + M2ST de la figure 1
  n'est qu'une illustration). Meilleure écoute : Aria + MuseScore (CLEWS 0,84).
- Rubato (évalué hors étude humaine) : OMR-NED 72,30, 6e en CLEWS ; bat 19/24 chaînes sur les deux axes.
- **CLEWS** est la métrique d'écoute la mieux corrélée aux humains et la moins coûteuse.
- Sous-scores MUSTER incohérents entre eux : VoiceER/HandER suivent OMR-NED, MeanER/OnsetER suivent l'écoute.

## 5. Code, poids, licences
MIT (LICENSE vérifié) ; tables CC BY 4.0.

## 6. Limites avouées
Rubato non inclus dans l'étude humaine ; corpus classique uniquement ; OMR-NED dépend de l'éditeur de référence.

## 7. Applicable à piano2score
- `bench/` (évaluation, hors de ma mission) : ajouter **CLEWS** comme métrique d'écoute et **ATEPP** comme banc réel
  sans fuite pour DuET ; ne pas se fier à la moyenne MUSTER seule.
- Indique que notre combinaison Transkun + convertisseur symbolique est le bon schéma modulaire.

## 8. Effort estimé
Intégration des métriques : 2-3 j (côté équipe banc).
