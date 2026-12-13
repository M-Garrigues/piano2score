# streamingpedal-2025 — Transcription de piano en flux avec détection de la pédale

| Champ | Valeur |
|---|---|
| Référence | Weixing Wei, Jiahao Zhao, Yulun Wu, Kazuyoshi Yoshii. *Streaming Piano Transcription Based on Consistent Onset and Offset Decoding with Sustain Pedal Detection*. ISMIR 2025 (NV, d'après la mention de licence de l'article). arXiv:2503.01362. |
| Lien | https://arxiv.org/abs/2503.01362 |
| Lecture | partielle (méthode, T2-T3) |
| Thème | AMT en flux ; pédale |
| Pertinence | 1 |

## 1. Problème
Transcrire en temps réel notes et pédale forte, avec des fins de notes cohérentes.

## 2. Méthode
Encodeur convolutif + décodeurs Transformer séparés attaques / fins, contraints l'un par l'autre ; tête pédale par
trame ; décodage autorégressif par fenêtres.

## 3. Données et licences
MAESTRO v3.

## 4. Résultats chiffrés
T2-T3 : comparable aux méthodes hors ligne (semi-CRF compris) en F1 note, à coût moindre (détail non relu).

## 5. Code, poids, licences
Non trouvés.

## 6. Limites avouées
Pas d'implémentation temps réel effective.

## 7. Applicable à piano2score
Faible à court terme (nous sommes hors ligne) ; à suivre pour un mode « enregistrement en direct ».

## 8. Effort estimé
—
