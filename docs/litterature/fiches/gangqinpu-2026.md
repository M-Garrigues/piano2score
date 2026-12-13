# gangqinpu-2026 — Gangqinpu : jeu de données piano multi-genres audio / MIDI / partition alignés

| Champ | Valeur |
|---|---|
| Référence | Wei Zeng, Anvay Mathur, Ye Wang (NUS). *Gangqinpu: A Multi-Genre, Multi-Task Piano Dataset with Aligned Audio, MIDI, and Musical Scores*. arXiv:2610.34694, oct. 2026. |
| Lien | https://arxiv.org/abs/2610.34694 · données https://huggingface.co/datasets/Wayne42/gangqinpu · code https://github.com/wei-zeng98/gangqinpu |
| Lecture | intégrale (voir aussi 04-duet-lecture §1.3) |
| Thème | données ; suivi de temps ; MIDI → partition ; rendu expressif |
| Pertinence | 2 (licence NC) |

## 1. Problème
Peu de données alignant audio, MIDI de jeu et partition, surtout hors classique.

## 2. Méthode
Collecte web (gangqinpu.com) d'audio et de partitions ; Transkun V2 → MIDI de jeu ; alignement note à note avec la
partition ; filtre « interprétation expressive » (MLP sur 8 descripteurs, macro-F1 98,41 % sur 288 échantillons
experts, T4) ; annotations temps/premiers temps dérivées avec confiance ; partage conjoint avec ASAP par groupes de
similarité de partitions pour limiter les fuites.

## 3. Données et licences
18 786 paires, 1 007,1 h d'audio source, 15 645 groupes de partitions (T3) ; pop majoritaire, classique, jazz, folk,
rock, blues. **CC BY-NC-SA 4.0** (données et poids du classifieur), code MIT ; l'audio et les partitions d'origine ne
sont pas redistribués (URL seulement).

## 4. Résultats chiffrés
- T5 Beat This! (réentraîné ASAP + G) : sur ASAP, +4,30 / +4,31 points F1 temps / premiers temps ; sur Gangqinpu, temps
  60,18 → 78,16 et premiers temps 39,60 → 63,66.
- T6 PM2S (test ASAP, ASAP vs ASAP+G) : temps 62,97 → 64,89 ; premiers temps 43,36 → 48,68 ; main 86,65 → 84,81 ;
  armure 36,26 → 30,87 ; chiffrage 45,40 → 43,96. Transfert vers ASAP « mitigé » (conclusion).

## 5. Code, poids, licences
Code MIT ; données CC BY-NC-SA 4.0 avec double confirmation d'usage non commercial sur HF.

## 6. Limites avouées
Annotations automatiques non auditées (travail futur) ; MIDI = Transkun (biais du transcripteur) ; transfert vers ASAP
mitigé.

## 7. Applicable à piano2score
- Banc d'évaluation pop (étape 3) : utile en **interne** pour mesurer la robustesse hors classique.
- Données d'entraînement : interdit pour un produit commercial. Le pipeline de construction (code MIT) est réutilisable
  sur nos propres sources libres.
- Rappel : nos pièces du banc B sont dans l'entraînement de DuET via ce partage.

## 8. Effort estimé
Banc pop interne : 2-3 j.
