# onlinepm2s-2026 — PM2S en ligne hybride avec distillation hors ligne → en ligne

| Champ | Valeur |
|---|---|
| Référence | Lynn Ye, Roger Dannenberg, Chris Donahue (Carnegie Mellon). *Real-Time Hybrid Performance-MIDI-to-Score Transcription with Offline-to-Online Knowledge Distillation*. arXiv:2611.38049, nov. 2026. |
| Lien | https://arxiv.org/abs/2611.38049 · démo https://lynnzye.github.io/OPM2S-demo |
| Lecture | intégrale |
| Thème | MIDI → partition en temps réel ; distillation ; efficacité |
| Pertinence | 3 (seul travail qui cite DuET ; recette de modèle léger) |

## 1. Problème
Transcrire un MIDI d'interprétation en partition **au fil de l'eau** (causal), pour l'accompagnement ou l'affichage
en direct, sans trop perdre par rapport aux modèles hors ligne.

## 2. Méthode
- Modèle hybride : réseau causal qui prédit des jetons de « tactum » (pulsation) et de portée note par note ; règles pour
  l'assemblage en mesures.
- **Distillation** : un professeur hors ligne (même architecture, bidirectionnel) fournit des cibles douces à l'élève
  causal.
- Armure estimée par **Krumhansl-Schmuckler** (pas de modèle appris).

## 3. Données et licences
Entraînement sur **PianoCoRe** (CC BY-NC-SA 4.0) ; test sur le split de Beyer (ASAP).

## 4. Résultats chiffrés
T1, moyenne MUSTER (%) : en ligne 13,49 → **12,65 avec distillation** ; hors ligne 11,39 ; Beyer & Dai 11,30.
Latence **1,75 ms par note** sur Apple M1. RTF (durée jouée / temps de calcul) : hors ligne 7,91 ; Beyer 14,8 ; Liu
(PM2S) 128,8.

## 5. Code, poids, licences
Code annoncé « upon publication » ; rien de publié à ce jour (vérifié : seulement la page de démo).

## 6. Limites avouées
Écart résiduel avec l'hors ligne ; armure par profil simple ; pas d'ornements ni de voix fines.

## 7. Applicable à piano2score
- Efficacité (priorité 3) : preuve qu'un modèle MIDI → partition **petit et causal** atteint presque l'état de l'art
  (12,65 vs 11,22 pour DuET) à 1,75 ms/note sur CPU portable. Base pour un mode « aperçu instantané » ou pour remplacer
  DuET sur CPU.
- La distillation DuET → petit élève est applicable chez nous (mais l'élève hériterait de la licence NC des poids
  professeurs si on distille DuET : à faire depuis un professeur entraîné sur données libres).

## 8. Effort estimé
Reproduction sans code : 4-6 semaines.
