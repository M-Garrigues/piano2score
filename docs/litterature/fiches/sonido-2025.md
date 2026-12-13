# sonido-2025 — Modèle fondation musical comme « booster » générique (SoniDo)

| Champ | Valeur |
|---|---|
| Référence | WeiHsiang Liao, Yuhta Takida, Yukara Ikemiya, Zhi Zhong, et al., Yuki Mitsufuji (Sony). *Music Foundation Model as Generic Booster for Music Downstream Tasks*. TMLR 05/2025. arXiv:2411.01135. |
| Lien | https://arxiv.org/abs/2411.01135 |
| Lecture | partielle (§4.1-4.2, T4 transcription) |
| Thème | axe fondation : caractéristiques d'encodeurs génératifs / auto-supervisés pour l'AMT |
| Pertinence | 2 |

## 1. Problème
Les représentations intermédiaires d'un modèle génératif musical aident-elles les tâches spécialisées ?

## 2. Méthode
Caractéristiques SoniDo (modèle génératif hiérarchique interne), MusicGen, Jukebox concaténées au spectrogramme et
injectées dans hFT-Transformer (transcription piano).

## 3. Données et licences
MAPS (évaluation transcription). SoniDo non publié.

## 4. Résultats chiffrés
T4 (MAPS, F1 note) : **100 % des données** : spectrogramme 85,14 → + SoniDo 86,45 (+1,3) ; Jukebox 86,54.
**10 % des données** : spectrogramme 0,59 (échec d'entraînement) → + SoniDo 75,00 ; Jukebox 73,76.

## 5. Code, poids, licences
SoniDo non publié ; MusicGen poids CC BY-NC ; Jukebox poids sous licence non commerciale (NV).

## 6. Limites avouées
Coût d'extraction élevé (modèles de centaines de M à milliards de paramètres) ; gains faibles à pleine donnée.

## 7. Applicable à piano2score
Axe fondation : les encodeurs pré-entraînés **sauvent les régimes pauvres en données** (+75 points à 10 %) mais
n'apportent que ≈ +1 point en piano bien doté — à un coût d'inférence prohibitif pour notre RTF. Cohérent avec
MuScriptor T5 (MERT < mel).

## 8. Effort estimé
—
