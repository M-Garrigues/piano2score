# pianopoet-2026 — PianoPoet : transcription et rendu de piano unifiés par modélisation autorégressive

| Champ | Valeur |
|---|---|
| Référence | Louis Bradshaw, Zhi Zhong, Shuyang Cui, Keisuke Toyama, Kin Wai Cheuk, et al., Yuki Mitsufuji (Sony). *PianoPoet: Unifying Piano Transcription and Rendering via Autoregressive Modeling*. arXiv:2612.11981, déc. 2026. |
| Lien | https://arxiv.org/abs/2612.11981 · démo https://zzaudio.github.io/pianopoet-demopage/ |
| Lecture | partielle (méthode, augmentation, comparaison à Transkun) |
| Thème | AMT piano ; rendu ; modèle fondation piano |
| Pertinence | 2 |

## 1. Problème
Un seul modèle pour transcrire (audio → MIDI) et rendre (MIDI → audio) le piano, en tirant parti d'un grand
pré-entraînement symbolique.

## 2. Méthode
Colonne autorégressive partagée (113 M) initialisée par le modèle symbolique Aria + encodeur audio Conformer (26 M).
Augmentation audio (T9) : hauteur ±15 cents, réverbération (p = 0,75), bruit SNR 20-50 dB, filtrage, écrêtage.

## 3. Données et licences
MAESTRO et données transcrites à grande échelle (Aria-MIDI, CC BY-NC-SA) — **non vérifié en détail**.

## 4. Résultats chiffrés
Attaque F1 97,94 vs Transkun 98,36 sur MAESTRO (chiffres repris de notre doc 01, **non revérifiés**) : la colonne
fondation ne bat pas le spécialiste.

## 5. Code, poids, licences
Pas de code ni de poids publiés (seulement la démo).

## 6. Limites avouées
Non lues en détail.

## 7. Applicable à piano2score
Axe fondation : un pré-entraînement symbolique massif ne fait pas mieux que Transkun en précision piano ; recette
d'augmentation audio réutilisable pour la robustesse.

## 8. Effort estimé
Aucun (pas d'artefact).
