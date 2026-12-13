# mxltok-2026 — La notation compte-t-elle ? Tokenisation MusicXML pour modèles symboliques

| Champ | Valeur |
|---|---|
| Référence | Andrea Poltronieri, Matteo Spanio, Simone Chieppa, Xavier Serra, Martín Rocamora (UPF, Padoue). *Does Notation Matter? MusicXML Tokenisation for Symbolic Music Generation and Understanding*. arXiv:2610.34247, oct. 2026. |
| Lien | https://arxiv.org/abs/2610.34247 · code https://github.com/andreamust/MxlTok |
| Lecture | partielle (§3-4, conclusion) |
| Thème | tokenisation ; modèles de partitions pré-entraînés ; axe fondation (niveau symbolique) |
| Pertinence | 2 |

## 1. Problème
Les tokeniseurs sont étudiés pour le MIDI ; MusicXML (armure, voix, hampes, portées, orthographe) l'est peu.

## 2. Méthode
Tokeniseur MusicXML (≈ 750 jetons de base : préfixes contextuels, suffixes de notation — hampe, portée, voix — émis
seulement quand ils changent), ordres « mesure d'abord » ou « partie d'abord », BPE 5k / 10k ; 26 modèles (~20 M
paramètres) entraînés sur **PDMX v5 (254 k partitions CC-0 / domaine public)** contre MIDI (REMI+) et ABC.

## 3. Données et licences
PDMX (CC-0 / domaine public déclaré ; les auteurs avertissent qu'une partie peut être des arrangements d'œuvres
protégées).

## 4. Résultats chiffrés
MxlTok meilleur en classification de compositeur, estimation de difficulté et suggestion d'accompagnement ;
« mesure d'abord » meilleur en compréhension, « partie d'abord » en génération (conclusion).

## 5. Code, poids, licences
Dépôt GitHub (licence non vérifiée).

## 6. Limites avouées
Petits modèles ; statut juridique de PDMX.

## 7. Applicable à piano2score
Axe fondation (symbolique) : un **pré-entraînement sur partitions libres** encode des conventions de notation
indépendantes de l'instrument ; c'est la brique « décodeur de partition » d'un convertisseur MIDI → partition. Le
tokeniseur est réutilisable comme cible de sortie.

## 8. Effort estimé
Prototype de pré-entraînement PDMX (~20-100 M paramètres) : 1-2 semaines GPU.
