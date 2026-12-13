# pianocore-2026 — PianoCoRe : jeu de données MIDI de piano combiné et raffiné

| Champ | Valeur |
|---|---|
| Référence | Ilya Borovik. *PianoCoRe: Combined and Refined Piano MIDI Dataset*. TISMIR 9(1), 144-163, 2026. DOI 10.5334/tismir.333. arXiv:2605.06627. |
| Lien | https://arxiv.org/abs/2605.06627 · https://github.com/ilya16/PianoCoRe · https://huggingface.co/datasets/SyMuPe/PianoCoRe |
| Lecture | partielle (T1, construction, licences) |
| Thème | données (interprétations alignées aux partitions) |
| Pertinence | 2 (licence NC) |

## 1. Problème
Les corpus de MIDI de piano sont dispersés, dupliqués et de qualité variable.

## 2. Méthode
Fusion de sources (dont PERiScoPe, ATEPP, Aria-MIDI, GiantMIDI…), classifieur de qualité MIDI (macro-F1 ≈ 72 %),
déduplication, alignement aux partitions avec raffinement (T6), sous-ensembles par niveau de qualité (A, B, C).

## 3. Données et licences
≈ 12 509 h au total ; 5 591 pièces de 478 compositeurs pour le sous-ensemble aligné. **CC BY-NC-SA 4.0** (LICENSE du
dépôt vérifié).

## 4. Résultats chiffrés
T7-T8 : les modèles de rendu entraînés sur les sous-ensembles plus grands corrèlent mieux avec les interprétations
réelles (détail non relu).

## 5. Code, poids, licences
Voir 3.

## 6. Limites avouées
Transcriptions automatiques (Transkun) pour une grande partie ; alignements imparfaits.

## 7. Applicable à piano2score
Données d'entraînement de DuET (via PERiScoPe) et d'Online PM2S : la source principale des modèles MIDI → partition
récents est **NC**. Utilisable en recherche interne seulement.

## 8. Effort estimé
—
